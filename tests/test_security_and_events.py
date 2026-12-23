"""Security and observability regression tests.

Covers:
- upload filename sanitization (no path traversal, zip-only)
- project intake restricted to allowed source roots
- archive extraction rejects traversal archives
- real execution events are persisted and exposed through the API
- human approval gate blocks, then resumes on approve, fails on reject
"""

import io
import os
import tempfile
import uuid
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import proofgrid.orchestration.engine as engine_mod
from proofgrid.api.app import app
from proofgrid.db.models import Approval, Task, User, Workspace
from proofgrid.db.session import Base, get_engine, init_engine, session_local
from proofgrid.orchestration.engine import OrchestrationError, WorkflowEngine

CLEAN = "evaluation/fixtures/clean_project"


def _fresh_db():
    db_path = os.path.join(tempfile.gettempdir(), f"sec_test_{uuid.uuid4().hex}.sqlite")
    init_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=get_engine())
    return session_local()()


def _engine():
    return WorkflowEngine(session=_fresh_db())


def _clean_zip_bytes() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("app.py", "def add(a, b):\n    return a + b\n")
        zf.writestr("test_app.py", "from app import add\n\ndef test_add():\n    assert add(1, 2) == 3\n")
    return buf.getvalue()


def test_upload_neutralizes_traversal_filename():
    client = TestClient(app)
    resp = client.post(
        "/uploads",
        files={"file": ("../../evil.zip", _clean_zip_bytes(), "application/zip")},
    )
    assert resp.status_code in {200, 400}
    if resp.status_code == 200:
        saved = Path(resp.json()["saved_path"])
        assert saved.parent == Path("data/uploads")
        assert saved.resolve().is_relative_to(Path("data/uploads").resolve())
        assert saved.name != "evil.zip"
        assert not Path("evil.zip").exists()
        saved.unlink()


def test_upload_rejects_non_zip():
    client = TestClient(app)
    resp = client.post(
        "/uploads",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 400


def test_upload_stores_zip_under_generated_name():
    client = TestClient(app)
    resp = client.post(
        "/uploads",
        files={"file": ("my project!.zip", _clean_zip_bytes(), "application/zip")},
    )
    assert resp.status_code == 400  # unsafe characters are refused
    resp = client.post(
        "/uploads",
        files={"file": ("my-project.zip", _clean_zip_bytes(), "application/zip")},
    )
    assert resp.status_code == 200
    saved = Path(resp.json()["saved_path"])
    assert saved.parent == Path("data/uploads")
    assert saved.name != "my-project.zip"
    assert saved.exists()
    saved.unlink()


def test_project_source_outside_allowed_roots_rejected():
    engine = _engine()
    ws = engine.create_workspace(f"sec{uuid.uuid4().hex}@test.local", "sec")
    with pytest.raises(OrchestrationError):
        engine.create_project(ws, "etc", "/etc", "path")
    engine.session.close()


def test_project_archive_traversal_rejected_at_intake(tmp_path):
    engine = _engine()
    ws = engine.create_workspace(f"sec{uuid.uuid4().hex}@test.local", "sec")
    bad = Path("data/uploads") / f"bad-{uuid.uuid4().hex}.zip"
    bad.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(bad, "w") as zf:
        zf.writestr("../escape.txt", "x")
    try:
        with pytest.raises(OrchestrationError):
            engine.create_project(ws, "bad", str(bad), "archive")
    finally:
        bad.unlink(missing_ok=True)
        engine.session.close()


def test_events_endpoint_returns_real_events():
    engine = _engine()
    ws = engine.create_workspace(f"evt{uuid.uuid4().hex}@test.local", "evt")
    proj = engine.create_project(ws, "clean", CLEAN, "path")
    wf = engine.create_workflow(proj)
    result = engine.run_workflow(wf.id)
    assert result.status == "completed"
    engine.session.close()

    client = TestClient(app)
    resp = client.get(f"/workflows/{wf.id}/events")
    assert resp.status_code == 200
    events = resp.json()
    types = [e["type"] for e in events]
    assert "workflow.created" in types
    assert "task.started" in types
    assert "task.finished" in types
    assert "workflow.finished" in types
    started_agents = {
        e["payload"].get("agent") for e in events if e["type"] == "task.started"
    }
    assert len(started_agents) == 7


def test_approval_gate_blocks_then_resumes(monkeypatch):
    engine = _engine()
    monkeypatch.setattr(engine_mod, "config", replace(engine_mod.config, demo_mode=False))
    ws = engine.create_workspace(f"gate{uuid.uuid4().hex}@test.local", "gate")
    proj = engine.create_project(ws, "clean", CLEAN, "path")
    definition = engine.default_definition(proj.source_path)
    for spec in definition["tasks"]:
        if spec["agent"] == "release_decision":
            spec["input"]["demand_approval"] = True
    wf = engine.create_workflow(proj, definition)
    blocked = engine.run_workflow(wf.id)
    assert blocked.status == "blocked"
    engine.session.expire_all()
    assert engine.session.get(type(blocked), blocked.id).status == "blocked"  # persisted
    pending = (
        engine.session.query(Approval)
        .filter_by(workflow_id=wf.id, action="release_publish", status="pending")
        .one()
    )
    verify_before = (
        engine.session.query(Task)
        .filter_by(workflow_id=wf.id, agent_name="independent_verifier")
        .one()
    )
    verify_finished = verify_before.finished_at

    approved = engine.approve(wf.id, "release_publish", True, "tester")
    assert approved.status == "completed"
    assert approved.result["report"]["decision"] == "release_ready"
    assert (
        engine.session.query(Approval).filter_by(workflow_id=wf.id).one().status
        == "approved"
    )
    verify_after = (
        engine.session.query(Task)
        .filter_by(workflow_id=wf.id, agent_name="independent_verifier")
        .one()
    )
    # resume did not re-run already-decided work
    assert verify_after.finished_at == verify_finished
    engine.session.close()


def test_approval_rejected_fails_workflow(monkeypatch):
    engine = _engine()
    monkeypatch.setattr(engine_mod, "config", replace(engine_mod.config, demo_mode=False))
    ws = engine.create_workspace(f"rej{uuid.uuid4().hex}@test.local", "rej")
    proj = engine.create_project(ws, "clean", CLEAN, "path")
    definition = engine.default_definition(proj.source_path)
    for spec in definition["tasks"]:
        if spec["agent"] == "release_decision":
            spec["input"]["demand_approval"] = True
    wf = engine.create_workflow(proj, definition)
    assert engine.run_workflow(wf.id).status == "blocked"
    engine.session.expire_all()
    rejected = engine.approve(wf.id, "release_publish", False, "tester")
    assert rejected.status == "failed"
    engine.session.expire_all()
    assert engine.session.get(type(rejected), rejected.id).status == "failed"
    engine.session.close()
