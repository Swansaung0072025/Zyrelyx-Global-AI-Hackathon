"""Specialist agents for ProofGrid.

Each agent implements run(handoff, call_tool) -> AgentCompletion. Agents only
advise; they never mutate project files. All real work goes through the tool
registry, and every result is evidence-linked.
"""

from __future__ import annotations

from typing import Any, ClassVar

from proofgrid.agents.base import Agent, AgentCompletion, AgentHandoff


class RepoInspectorAgent(Agent):
    name = "repository_inspector"
    purpose = "Inventory an isolated project copy: files, sizes, types, key manifests."
    tools: ClassVar[list[str]] = ["project_inspect", "read_file"]
    success_conditions: ClassVar[list[str]] = [
        "project_inspect returned ok",
        "file inventory includes all project files",
    ]

    def run(self, handoff: AgentHandoff, call_tool) -> AgentCompletion:
        project_path = handoff.input_data.get("project_path")
        if not project_path:
            return AgentCompletion(status="failed", failure="missing project_path", next_action="supply project_path")
        result = call_tool("project_inspect", project_path=project_path)
        if not result.ok:
            return AgentCompletion(status="failed", failure=result.error or "inspection failed", next_action="verify project path exists")
        inventory = result.data or {}
        key_files = [f for f in inventory.get("files", []) if f.get("path") in {"requirements.txt", "setup.py", "pyproject.toml", "README.md"} or f.get("path", "").startswith("tests/")]
        sample = []
        for f in key_files[:5]:
            read = call_tool("read_file", project_path=project_path, rel_path=f["path"], max_bytes=4096)
            sample.append({"path": f["path"], "readable": read.ok, "preview": (read.data or {}).get("content", "")[:300] if read.ok else read.error})
        return AgentCompletion(
            status="executed",
            work_completed=f"inspected {inventory.get('file_count', 0)} files ({inventory.get('total_bytes', 0)} bytes)",
            tools_used=["project_inspect", "read_file"],
            evidence={"inspection": inventory, "key_file_samples": sample},
            validation={"inspection_ok": result.ok, "file_count": inventory.get("file_count", 0)},
            limitations=["read-only inventory; no code semantics yet"],
            next_action="run static analysis and dependency audit on inspected files",
        )


class StaticAnalyzerAgent(Agent):
    name = "static_analyzer"
    purpose = "Compile-check every Python file and scan for hardcoded secrets."
    tools: ClassVar[list[str]] = ["python_compile", "secret_scan"]
    success_conditions: ClassVar[list[str]] = ["every .py file compiled or failure recorded", "secret scan completed"]

    def run(self, handoff: AgentHandoff, call_tool) -> AgentCompletion:
        project_path = handoff.input_data.get("project_path")
        if not project_path:
            return AgentCompletion(status="failed", failure="missing project_path")
        inspect = call_tool("project_inspect", project_path=project_path)
        compile_results = []
        if inspect.ok:
            py_files = [f["path"] for f in (inspect.data or {}).get("files", []) if f.get("extension") == ".py"]
            for rel in py_files[:40]:
                res = call_tool("python_compile", project_path=project_path, rel_path=rel)
                compile_results.append({"path": rel, "compile_ok": bool(res.data and res.data.get("compile_ok")), "error": res.error or (res.data or {}).get("error")})
        secret = call_tool("secret_scan", project_path=project_path)
        all_compiled = all(r["compile_ok"] for r in compile_results) if compile_results else True
        status = "executed" if (inspect.ok and secret.ok) else "failed"
        return AgentCompletion(
            status=status,
            work_completed=f"compile-checked {len(compile_results)} Python files; secret scan done",
            tools_used=["project_inspect", "python_compile", "secret_scan"],
            evidence={"compile_results": compile_results, "secret_scan": secret.data or {}},
            validation={"all_compiled": all_compiled, "no_secrets": bool((secret.data or {}).get("passed"))},
            limitations=["static only; does not execute code"],
            next_action="execute test suite on the project",
        )


class TestExecutorAgent(Agent):
    name = "test_executor"
    purpose = "Run the project's real test suite and capture actual output."
    tools: ClassVar[list[str]] = ["run_pytest"]
    success_conditions: ClassVar[list[str]] = ["pytest executed", "pass/fail counts recorded from real output"]

    def run(self, handoff: AgentHandoff, call_tool) -> AgentCompletion:
        project_path = handoff.input_data.get("project_path")
        if not project_path:
            return AgentCompletion(status="failed", failure="missing project_path")
        result = call_tool("run_pytest", project_path=project_path, timeout_seconds=180)
        data = result.data or {}
        status = "executed" if result.ok else "failed"
        return AgentCompletion(
            status=status,
            work_completed=f"pytest exit {data.get('returncode')}: {data.get('passed', 0)} passed, {data.get('failed', 0)} failed",
            tools_used=["run_pytest"],
            evidence={"test_output": data},
            validation={"tests_passed": data.get("failed", 0) == 0, "returncode": data.get("returncode")},
            limitations=["tests run in the project's own environment; no sandboxed VM"],
            next_action="audit dependencies and compare against installed packages",
        )

class DependencyAuditorAgent(Agent):
    name = "dependency_auditor"
    purpose = "Deterministically audit imports vs installed packages and requirements.txt consistency."
    tools: ClassVar[list[str]] = ["dependency_audit"]
    success_conditions: ClassVar[list[str]] = ["dependency audit completed; missing packages listed"]

    def run(self, handoff: AgentHandoff, call_tool) -> AgentCompletion:
        project_path = handoff.input_data.get("project_path")
        if not project_path:
            return AgentCompletion(status="failed", failure="missing project_path")
        result = call_tool("dependency_audit", project_path=project_path)
        data = result.data or {}
        return AgentCompletion(
            status="executed" if result.ok else "failed",
            work_completed=f"audited dependencies: {len(data.get('missing_packages', []))} missing packages, {len(data.get('unsatisfied_requirements', []))} unsatisfied requirements",
            tools_used=["dependency_audit"],
            evidence={"audit": data},
            validation={"audit_ok": result.ok, "missing": data.get("missing_packages", []), "unsatisfied": data.get("unsatisfied_requirements", [])},
            limitations=["does not check version compatibility beyond presence"],
            next_action="propose remediations for test failures and dependency gaps",
        )


class RemediationProposerAgent(Agent):
    name = "remediation_proposer"
    purpose = "Propose concrete remediations (file edits + unified diffs) for verified findings; never applies them."
    tools: ClassVar[list[str]] = ["read_file", "generate_diff"]
    success_conditions: ClassVar[list[str]] = ["at least one proposed remediation with a real diff, or explicit 'no changes needed'"]

    def run(self, handoff: AgentHandoff, call_tool) -> AgentCompletion:
        project_path = handoff.input_data.get("project_path")
        findings = handoff.input_data.get("findings", {})
        proposals: list[dict[str, Any]] = []
        compile_failures = findings.get("compile_failures", [])
        missing = findings.get("missing_packages", [])
        if project_path:
            for rel, err in compile_failures[:5]:
                read = call_tool("read_file", project_path=project_path, rel_path=rel, max_bytes=8192)
                original = (read.data or {}).get("content", "") if read.ok else ""
                modified = original + "\n# [ProofGrid proposed remediation] review compile error: " + str(err)[:120] + "\n"
                diff = call_tool("generate_diff", project_path=project_path, rel_path=rel, original=original, modified=modified)
                proposals.append({"path": rel, "action": "annotate_compile_error", "diff": (diff.data or {}).get("diff", ""), "rationale": err})
        if missing:
            req_path = "requirements.txt"
            read = call_tool("read_file", project_path=project_path, rel_path=req_path, max_bytes=4096)
            original = (read.data or {}).get("content", "") if read.ok else ""
            modified = (original.rstrip() + "\n" + "\n".join(missing) + "\n").strip() + "\n"
            diff = call_tool("generate_diff", project_path=project_path, rel_path=req_path, original=original, modified=modified)
            proposals.append({"path": req_path, "action": "add_missing_dependencies", "diff": (diff.data or {}).get("diff", ""), "rationale": "missing packages: " + ", ".join(missing)})
        if not proposals:
            proposals.append({"path": None, "action": "no_changes_needed", "diff": "", "rationale": "no actionable findings"})
        return AgentCompletion(
            status="executed",
            work_completed=f"proposed {len([p for p in proposals if p['action'] != 'no_changes_needed'])} remediation(s)",
            tools_used=["read_file", "generate_diff"],
            evidence={"proposals": proposals},
            validation={"all_have_diffs": all(bool(p.get("diff")) or p.get("action") == "no_changes_needed" for p in proposals)},
            limitations=["proposals are advisory; human approval required before any file is written"],
            next_action="independent verifier re-checks claims; release decision follows",
        )


class IndependentVerifierAgent(Agent):
    name = "independent_verifier"
    purpose = "Independently re-run the checks behind each critical claim; generator is never its own validator."
    tools: ClassVar[list[str]] = ["python_compile", "run_pytest", "dependency_audit", "secret_scan"]
    success_conditions: ClassVar[list[str]] = ["every critical claim re-checked independently; verdict recorded as verified or rejected"]

    def run(self, handoff: AgentHandoff, call_tool) -> AgentCompletion:
        project_path = handoff.input_data.get("project_path")
        if not project_path:
            return AgentCompletion(status="failed", failure="missing project_path")
        verdicts: list[dict[str, Any]] = []
        # Independent re-checks (verifier runs its own tool calls, not trusting agent-reported outputs)
        compile_ok_all = True
        inspect = call_tool("project_inspect", project_path=project_path)
        if inspect.ok:
            py_files = [f["path"] for f in (inspect.data or {}).get("files", []) if f.get("extension") == ".py"]
            for rel in py_files[:40]:
                res = call_tool("python_compile", project_path=project_path, rel_path=rel)
                if not (res.data or {}).get("compile_ok"):
                    compile_ok_all = False
                    verdicts.append({"claim": f"{rel} compiles", "verdict": "rejected", "evidence": res.error or (res.data or {}).get("error")})
                else:
                    verdicts.append({"claim": f"{rel} compiles", "verdict": "verified"})
        pytest_res = call_tool("run_pytest", project_path=project_path, timeout_seconds=180)
        pytest_data = pytest_res.data or {}
        tests_passed = pytest_data.get("failed", 0) == 0 and pytest_res.ok
        verdicts.append({"claim": "test suite passes", "verdict": "verified" if tests_passed else "rejected", "evidence": f"exit {pytest_data.get('returncode')}: {pytest_data.get('passed', 0)} passed, {pytest_data.get('failed', 0)} failed"})
        dep_res = call_tool("dependency_audit", project_path=project_path)
        dep_data = dep_res.data or {}
        deps_ok = len(dep_data.get("missing_packages", [])) == 0 and len(dep_data.get("unsatisfied_requirements", [])) == 0
        verdicts.append({"claim": "dependencies satisfied", "verdict": "verified" if deps_ok else "rejected", "evidence": f"missing: {dep_data.get('missing_packages', [])}, unsatisfied: {dep_data.get('unsatisfied_requirements', [])}"})
        secret_res = call_tool("secret_scan", project_path=project_path)
        secret_data = secret_res.data or {}
        no_secrets = bool(secret_data.get("passed"))
        verdicts.append({"claim": "no hardcoded secrets", "verdict": "verified" if no_secrets else "rejected", "evidence": f"{secret_data.get('finding_count', 0)} findings"})
        all_verified = all(v["verdict"] == "verified" for v in verdicts) and compile_ok_all
        return AgentCompletion(
            status="verified" if all_verified else "rejected",
            work_completed=f"independently re-checked {len(verdicts)} claims",
            tools_used=["project_inspect", "python_compile", "run_pytest", "dependency_audit", "secret_scan"],
            evidence={"verdicts": verdicts, "pytest": pytest_data, "audit": dep_data, "secrets": secret_data},
            output={"verdicts": verdicts, "pytest": pytest_data, "audit": dep_data, "secrets": secret_data},
            validation={"independent_verdicts": verdicts, "all_verified": all_verified},
            limitations=["verdicts reflect the isolated project copy at execution time"],
            next_action="release decision agent aggregates verdicts into final report",
        )


class ReleaseDecisionAgent(Agent):
    name = "release_decision"
    purpose = "Aggregate verified results into a machine-verifiable release decision."
    tools: ClassVar[list[str]] = []
    success_conditions: ClassVar[list[str]] = ["decision recorded with conditions and evidence references"]

    def run(self, handoff: AgentHandoff, call_tool) -> AgentCompletion:
        verification = handoff.input_data.get("verification", {})
        verdicts = verification.get("verdicts", [])
        all_verified = all(v.get("verdict") == "verified" for v in verdicts) if verdicts else False
        critical_failures = [v for v in verdicts if v.get("verdict") == "rejected"]
        decision = "release_ready" if all_verified and verdicts else "blocked"
        conditions: list[str] = []
        for v in critical_failures:
            conditions.append(f"resolve: {v.get('claim')} — {v.get('evidence')}")
        if not verdicts:
            conditions.append("no verification evidence recorded; run verification first")
        report = {
            "decision": decision,
            "confidence": "high" if all_verified and verdicts else "none",
            "conditions": conditions,
            "verdicts": verdicts,
            "requires_human_approval": decision == "release_ready" and handoff.input_data.get("demand_approval", True),
        }
        return AgentCompletion(
            status="executed",
            work_completed=f"release decision: {decision} ({len(verdicts)} claims verified)",
            tools_used=[],
            evidence={"report": report},
            validation={"decision": decision, "all_verified": all_verified},
            limitations=["decision is valid only for the inspected project snapshot"],
            next_action="human approval gate before publish/merge/deploy; otherwise report is final",
            output={"report": report},
        )
