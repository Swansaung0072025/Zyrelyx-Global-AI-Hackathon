#!/usr/bin/env python3
"""ProofGrid — one-command smoke test.

Verifies the full vertical slice works end-to-end:
- Health endpoint responds
- Agents and tools catalogs return
- Clean fixture workflow runs → release_ready
- Defective fixture workflow runs → blocked
- Evidence artifacts are downloadable with matching SHA-256 hashes

Usage:
    PYTHONPATH=src .venv/Scripts/python.exe smoke_test.py
"""

import json
import os
import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, "src")

from fastapi.testclient import TestClient
from proofgrid.api.app import app
from proofgrid.core.config import config
from proofgrid.db.session import init_engine, session_local, Base, get_engine
from proofgrid.db.models import User, Workspace, Project
from proofgrid.orchestration.engine import WorkflowEngine


def _fresh_db():
    db_path = os.path.join(tempfile.gettempdir(), f"smoke_{uuid.uuid4().hex}.sqlite")
    if os.path.exists(db_path):
        os.remove(db_path)
    init_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=get_engine())
    SessionLocal = session_local()
    return SessionLocal()


def check(condition, msg):
    if not condition:
        print(f"  ✗ FAIL: {msg}")
        sys.exit(1)
    print(f"  ✓ {msg}")


def main():
    print("=" * 60)
    print("ProofGrid Smoke Test")
    print("=" * 60)

    # 1. Health endpoint
    print("\n[1/6] Health endpoint...")
    auth = {"X-ProofGrid-Key": config.access_key} if config.access_key else {}
    client = TestClient(app, headers=auth)
    resp = client.get("/health")
    check(resp.status_code == 200, "Health returns 200")
    data = resp.json()
    check(data["status"] == "ok", f"Status is '{data['status']}'")
    check("database" in data, "Database URL reported")
    check("model_provider" in data, "Model provider reported")
    if config.access_key:
        anon = TestClient(app)
        resp = anon.get("/agents")
        check(resp.status_code == 401, "Access gate rejects a request without the key")
        resp = anon.get("/agents", headers={"X-ProofGrid-Key": "wrong-key"})
        check(resp.status_code == 401, "Access gate rejects a wrong key")

    # 2. Agents catalog
    print("\n[2/6] Agents catalog...")
    resp = client.get("/agents")
    check(resp.status_code == 200, "Agents endpoint returns 200")
    agents = resp.json()
    check(len(agents) == 7, f"7 agents returned (got {len(agents)})")
    expected = {
        "repository_inspector", "static_analyzer", "test_executor",
        "dependency_auditor", "remediation_proposer",
        "independent_verifier", "release_decision",
    }
    names = {a["name"] for a in agents}
    check(names == expected, "All 7 specialist agents present")

    # 3. Tools catalog
    print("\n[3/6] Tools catalog...")
    resp = client.get("/tools")
    check(resp.status_code == 200, "Tools endpoint returns 200")
    tools = resp.json()
    tool_names = {t["name"] for t in tools}
    expected_tools = {
        "project_inspect", "read_file", "python_compile", "run_pytest",
        "dependency_audit", "secret_scan", "generate_diff", "archive_safety_check",
    }
    check(expected_tools.issubset(tool_names), "All 8 deterministic tools present")

    # 4. Clean fixture → release_ready
    print("\n[4/6] Clean fixture workflow...")
    s = _fresh_db()
    engine = WorkflowEngine(session=s)
    u = User(email=f"smoke{uuid.uuid4().hex}@test.local")
    s.add(u); s.flush()
    ws = Workspace(user_id=u.id, name="smoke test")
    s.add(ws); s.flush()
    pr = Project(workspace_id=ws.id, name="clean", kind="path",
                 source_path="evaluation/fixtures/clean_project")
    s.add(pr); s.flush()
    wf = engine.create_workflow(pr)
    result = engine.run_workflow(wf.id)
    check(result.status == "completed", f"Workflow completed (got {result.status})")
    check(result.result.get("report", {}).get("decision") == "release_ready",
          "Decision is release_ready")
    s.close()

    # 5. Defective fixture → blocked
    print("\n[5/6] Defective fixture workflow...")
    s = _fresh_db()
    engine = WorkflowEngine(session=s)
    u = User(email=f"smoke2{uuid.uuid4().hex}@test.local")
    s.add(u); s.flush()
    ws = Workspace(user_id=u.id, name="smoke test 2")
    s.add(ws); s.flush()
    pr = Project(workspace_id=ws.id, name="defective", kind="path",
                 source_path="evaluation/fixtures/defective_project")
    s.add(pr); s.flush()
    wf = engine.create_workflow(pr)
    result = engine.run_workflow(wf.id)
    check(result.status == "completed", f"Workflow completed (got {result.status})")
    check(result.result.get("report", {}).get("decision") == "blocked",
          "Decision is blocked")
    conditions = result.result.get("report", {}).get("conditions", [])
    check(len(conditions) > 0, f"Blocked with {len(conditions)} condition(s)")
    s.close()

    # 6. Evidence artifacts
    print("\n[6/6] Evidence artifacts...")
    s = _fresh_db()
    engine = WorkflowEngine(session=s)
    u = User(email=f"smoke3{uuid.uuid4().hex}@test.local")
    s.add(u); s.flush()
    ws = Workspace(user_id=u.id, name="smoke test 3")
    s.add(ws); s.flush()
    pr = Project(workspace_id=ws.id, name="evidence", kind="path",
                 source_path="evaluation/fixtures/clean_project")
    s.add(pr); s.flush()
    wf = engine.create_workflow(pr)
    engine.run_workflow(wf.id)
    from proofgrid.db.models import Evidence
    evid = s.query(Evidence).filter_by(workflow_id=wf.id).all()
    check(len(evid) >= 3, f"{len(evid)} evidence artifacts recorded")
    for e in evid[:3]:
        p = Path(e.ref_path)
        check(p.exists(), f"Evidence file exists: {p.name}")
        if e.content_hash:
            import hashlib
            actual = hashlib.sha256(p.read_bytes()).hexdigest()
            check(actual == e.content_hash, f"SHA-256 matches for {p.name}")
    s.close()

    print("\n" + "=" * 60)
    print("All smoke tests passed! ProofGrid is working correctly.")
    print("=" * 60)


if __name__ == "__main__":
    main()
