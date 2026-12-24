"""Shared-key access gate, workflow limit and workflow history tests."""

import base64
import os
import subprocess
import sys
import uuid
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import proofgrid.api.app as app_mod
import proofgrid.orchestration.engine as engine_mod
from proofgrid.api.app import app
from proofgrid.db.session import Base, init_engine, session_local
from proofgrid.orchestration.engine import WorkflowEngine, WorkflowLimitError

CLEAN = "evaluation/fixtures/clean_project"


def _engine():
    return WorkflowEngine(session=session_local()())


def _basic(user: str, password: str) -> dict:
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def test_gate_off_when_no_key_is_configured(monkeypatch):
    monkeypatch.setattr(app_mod, "config", replace(app_mod.config, access_key=""))
    client = TestClient(app)
    assert client.get("/workspaces").status_code == 200
    assert client.get("/").status_code == 200


def test_gate_blocks_requests_without_key(monkeypatch):
    monkeypatch.setattr(app_mod, "config", replace(app_mod.config, access_key="test-access-key"))
    client = TestClient(app)
    for path in ("/", "/workspaces", "/agents", "/tools", "/static/app.js"):
        resp = client.get(path)
        assert resp.status_code == 401, path
        assert resp.headers.get("www-authenticate", "").startswith("Basic")
    # health stays open for hosting health checks
    assert client.get("/health").status_code == 200


def test_gate_rejects_wrong_key_and_wrong_user(monkeypatch):
    monkeypatch.setattr(app_mod, "config", replace(app_mod.config, access_key="test-access-key"))
    client = TestClient(app)
    assert client.get("/workspaces", headers={"X-ProofGrid-Key": "wrong"}).status_code == 401
    assert client.get("/workspaces", headers=_basic("proofgrid", "wrong")).status_code == 401
    assert client.get("/workspaces", headers=_basic("admin", "test-access-key")).status_code == 401
    assert client.get("/workspaces", headers={"Authorization": "Basic not-base64"}).status_code == 401


def test_gate_accepts_header_and_basic_auth(monkeypatch):
    monkeypatch.setattr(app_mod, "config", replace(app_mod.config, access_key="test-access-key"))
    client = TestClient(app)
    assert client.get("/workspaces", headers={"X-ProofGrid-Key": "test-access-key"}).status_code == 200
    assert client.get("/workspaces", headers=_basic("proofgrid", "test-access-key")).status_code == 200
    assert client.get("/", headers=_basic("proofgrid", "test-access-key")).status_code == 200


def test_gate_blocks_mutating_requests_without_key(monkeypatch):
    monkeypatch.setattr(app_mod, "config", replace(app_mod.config, access_key="test-access-key"))
    client = TestClient(app)
    resp = client.post("/workspaces", json={"name": "anon", "user_email": "anon@test.local"})
    assert resp.status_code == 401
    ok = client.post(
        "/workspaces",
        json={"name": "allowed", "user_email": "allowed@test.local"},
        headers={"X-ProofGrid-Key": "test-access-key"},
    )
    assert ok.status_code == 200


def test_production_requires_access_key(tmp_path):
    root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env.update(
        {
            "APP_ENV": "production",
            "PROOFGRID_ACCESS_KEY": "",
            "DATABASE_URL": f"sqlite:///{tmp_path / 'prod.sqlite'}",
            "PYTHONPATH": str(root / "src"),
        }
    )
    proc = subprocess.run(
        [sys.executable, "-c", "import proofgrid.api.app"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    assert "PROOFGRID_ACCESS_KEY must be set" in proc.stderr
    env["PROOFGRID_ACCESS_KEY"] = "prod-test-key"
    proc = subprocess.run(
        [sys.executable, "-c", "import proofgrid.api.app"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr


def test_active_workflow_limit_enforced_in_engine(monkeypatch):
    monkeypatch.setattr(engine_mod, "config", replace(engine_mod.config, max_workflows=2))
    engine = _engine()
    ws = engine.create_workspace(f"limit{uuid.uuid4().hex}@test.local", "limit")
    proj = engine.create_project(ws, "limit", CLEAN, "path")
    wf1 = engine.create_workflow(proj)
    wf2 = engine.create_workflow(proj)
    with pytest.raises(WorkflowLimitError):
        engine.create_workflow(proj)
    assert engine.active_workflow_count() == 2
    # Cancelling an active workflow frees a slot.
    engine.cancel(wf1.id)
    wf3 = engine.create_workflow(proj)
    assert engine.active_workflow_count() == 2
    # Completed workflows do not count toward the active limit.
    engine.run_workflow(wf2.id)
    assert engine.active_workflow_count() == 1
    assert wf3.status == "pending"
    engine.session.close()


def test_workflow_limit_returns_429_over_http(monkeypatch):
    monkeypatch.setattr(engine_mod, "config", replace(engine_mod.config, max_workflows=1))
    client = TestClient(app)
    ws = client.post(
        "/workspaces", json={"name": "api-limit", "user_email": f"{uuid.uuid4().hex}@test.local"}
    )
    assert ws.status_code == 200
    proj = client.post(
        "/projects",
        json={"workspace_id": ws.json()["id"], "name": "clean", "source_path": CLEAN, "kind": "path"},
    )
    assert proj.status_code == 200
    project_id = proj.json()["id"]
    first = client.post("/workflows", json={"project_id": project_id})
    assert first.status_code == 200
    second = client.post("/workflows", json={"project_id": project_id})
    assert second.status_code == 429
    assert "active workflow limit" in second.json()["detail"]
    # Cancel the active one, then creation works again.
    assert client.post(f"/workflows/{first.json()['id']}/cancel").status_code == 200
    third = client.post("/workflows", json={"project_id": project_id})
    assert third.status_code == 200


def test_rate_limit_blocks_after_limit_and_returns_retry_after(monkeypatch):
    monkeypatch.setattr(app_mod, "config", replace(app_mod.config, rate_limit_per_minute=3))
    client = TestClient(app, client=("203.0.113.10", 50000))
    for _ in range(3):
        assert client.get("/agents").status_code == 200
    blocked = client.get("/agents")
    assert blocked.status_code == 429
    assert "rate limit" in blocked.json()["detail"]
    assert int(blocked.headers["retry-after"]) >= 1
    # A blocked request does not use a slot, so the limit stays at 3 per minute.
    assert client.get("/agents").status_code == 429
    # /health stays open and does not count toward the limit.
    for _ in range(5):
        assert client.get("/health").status_code == 200


def test_rate_limit_is_per_ip_and_runs_before_gate(monkeypatch):
    monkeypatch.setattr(
        app_mod,
        "config",
        replace(app_mod.config, access_key="test-access-key", rate_limit_per_minute=2),
    )
    client_a = TestClient(app, client=("203.0.113.20", 50000))
    client_b = TestClient(app, client=("203.0.113.21", 50000))
    # Requests without a key still use a slot (key guessing is limited too).
    assert client_a.get("/agents").status_code == 401
    assert client_a.get("/agents").status_code == 401
    assert client_a.get("/agents").status_code == 429
    # Another IP is not affected and a correct key works within its own limit.
    assert client_b.get("/agents", headers={"X-ProofGrid-Key": "test-access-key"}).status_code == 200


def test_rate_limit_zero_disables_limit(monkeypatch):
    monkeypatch.setattr(app_mod, "config", replace(app_mod.config, rate_limit_per_minute=0))
    client = TestClient(app, client=("203.0.113.30", 50000))
    for _ in range(10):
        assert client.get("/agents").status_code == 200


def test_rate_limit_uses_forwarded_header_only_when_trusted(monkeypatch):
    # Default: X-Forwarded-For is ignored, so it cannot bypass the limit.
    monkeypatch.setattr(
        app_mod, "config", replace(app_mod.config, rate_limit_per_minute=1, trust_proxy_headers=False)
    )
    client = TestClient(app, client=("203.0.113.40", 50000))
    assert client.get("/agents", headers={"X-Forwarded-For": "198.51.100.1"}).status_code == 200
    assert client.get("/agents", headers={"X-Forwarded-For": "198.51.100.2"}).status_code == 429
    # When trusted (behind a proxy such as Render), the last entry is the client IP.
    app_mod.reset_rate_limits()
    monkeypatch.setattr(
        app_mod, "config", replace(app_mod.config, rate_limit_per_minute=1, trust_proxy_headers=True)
    )
    assert client.get("/agents", headers={"X-Forwarded-For": "198.51.100.1"}).status_code == 200
    assert client.get("/agents", headers={"X-Forwarded-For": "198.51.100.1"}).status_code == 429
    assert client.get("/agents", headers={"X-Forwarded-For": "198.51.100.2"}).status_code == 200


def test_workflow_history_lists_runs_with_decision(monkeypatch):
    # Start from a clean database so only this test's workflows are listed.
    db_path = f"/tmp/hist_{uuid.uuid4().hex}.sqlite"
    from proofgrid.db.session import get_engine as ge

    init_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=ge())
    client = TestClient(app)
    ws = client.post(
        "/workspaces", json={"name": "hist", "user_email": f"{uuid.uuid4().hex}@test.local"}
    ).json()
    proj = client.post(
        "/projects",
        json={"workspace_id": ws["id"], "name": "clean", "source_path": CLEAN, "kind": "path"},
    ).json()
    wf = client.post("/workflows", json={"project_id": proj["id"]}).json()
    run = client.post(f"/workflows/{wf['id']}/run")
    assert run.status_code == 200
    rows = client.get("/workflows?limit=5")
    assert rows.status_code == 200
    data = rows.json()
    assert len(data) == 1
    assert data[0]["id"] == wf["id"]
    assert data[0]["project_name"] == "clean"
    assert data[0]["status"] == "completed"
    assert data[0]["decision"] == "release_ready"
    assert data[0]["created_at"]
