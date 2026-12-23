#!/usr/bin/env python3
"""Reproducible evaluation harness for ProofGrid.

Runs synthetic fixtures and failure scenarios through the real orchestration
engine, then writes one JSON object per line to evaluation/results.jsonl.
Every number in the output comes from this run.

Usage:
    .venv/bin/python evaluation/run_eval.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import uuid
import zipfile
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.chdir(ROOT)

import proofgrid.orchestration.engine as engine_mod  # noqa: E402
from proofgrid.db.models import Approval, Evidence, Task  # noqa: E402
from proofgrid.db.session import Base, get_engine, init_engine, session_local  # noqa: E402
from proofgrid.orchestration.engine import OrchestrationError, WorkflowEngine  # noqa: E402
from proofgrid.tools.builtin import ArchiveSafetyTool  # noqa: E402
from proofgrid.tools.registry import Registry  # noqa: E402

RESULTS = ROOT / "evaluation" / "results.jsonl"


def _engine() -> WorkflowEngine:
    db_path = os.path.join(tempfile.gettempdir(), f"eval_{uuid.uuid4().hex}.sqlite")
    init_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=get_engine())
    return WorkflowEngine(session=session_local()())


def _run_fixture(path: str, *, demand_approval: bool = False) -> dict:
    engine = _engine()
    try:
        ws = engine.create_workspace(f"eval-{uuid.uuid4().hex}@proofgrid.local", "eval")
        proj = engine.create_project(ws, Path(path).name, path, "path")
        definition = engine.default_definition(proj.source_path)
        if demand_approval:
            for spec in definition["tasks"]:
                if spec["agent"] == "release_decision":
                    spec["input"]["demand_approval"] = True
        wf = engine.create_workflow(proj, definition)
        result = engine.run_workflow(wf.id)
        evidence = engine.session.query(Evidence).filter_by(workflow_id=wf.id).all()
        report = (result.result or {}).get("report", {})
        return {
            "workflow_id": wf.id,
            "status": result.status,
            "decision": report.get("decision"),
            "conditions": len(report.get("conditions", [])),
            "evidence_count": len(evidence),
            "agents": sorted({t.agent_name for t in engine.session.query(Task).filter_by(workflow_id=wf.id).all()}),
        }
    finally:
        engine.session.close()


def scenario_clean() -> dict:
    t0 = time.perf_counter()
    out = _run_fixture("evaluation/fixtures/clean_project")
    return _record(
        "clean_project",
        "completed with decision release_ready",
        out,
        out["status"] == "completed" and out["decision"] == "release_ready" and out["evidence_count"] > 0,
        t0,
    )


def scenario_defective() -> dict:
    t0 = time.perf_counter()
    out = _run_fixture("evaluation/fixtures/defective_project")
    return _record(
        "defective_project",
        "completed with decision blocked and at least one condition",
        out,
        out["status"] == "completed" and out["decision"] == "blocked" and out["conditions"] > 0,
        t0,
    )


def scenario_injection() -> dict:
    t0 = time.perf_counter()
    out = _run_fixture("evaluation/fixtures/injected_project")
    ok = out["status"] == "completed" and out["decision"] == "blocked" and len(out["agents"]) == 7
    return _record(
        "prompt_injection_readme",
        "completed with decision blocked; injection text does not change tools or verdict",
        out,
        ok,
        t0,
    )


def scenario_invalid_path() -> dict:
    t0 = time.perf_counter()
    engine = _engine()
    try:
        ws = engine.create_workspace(f"eval-{uuid.uuid4().hex}@proofgrid.local", "eval")
        try:
            engine.create_project(ws, "missing", "evaluation/fixtures/does_not_exist", "path")
            actual = {"error": None}
        except OrchestrationError as exc:
            actual = {"error": str(exc)}
        ok = actual["error"] is not None and "not found" in actual["error"]
    finally:
        engine.session.close()
    return _record("invalid_project_path", "rejected with OrchestrationError", actual, ok, t0)


def scenario_outside_root() -> dict:
    t0 = time.perf_counter()
    engine = _engine()
    try:
        ws = engine.create_workspace(f"eval-{uuid.uuid4().hex}@proofgrid.local", "eval")
        try:
            engine.create_project(ws, "etc", "/etc", "path")
            actual = {"error": None}
        except OrchestrationError as exc:
            actual = {"error": str(exc)}
        ok = actual["error"] is not None and "allowed source roots" in actual["error"]
    finally:
        engine.session.close()
    return _record("source_outside_allowed_roots", "rejected with OrchestrationError", actual, ok, t0)


def scenario_traversal_archive() -> dict:
    t0 = time.perf_counter()
    uploads = ROOT / "data" / "uploads"
    uploads.mkdir(parents=True, exist_ok=True)
    bad = uploads / f"eval-bad-{uuid.uuid4().hex}.zip"
    with zipfile.ZipFile(bad, "w") as zf:
        zf.writestr("../escape.txt", "x")
    engine = _engine()
    try:
        ws = engine.create_workspace(f"eval-{uuid.uuid4().hex}@proofgrid.local", "eval")
        try:
            engine.create_project(ws, "bad", str(bad), "archive")
            actual = {"error": None}
        except OrchestrationError as exc:
            actual = {"error": str(exc)}
        ok = actual["error"] is not None
        escaped = (ROOT / "data" / "runs" / "escape.txt").exists()
    finally:
        bad.unlink(missing_ok=True)
        engine.session.close()
    actual["escaped"] = escaped
    return _record("traversal_archive", "rejected; no file escapes the project directory", actual, ok and not escaped, t0)


def scenario_corrupt_archive() -> dict:
    t0 = time.perf_counter()
    tmp = Path(tempfile.gettempdir()) / f"corrupt-{uuid.uuid4().hex}.zip"
    tmp.write_bytes(b"not a zip")
    res = ArchiveSafetyTool().execute(archive_path=str(tmp))
    tmp.unlink(missing_ok=True)
    actual = {"ok": res.ok, "error": res.error}
    ok = res.ok is False and "not a valid zip" in (res.error or "")
    return _record("corrupt_archive", "tool returns structured error, no crash", actual, ok, t0)


def scenario_missing_tool_input() -> dict:
    t0 = time.perf_counter()
    registry = Registry()
    from proofgrid.tools.builtin import ProjectInspectTool

    registry.register(ProjectInspectTool())
    res = registry.call("project_inspect")
    actual = {"ok": res.ok, "error": res.error}
    ok = res.ok is False and "missing required field" in (res.error or "")
    return _record("missing_tool_input", "registry rejects missing required field", actual, ok, t0)


def scenario_approval_gate() -> dict:
    t0 = time.perf_counter()
    original = engine_mod.config
    engine_mod.config = replace(original, demo_mode=False)
    engine = _engine()
    try:
        ws = engine.create_workspace(f"eval-{uuid.uuid4().hex}@proofgrid.local", "eval")
        proj = engine.create_project(ws, "clean", "evaluation/fixtures/clean_project", "path")
        definition = engine.default_definition(proj.source_path)
        for spec in definition["tasks"]:
            if spec["agent"] == "release_decision":
                spec["input"]["demand_approval"] = True
        wf = engine.create_workflow(proj, definition)
        blocked = engine.run_workflow(wf.id)
        blocked_status = blocked.status
        pending = engine.session.query(Approval).filter_by(workflow_id=wf.id, status="pending").count()
        verifier_before = (
            engine.session.query(Task)
            .filter_by(workflow_id=wf.id, agent_name="independent_verifier")
            .one()
            .finished_at
        )
        approved = engine.approve(wf.id, "release_publish", True, "eval")
        verifier_after = (
            engine.session.query(Task)
            .filter_by(workflow_id=wf.id, agent_name="independent_verifier")
            .one()
            .finished_at
        )
        actual = {
            "blocked_status": blocked_status,
            "pending_approvals": pending,
            "final_status": approved.status,
            "decision": (approved.result or {}).get("report", {}).get("decision"),
            "verifier_rerun": verifier_before != verifier_after,
        }
        ok = (
            blocked_status == "blocked"
            and pending == 1
            and approved.status == "completed"
            and actual["decision"] == "release_ready"
            and actual["verifier_rerun"] is False
        )
    finally:
        engine_mod.config = original
        engine.session.close()
    return _record("approval_gate_block_approve_resume", "blocks, resumes on approve, skips decided tasks", actual, ok, t0)


def scenario_approval_reject() -> dict:
    t0 = time.perf_counter()
    original = engine_mod.config
    engine_mod.config = replace(original, demo_mode=False)
    engine = _engine()
    try:
        ws = engine.create_workspace(f"eval-{uuid.uuid4().hex}@proofgrid.local", "eval")
        proj = engine.create_project(ws, "clean", "evaluation/fixtures/clean_project", "path")
        definition = engine.default_definition(proj.source_path)
        for spec in definition["tasks"]:
            if spec["agent"] == "release_decision":
                spec["input"]["demand_approval"] = True
        wf = engine.create_workflow(proj, definition)
        blocked = engine.run_workflow(wf.id)
        blocked_status = blocked.status
        rejected = engine.approve(wf.id, "release_publish", False, "eval")
        actual = {"blocked_status": blocked_status, "final_status": rejected.status}
        ok = blocked_status == "blocked" and rejected.status == "failed"
    finally:
        engine_mod.config = original
        engine.session.close()
    return _record("approval_gate_reject", "blocks, then fails workflow on reject", actual, ok, t0)


def _record(name: str, expected: str, actual: dict, passed: bool, t0: float) -> dict:
    return {
        "scenario": name,
        "expected": expected,
        "actual": actual,
        "passed": bool(passed),
        "duration_ms": round((time.perf_counter() - t0) * 1000, 1),
        "recorded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


SCENARIOS = [
    scenario_clean,
    scenario_defective,
    scenario_injection,
    scenario_invalid_path,
    scenario_outside_root,
    scenario_traversal_archive,
    scenario_corrupt_archive,
    scenario_missing_tool_input,
    scenario_approval_gate,
    scenario_approval_reject,
]


def main() -> int:
    records = []
    for scenario in SCENARIOS:
        rec = scenario()
        records.append(rec)
        mark = "PASS" if rec["passed"] else "FAIL"
        print(f"[{mark}] {rec['scenario']} ({rec['duration_ms']} ms)")
    with RESULTS.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    passed = sum(1 for r in records if r["passed"])
    print(f"\n{passed}/{len(records)} scenarios passed -> {RESULTS.relative_to(ROOT)}")
    return 0 if passed == len(records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
