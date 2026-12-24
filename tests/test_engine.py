import glob
import os
import tempfile
import uuid

import pytest

from proofgrid.db.models import Evidence, Task
from proofgrid.db.session import init_engine, session_local, Base, get_engine
from proofgrid.orchestration.engine import WorkflowEngine

PASS_DATA = "evaluation/fixtures/clean_project"
FAIL_DATA = "evaluation/fixtures/defective_project"
AGENTS = [
    "repository_inspector",
    "static_analyzer",
    "test_executor",
    "dependency_auditor",
    "independent_verifier",
    "release_decision",
]


def setup_function(function):
    db_path = os.path.join(tempfile.gettempdir(), f"proofgrid_test_{uuid.uuid4().hex}.sqlite")
    for path in glob.glob(db_path + "*"):
        os.remove(path)
    init_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=get_engine())


def _make_workflow(engine, project_source):
    ws = engine.create_workspace("demo@proofgrid.local", "test workspace")
    proj = engine.create_project(ws, "fixture", project_source, "path")
    wf = engine.create_workflow(proj)
    return ws, proj, wf


def _engine():
    return WorkflowEngine(session=session_local()())


def test_clean_project_releases():
    engine = _engine()
    ws, proj, wf = _make_workflow(engine, PASS_DATA)
    result = engine.run_workflow(wf.id)
    assert result.status == "completed"
    report = result.result.get("report", {})
    assert report.get("decision") == "release_ready", report
    tasks = engine.session.query(Task).filter_by(workflow_id=wf.id).all()
    statuses = {t.agent_name: t.status for t in tasks}
    for name in AGENTS:
        assert name in statuses, statuses
    evid = engine.session.query(Evidence).filter_by(workflow_id=wf.id).all()
    assert len(evid) >= 3, [e.kind for e in evid]


def test_defective_project_blocked():
    engine = _engine()
    ws, proj, wf = _make_workflow(engine, FAIL_DATA)
    result = engine.run_workflow(wf.id)
    assert result.status == "completed", result.status
    report = result.result.get("report", {})
    assert report.get("decision") == "blocked", report
    assert len(report.get("conditions", [])) > 0, report
    tasks = engine.session.query(Task).filter_by(workflow_id=wf.id).all()
    statuses = {t.agent_name: t.status for t in tasks}
    assert statuses.get("independent_verifier") in {"rejected", "verified"}, statuses
    kinds = {e.kind for e in engine.session.query(Evidence).filter_by(workflow_id=wf.id).all()}
    assert "test_output" in kinds, kinds
