"""Orchestration engine: typed DAG workflow execution with checkpoints.

Responsibilities:
- Load a workflow definition (tasks + dependencies) into a DAG.
- Schedule tasks in dependency order; run independent tasks sequentially in this
  single-process engine (determinism first; concurrency is a post-competition
  scaling concern).
- Persist state after every task (checkpoint); interrupted workflows can be
  inspected and resumed.
- Enforce bounded retries, timeouts, cancellation, and human approval gates.
- Record every transition in the database and the append-only execution log.
"""

from __future__ import annotations

import json
import re
import shutil
import uuid
import zipfile
from collections import deque
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from proofgrid.agents import get as get_agent
from proofgrid.agents.base import AgentCompletion, AgentHandoff
from proofgrid.core.config import config
from proofgrid.core.events import ExecutionLog
from proofgrid.db.models import (
    Approval,
    Event,
    Evidence,
    Project,
    Task,
    User,
    Workflow,
    Workspace,
)
from proofgrid.db.session import get_session
from proofgrid.tools.builtin import ArchiveSafetyTool
from proofgrid.tools.registry import Registry

TASK_STATUS_PENDING = "pending"
TASK_STATUS_EXECUTED = "executed"
TASK_STATUS_VERIFIED = "verified"
TASK_STATUS_REJECTED = "rejected"
TASK_STATUS_AWAITING_APPROVAL = "awaiting_approval"
TASK_STATUS_FAILED = "failed"
TASK_STATUS_CANCELLED = "cancelled"

WORKFLOW_PENDING = "pending"
WORKFLOW_RUNNING = "running"
WORKFLOW_COMPLETED = "completed"
WORKFLOW_BLOCKED = "blocked"
WORKFLOW_FAILED = "failed"
WORKFLOW_CANCELLED = "cancelled"


def _iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()


WORKFLOW_ACTIVE_STATUSES = frozenset({WORKFLOW_PENDING, WORKFLOW_RUNNING, WORKFLOW_BLOCKED})


class OrchestrationError(Exception):
    pass


class WorkflowLimitError(OrchestrationError):
    """Raised when the active workflow limit is reached."""


class WorkflowEngine:
    def __init__(
        self,
        session: Session | None = None,
        tool_registry: Registry | None = None,
        event_log: ExecutionLog | None = None,
    ) -> None:
        self.session = session or next(get_session())
        self.registry = tool_registry or Registry()
        self._register_builtin_tools()
        self.event_log = event_log or ExecutionLog(self._runs_dir() / "execution.log")

    # ---------------- registry ----------------

    def _register_builtin_tools(self) -> None:
        from proofgrid.tools.builtin import (
            ArchiveSafetyTool,
            DependencyAuditTool,
            DiffTool,
            ProjectInspectTool,
            PytestTool,
            PythonCompileTool,
            ReadFileTool,
            SecretScanTool,
        )
        for tool in (
            ProjectInspectTool(),
            ReadFileTool(),
            PythonCompileTool(),
            PytestTool(),
            DependencyAuditTool(),
            SecretScanTool(),
            DiffTool(),
            ArchiveSafetyTool(),
        ):
            self.registry.register(tool)

    @staticmethod
    def _runs_dir() -> Path:
        return config.data_path("runs")

    def _emit(self, workflow_id: str, type: str, payload: dict[str, Any] | None = None) -> None:
        """Record an execution event in the JSONL log and the database."""
        payload = payload or {}
        self.event_log.append(workflow_id, type, payload)
        try:
            self.session.add(Event(workflow_id=workflow_id, type=type, payload=payload))
            self.session.commit()
        except Exception:  # noqa: BLE001 - event persistence must not crash the run
            self.session.rollback()

    # ---------------- public API ----------------

    def create_workspace(self, user_email: str, name: str) -> Workspace:
        user = self.session.query(User).filter_by(email=user_email).first()
        if not user:
            user = User(email=user_email)
            self.session.add(user)
            self.session.flush()
        workspace = Workspace(user_id=user.id, name=name)
        self.session.add(workspace)
        self.session.commit()
        return workspace

    def _resolve_allowed_source(self, source: str) -> Path:
        """Resolve a source path and require it to live under an allowed root."""
        if not source:
            raise OrchestrationError("source_path required")
        resolved = Path(source).resolve()
        roots = [Path(r).resolve() for r in config.allowed_source_roots]
        if not any(resolved == root or root in resolved.parents for root in roots):
            raise OrchestrationError(
                "source path is outside the allowed source roots "
                f"({', '.join(str(r) for r in roots)})"
            )
        return resolved

    @staticmethod
    def _safe_extract(archive: Path, dest: Path) -> None:
        """Extract a zip member by member, rejecting traversal, links and bombs."""
        dest.mkdir(parents=True, exist_ok=False)
        dest_root = dest.resolve()
        try:
            with zipfile.ZipFile(archive) as zf:
                infos = zf.infolist()
                if len(infos) > 10000:
                    raise OrchestrationError("archive has too many entries")
                total = 0
                for info in infos:
                    name = info.filename
                    if name.endswith("/"):
                        continue
                    if "\\" in name or name.startswith("/") or ".." in Path(name).parts:
                        raise OrchestrationError("archive contains an unsafe path")
                    mode = (info.external_attr >> 16) & 0o170000
                    if mode == 0o120000:
                        raise OrchestrationError("archive contains a symbolic link")
                    total += info.file_size
                    if total > 100 * 1024 * 1024:
                        raise OrchestrationError("archive expands beyond the 100 MB limit")
                    target = (dest_root / name).resolve()
                    if dest_root not in target.parents:
                        raise OrchestrationError("archive entry escapes the project directory")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as src, target.open("wb") as out:
                        shutil.copyfileobj(src, out, length=1024 * 1024)
        except Exception:
            shutil.rmtree(dest, ignore_errors=True)
            raise

    def create_project(
        self, workspace: Workspace, name: str, source: str, kind: str
    ) -> Project:
        """Copy an uploaded archive or project path into an isolated workspace directory."""
        if kind not in {"path", "archive"}:
            raise OrchestrationError("unsupported project kind")
        source_path = self._resolve_allowed_source(source)
        runs = self._runs_dir() / f"project_{workspace.id}"
        runs.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", name)[:40] or "project"
        dest = runs / f"proj_{safe_name}_{uuid.uuid4().hex[:8]}"
        if kind == "archive":
            if not source_path.is_file():
                raise OrchestrationError("archive not found")
            safety = ArchiveSafetyTool().execute(archive_path=str(source_path))
            if not safety.ok or not (safety.data or {}).get("safe"):
                raise OrchestrationError(f"archive failed safety check: {(safety.data or {}).get('traversal_risk') or (safety.data or {}).get('bomb_risk') or safety.error}")
            self._safe_extract(source_path, dest)
        else:
            if not source_path.is_dir():
                raise OrchestrationError("project path not found or not a directory")
            shutil.copytree(
                source_path,
                dest,
                ignore=shutil.ignore_patterns(".git", "__pycache__", ".venv", "node_modules"),
                symlinks=False,
            )
        project = Project(workspace_id=workspace.id, name=name, kind=kind, source_path=str(dest))
        self.session.add(project)
        self.session.commit()
        return project

    def default_definition(self, project_path: str) -> dict[str, Any]:
        """Default release-readiness DAG for a project."""
        return {
            "project_path": project_path,
            "tasks": [
                {"id": "inspect", "agent": "repository_inspector", "depends_on": [],
                 "input": {"project_path": project_path}},
                {"id": "analyze", "agent": "static_analyzer", "depends_on": ["inspect"],
                 "input": {"project_path": project_path}},
                {"id": "test", "agent": "test_executor", "depends_on": ["inspect"],
                 "input": {"project_path": project_path}},
                {"id": "audit", "agent": "dependency_auditor", "depends_on": ["inspect"],
                 "input": {"project_path": project_path}},
                {"id": "remediate", "agent": "remediation_proposer", "depends_on": ["analyze", "test", "audit"],
                 "input": {"project_path": project_path}},
                {"id": "verify", "agent": "independent_verifier", "depends_on": ["test", "audit"],
                 "input": {"project_path": project_path}},
                {"id": "decide", "agent": "release_decision", "depends_on": ["remediate", "verify"],
                 "input": {"demand_approval": config.demo_mode == 0}},
            ],
        }

    def active_workflow_count(self) -> int:
        return (
            self.session.query(Workflow)
            .filter(Workflow.status.in_(tuple(WORKFLOW_ACTIVE_STATUSES)))
            .count()
        )

    def create_workflow(
        self, project: Project, definition: dict[str, Any] | None = None
    ) -> Workflow:
        active = self.active_workflow_count()
        if active >= config.max_workflows:
            raise WorkflowLimitError(
                f"active workflow limit reached ({active}/{config.max_workflows}); "
                "finish or cancel an active workflow first"
            )
        definition = definition or self.default_definition(project.source_path)
        workflow = Workflow(
            workspace_id=project.workspace_id,
            project_id=project.id,
            definition=definition,
            status=WORKFLOW_PENDING,
        )
        self.session.add(workflow)
        self.session.flush()
        task_objs: dict[str, Task] = {}
        for spec in definition["tasks"]:
            task = Task(
                workflow_id=workflow.id,
                agent_name=spec["agent"],
                status=TASK_STATUS_PENDING,
                input=dict(spec.get("input", {}), _logical_id=spec["id"]),
                max_retries=int(config.max_retries),
            )
            self.session.add(task)
            self.session.flush()
            task_objs[spec["id"]] = task
        # store dependency edges in task input for the engine
        logical_to_db = {spec["id"]: task_objs[spec["id"]].id for spec in definition["tasks"]}
        for spec in definition["tasks"]:
            task = task_objs[spec["id"]]
            task.input = dict(task.input or {})
            task.input["depends_on"] = [logical_to_db[d] for d in spec.get("depends_on", []) if d in logical_to_db]
            self.session.add(task)
        self.session.commit()
        self._emit(workflow.id, "workflow.created", {"task_count": len(definition["tasks"])})
        return workflow

    def _topological_order(self, workflow: Workflow) -> list[str]:
        tasks = self.session.query(Task).filter_by(workflow_id=workflow.id).all()
        deps = {t.id: list((t.input or {}).get("depends_on", [])) for t in tasks}
        in_degree = {t.id: len(deps[t.id]) for t in tasks}
        ready = deque([t.id for t in tasks if in_degree[t.id] == 0])
        order: list[str] = []
        while ready:
            node = ready.popleft()
            order.append(node)
            for t in tasks:
                if node in deps[t.id]:
                    in_degree[t.id] -= 1
                    if in_degree[t.id] == 0:
                        ready.append(t.id)
        if len(order) != len(tasks):
            raise OrchestrationError("workflow definition contains a cycle")
        return order

    def run_workflow(
        self,
        workflow_id: str,
        authorize_tool: Callable[[str, dict[str, Any]], bool] | None = None,
        approve_action: Callable[[str, str], bool] | None = None,
    ) -> Workflow:
        workflow = self.session.get(Workflow, workflow_id)
        if not workflow:
            raise OrchestrationError("workflow not found")
        if workflow.status in {WORKFLOW_COMPLETED, WORKFLOW_FAILED, WORKFLOW_CANCELLED}:
            raise OrchestrationError(f"workflow already {workflow.status}")
        workflow.status = WORKFLOW_RUNNING
        workflow.updated_at = _iso()
        self.session.add(workflow)
        self.session.commit()
        self._emit(workflow.id, "workflow.started", {})

        order = self._topological_order(workflow)
        tasks = {t.id: t for t in self.session.query(Task).filter_by(workflow_id=workflow.id).all()}
        outputs: dict[str, dict[str, Any]] = {}
        logical_outputs: dict[str, dict[str, Any]] = {}
        # seed outputs from already-decided tasks so a resumed workflow can
        # aggregate results produced before the interruption
        for t in tasks.values():
            if t.status in {TASK_STATUS_EXECUTED, TASK_STATUS_VERIFIED, TASK_STATUS_REJECTED} and t.output:
                outputs[t.id] = t.output or {}
                logical_outputs[(t.input or {}).get("_logical_id", t.id)] = t.output or {}
        cancelled = False

        for task_id in order:
            if cancelled:
                tasks[task_id].status = TASK_STATUS_CANCELLED
                self.session.add(tasks[task_id])
                continue
            task = tasks[task_id]
            if task.status in {TASK_STATUS_EXECUTED, TASK_STATUS_VERIFIED, TASK_STATUS_REJECTED,
                               TASK_STATUS_FAILED, TASK_STATUS_CANCELLED}:
                continue  # resume does not repeat already-decided work
            logical = (task.input or {}).get("_logical_id", task_id)
            task.status = "running"
            task.started_at = _iso()
            self.session.add(task)
            self.session.commit()
            self._emit(workflow.id, "task.started", {"task_id": task_id, "agent": task.agent_name})

            agent = get_agent(task.agent_name)
            attempt = 1
            if agent is None:
                completion = self._fail_task(task, f"unknown agent: {task.agent_name}")
            else:
                def call_tool(name: str, **kwargs: Any):
                    authorized = True if authorize_tool is None else authorize_tool(name, kwargs)
                    return self.registry.call(name, authorization=authorized, **kwargs)

                deps_ok = all(
                    tasks[d].status in {TASK_STATUS_EXECUTED, TASK_STATUS_VERIFIED, TASK_STATUS_REJECTED}
                    for d in (task.input or {}).get("depends_on", [])
                )
                if not deps_ok:
                    completion = self._fail_task(task, "dependency not satisfied", next_action="inspect upstream failures")
                else:
                    handoff_input = dict(task.input or {})
                    handoff_input.pop("_logical_id", None)
                    handoff_input["project_path"] = self._project_path(workflow)
                    # aggregate prior outputs for downstream agents
                    dep_outputs: dict[str, Any] = {}
                    for d in (task.input or {}).get("depends_on", []):
                        dep_logical = (tasks[d].input or {}).get("_logical_id", d)
                        dep_outputs[dep_logical] = outputs.get(d, {})
                    handoff_input["prior_outputs"] = dep_outputs
                    # collect findings for remediator/verifier
                    if task.agent_name == "remediation_proposer":
                        handoff_input["findings"] = self._collect_findings(logical_outputs)
                    if task.agent_name == "independent_verifier":
                        handoff_input["claims"] = self._collect_claims(logical_outputs)
                    if task.agent_name == "release_decision":
                        handoff_input["verification"] = logical_outputs.get("verify", {})

                    handoff = AgentHandoff(
                        task_id=task.id,
                        originating_agent="orchestrator",
                        receiving_agent=task.agent_name,
                        objective=f"run {task.agent_name} on workflow {workflow.id}",
                        input_data=handoff_input,
                        constraints={"timeout_seconds": config.task_timeout_seconds},
                        available_tools=agent.tools,
                        expected_output_schema=agent.output_schema,
                        dependencies=(task.input or {}).get("depends_on", []),
                        success_conditions=agent.success_conditions,
                        deadline_or_timeout=config.task_timeout_seconds,
                        execution_budget={"max_tool_calls": agent.max_tool_calls},
                    )
                    max_attempts = max(1, int(getattr(task, "max_retries", None) or config.max_retries or 1))
                    attempt = 0
                    completion = None
                    while True:
                        attempt += 1
                        completion = agent.execute(handoff, call_tool)
                        if completion.status != TASK_STATUS_FAILED or attempt >= max_attempts:
                            break
                        self._emit(
                            workflow.id,
                            "task.retry",
                            {"task_id": task_id, "agent": task.agent_name, "attempt": attempt + 1, "reason": completion.failure},
                        )
                        import time as _time

                        _time.sleep(min(0.2 * attempt, 1.0))

            if completion.status == TASK_STATUS_AWAITING_APPROVAL:
                task.status = TASK_STATUS_AWAITING_APPROVAL
                task.output = completion.output
                workflow.status = WORKFLOW_BLOCKED
                self._create_approval(workflow, task, completion, approve_action or (lambda a, d: config.demo_mode))
                break
            if completion.status == TASK_STATUS_FAILED:
                task.status = TASK_STATUS_FAILED
                task.error = completion.failure
            else:
                # executed / verified / rejected are all legitimate task outcomes:
                # the agent did its work; the verdict is recorded, not the task.
                task.status = completion.status
            task.output = completion.output
            if task.agent_name == "release_decision":
                report = (completion.output or {}).get("report", {})
                if report.get("requires_human_approval"):
                    existing = self.session.query(Approval).filter_by(
                        workflow_id=workflow.id, action="release_publish").first()
                    gate_cleared = False
                    if existing is not None and existing.status == "approved":
                        gate_cleared = True  # gate already cleared by a previous human decision
                    elif existing is not None and existing.status == "rejected":
                        task.status = TASK_STATUS_FAILED
                        task.error = "release publish rejected by human approval gate"
                        workflow.status = WORKFLOW_BLOCKED
                        self.session.add(task)
                        self.session.commit()
                        break
                    elif existing is not None:
                        # pending: still awaiting a human decision
                        task.status = TASK_STATUS_AWAITING_APPROVAL
                        task.output = completion.output
                        task.finished_at = _iso()
                        task.retry_count = attempt
                        workflow.status = WORKFLOW_BLOCKED
                        self.session.add(task)
                        self.session.commit()
                        self._emit(workflow.id, "workflow.blocked_for_approval",
                                              {"action": "release_publish"})
                        break
                    else:
                        approval = Approval(
                            workflow_id=workflow.id, action="release_publish", status="pending",
                            requested_by="orchestrator", decided_by=None, decided_at=None,
                        )
                        self.session.add(approval)
                        self.session.commit()
                        self._emit(workflow.id, "approval.requested",
                                              {"action": "release_publish"})
                    if not gate_cleared:
                        if approve_action is not None:
                            decision = bool(approve_action("release_publish", str(completion.output)))
                        elif config.demo_mode:
                            decision = True
                        else:
                            decision = None
                        from datetime import datetime as _dt

                        if decision is True:
                            ap = self.session.query(Approval).filter_by(
                                workflow_id=workflow.id, action="release_publish").first()
                            ap.status = "approved"; ap.decided_by = "demo_auto"
                            ap.decided_at = _dt.now(_dt.timezone.utc).isoformat()
                            self.session.add(ap); self.session.commit()
                            task.status = TASK_STATUS_EXECUTED
                            # fall through so the finished event and evidence are recorded
                        elif decision is False:
                            ap = self.session.query(Approval).filter_by(
                                workflow_id=workflow.id, action="release_publish").first()
                            ap.status = "rejected"; ap.decided_by = "demo_auto"
                            ap.decided_at = _dt.now(_dt.timezone.utc).isoformat()
                            self.session.add(ap)
                            task.status = TASK_STATUS_FAILED
                            task.error = "release publish rejected by human approval gate"
                            workflow.status = WORKFLOW_BLOCKED
                            self.session.add(task)
                            self.session.commit()
                            break
                        else:
                            # decision is None: await human decision via /approve
                            task.status = TASK_STATUS_AWAITING_APPROVAL
                            task.output = completion.output
                            task.finished_at = _iso()
                            workflow.status = WORKFLOW_BLOCKED
                            self.session.add(task)
                            self.session.commit()
                            self._emit(workflow.id, "workflow.blocked_for_approval",
                                                  {"action": "release_publish"})
                            break
            task.finished_at = _iso()
            task.retry_count = attempt
            self.session.add(task)
            outputs[task_id] = completion.output or {}
            logical_outputs[logical] = completion.output or {}
            self.session.commit()
            self._emit(
                workflow.id,
                "task.finished",
                {"task_id": task_id, "status": task.status, "output_keys": list((completion.output or {}).keys())},
            )
            self._persist_evidence(workflow, task, completion)

        # finalize
        if workflow.status != WORKFLOW_BLOCKED:
            failed = [t for t in tasks.values() if t.status == TASK_STATUS_FAILED]
            cancelled_any = any(t.status == TASK_STATUS_CANCELLED for t in tasks.values())
            if cancelled_any:
                workflow.status = WORKFLOW_CANCELLED
            elif failed:
                workflow.status = WORKFLOW_FAILED
            else:
                decide = next((t for t in tasks.values() if t.agent_name == "release_decision"), None)
                if decide and decide.status in {TASK_STATUS_EXECUTED, TASK_STATUS_VERIFIED}:
                    workflow.result = decide.output or {}
                    workflow.status = WORKFLOW_COMPLETED
                else:
                    workflow.status = WORKFLOW_BLOCKED
            workflow.updated_at = _iso()
            workflow.completed_at = _iso()
            self.session.add(workflow)
            self.session.commit()
            self._emit(workflow.id, "workflow.finished", {"status": workflow.status, "result": workflow.result})
        return workflow

    # ---------------- helpers ----------------

    def _project_path(self, workflow: Workflow) -> str:
        project = self.session.get(Project, workflow.project_id)
        return project.source_path if project else ""

    def _fail_task(self, task: Task, failure: str, next_action: str | None = None) -> Any:

        return AgentCompletion(
            status=TASK_STATUS_FAILED,
            work_completed="",
            failure=failure,
            next_action=next_action or "inspect inputs and retry",
        )

    def _create_approval(self, workflow: Workflow, task: Task, completion: Any, approve_action: Callable[[str, str], bool]) -> None:
        action = "release_publish"
        decision = bool(approve_action(action, str(completion.output or {})))
        approval = Approval(
            workflow_id=workflow.id,
            action=action,
            status="approved" if decision else "rejected",
            requested_by="orchestrator",
            decided_by="demo_auto" if config.demo_mode else "human",
        )
        if decision:
            from datetime import datetime, timezone

            approval.decided_at = datetime.now(timezone.utc).isoformat()
        self.session.add(approval)
        self.session.commit()
        task.output = {"approval": {"status": approval.status, "decided_by": approval.decided_by}}
        self.session.add(task)
        self.session.commit()
        self._emit(workflow.id, "approval.recorded", {"action": action, "status": approval.status})

    def _persist_evidence(self, workflow: Workflow, task: Task, completion: Any) -> None:
        evidence_dir = config.data_path("evidence") / workflow.id / task.id
        evidence_dir.mkdir(parents=True, exist_ok=True)
        records = []
        ev = completion.evidence or {}
        for kind, payload in ev.items():
            ref = evidence_dir / f"{kind}.json"
            ref.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            import hashlib

            h = hashlib.sha256(ref.read_bytes()).hexdigest()
            records.append(Evidence(workflow_id=workflow.id, task_id=task.id, kind=kind, ref_path=str(ref), content_hash=h))
        if records:
            self.session.add_all(records)
            self.session.commit()

    def _collect_findings(self, outputs: dict[str, Any]) -> dict[str, Any]:
        analyze = outputs.get("analyze", {}) or {}
        test = outputs.get("test", {}) or {}
        audit = outputs.get("audit", {}) or {}
        compile_results = []
        for item in (analyze.get("evidence") or {}).get("compile_results", []):
            if not item.get("compile_ok"):
                compile_results.append((item.get("path", ""), item.get("error", "")))
        return {
            "compile_failures": compile_results,
            "missing_packages": (audit.get("evidence") or {}).get("audit", {}).get("missing_packages", []),
            "test_failed": test.get("evidence", {}).get("test_output", {}).get("failed", 0) > 0,
        }

    def _collect_claims(self, outputs: dict[str, Any]) -> dict[str, Any]:
        test = outputs.get("test", {}) or {}
        audit = outputs.get("audit", {}) or {}
        secrets = ((outputs.get("analyze") or {}).get("evidence") or {}).get("secret_scan", {})
        return {
            "tests": {"passed": test.get("evidence", {}).get("test_output", {}).get("ok", False)},
            "audit": audit.get("evidence", {}).get("audit", {}),
            "secrets": secrets,
        }

    def cancel(self, workflow_id: str) -> Workflow:
        workflow = self.session.get(Workflow, workflow_id)
        if not workflow:
            raise OrchestrationError("workflow not found")
        if workflow.status in {WORKFLOW_COMPLETED, WORKFLOW_FAILED, WORKFLOW_CANCELLED}:
            return workflow
        workflow.status = WORKFLOW_CANCELLED
        workflow.updated_at = _iso()
        for t in self.session.query(Task).filter_by(workflow_id=workflow.id).all():
            if t.status in {TASK_STATUS_PENDING, "running"}:
                t.status = TASK_STATUS_CANCELLED
                t.finished_at = _iso()
                self.session.add(t)
        self.session.add(workflow)
        self.session.commit()
        self._emit(workflow.id, "workflow.cancelled", {})
        return workflow

    def approve(self, workflow_id: str, action: str, decision: bool, decided_by: str = "human") -> Workflow:
        workflow = self.session.get(Workflow, workflow_id)
        if not workflow:
            raise OrchestrationError("workflow not found")
        approval = (
            self.session.query(Approval)
            .filter_by(workflow_id=workflow.id, action=action, status="pending")
            .first()
        )
        if not approval:
            raise OrchestrationError("no pending approval")
        approval.status = "approved" if decision else "rejected"
        approval.decided_by = decided_by
        from datetime import datetime, timezone

        approval.decided_at = datetime.now(timezone.utc).isoformat()
        self.session.add(approval)
        # unblock the awaiting task
        for t in self.session.query(Task).filter_by(workflow_id=workflow.id, status=TASK_STATUS_AWAITING_APPROVAL).all():
            if decision:
                t.status = "running"
                t.finished_at = None
                t.error = None
            else:
                t.status = TASK_STATUS_FAILED
                t.finished_at = _iso()
                t.error = "release publish rejected by human approval gate"
            t.output = {"approval": {"status": approval.status, "decided_by": decided_by}}
            self.session.add(t)
        self.session.commit()
        self._emit(workflow.id, "approval.decided", {"action": action, "status": approval.status})
        if decision:
            return self.run_workflow(workflow_id)
        workflow.status = WORKFLOW_FAILED
        workflow.updated_at = _iso()
        self.session.add(workflow)
        self.session.commit()
        return workflow
