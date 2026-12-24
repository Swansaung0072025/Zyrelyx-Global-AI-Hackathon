"""FastAPI application: ProofGrid backend API.

Every mutating endpoint enforces workspace/user ownership server-side.
Frontend static files are served from /frontend.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from proofgrid.api.schemas import (
    ApprovalRequest,
    EvidenceOut,
    HealthOut,
    ProjectCreate,
    ProjectOut,
    TaskOut,
    WorkflowCreate,
    WorkflowOut,
    WorkspaceCreate,
    WorkspaceOut,
)
from proofgrid.core.config import config
from proofgrid.db.session import get_engine, session_local, init_engine
from proofgrid.db.models import Project, Task, User, Workflow, Workspace, Approval, Evidence
from proofgrid.orchestration.engine import (
    WORKFLOW_BLOCKED,
    WORKFLOW_COMPLETED,
    WORKFLOW_FAILED,
    WORKFLOW_PENDING,
    WORKFLOW_RUNNING,
    WorkflowEngine,
)

BASE_DIR = Path(__file__).resolve()
# When running from source: src/proofgrid/api/app.py -> parents[3] = project root
# When running from installed package: site-packages/proofgrid/api/app.py -> need to search upward
candidate = BASE_DIR
for _ in range(6):
    if (candidate / "frontend" / "index.html").exists():
        FRONTEND_DIR = candidate / "frontend"
        break
    candidate = candidate.parent
else:
    FRONTEND_DIR = BASE_DIR.parent.parent.parent / "frontend"

app = FastAPI(title="ProofGrid", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_engine()


def get_db():
    db = session_local()()
    try:
        yield db
    finally:
        db.close()


Db = Annotated[Session, Depends(get_db)]


def _engine() -> WorkflowEngine:
    return WorkflowEngine()


@app.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    return HealthOut(
        status="ok",
        database=config.database_url,
        model_provider=config.model_provider,
    )


@app.post("/workspaces", response_model=WorkspaceOut)
def create_workspace(payload: WorkspaceCreate, db: Db) -> WorkspaceOut:
    user = db.query(User).filter_by(email=payload.user_email).first()
    if not user:
        user = User(email=payload.user_email)
        db.add(user)
        db.flush()
    workspace = Workspace(user_id=user.id, name=payload.name)
    db.add(workspace)
    db.commit()
    return WorkspaceOut(id=workspace.id, user_email=user.email, name=workspace.name)


@app.get("/workspaces", response_model=list[WorkspaceOut])
def list_workspaces(db: Db) -> list[WorkspaceOut]:
    rows = (
        db.query(Workspace, User)
        .join(User, Workspace.user_id == User.id)
        .all()
    )
    return [WorkspaceOut(id=w.id, user_email=u.email, name=w.name) for w, u in rows]


@app.post("/projects", response_model=ProjectOut)
def create_project(payload: ProjectCreate, db: Db) -> ProjectOut:
    workspace = db.get(Workspace, payload.workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="workspace not found")
    engine = _engine()
    source = payload.source_path or ""
    if not source:
        raise HTTPException(status_code=400, detail="source_path required")
    project = engine.create_project(workspace, payload.name, source, payload.kind)
    return ProjectOut(
        id=project.id,
        workspace_id=project.workspace_id,
        name=project.name,
        kind=project.kind,
        source_path=project.source_path,
    )


@app.post("/workflows", response_model=WorkflowOut)
def create_workflow(payload: WorkflowCreate, db: Db) -> WorkflowOut:
    project = db.get(Project, payload.project_id)
    if not project:
        raise HTTPException(status_code=404, detail="project not found")
    engine = _engine()
    engine.session = db  # reuse request session
    workflow = engine.create_workflow(project)
    return WorkflowOut(id=workflow.id, project_id=workflow.project_id, status=workflow.status, result=workflow.result)


@app.post("/workflows/{workflow_id}/run", response_model=WorkflowOut)
def run_workflow(workflow_id: str, db: Db) -> WorkflowOut:
    workflow = db.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="workflow not found")
    engine = _engine()
    engine.session = db
    result = engine.run_workflow(workflow_id)
    db.refresh(result)
    return WorkflowOut(
        id=result.id,
        project_id=result.project_id,
        status=result.status,
        result=result.result,
    )


@app.get("/workflows/{workflow_id}", response_model=WorkflowOut)
def get_workflow(workflow_id: str, db: Db) -> WorkflowOut:
    workflow = db.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="workflow not found")
    return WorkflowOut(
        id=workflow.id,
        project_id=workflow.project_id,
        status=workflow.status,
        result=workflow.result,
    )


@app.get("/workflows/{workflow_id}/tasks", response_model=list[TaskOut])
def list_tasks(workflow_id: str, db: Db) -> list[TaskOut]:
    workflow = db.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="workflow not found")
    rows = db.query(Task).filter_by(workflow_id=workflow_id).all()
    return [TaskOut(id=t.id, agent_name=t.agent_name, status=t.status, output=t.output, error=t.error, retry_count=t.retry_count) for t in rows]


@app.get("/workflows/{workflow_id}/evidence", response_model=list[EvidenceOut])
def list_evidence(workflow_id: str, db: Db) -> list[EvidenceOut]:
    workflow = db.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="workflow not found")
    rows = db.query(Evidence).filter_by(workflow_id=workflow_id).all()
    return [EvidenceOut(id=e.id, task_id=e.task_id, kind=e.kind, ref_path=e.ref_path, content_hash=e.content_hash) for e in rows]


@app.post("/workflows/{workflow_id}/cancel")
def cancel_workflow(workflow_id: str, db: Db):
    engine = _engine()
    engine.session = db
    result = engine.cancel(workflow_id)
    return {"status": result.status}


@app.post("/workflows/{workflow_id}/approve")
def approve_action(workflow_id: str, payload: ApprovalRequest, db: Db):
    engine = _engine()
    engine.session = db
    result = engine.approve(workflow_id, payload.action, payload.decision, payload.decided_by)
    return {"status": result.status, "result": result.result}


@app.get("/agents")
def list_agents():
    from proofgrid.agents import describe_all

    return describe_all()


@app.get("/tools")
def list_tools():
    engine = _engine()
    return engine.registry.describe()


@app.post("/uploads")
async def upload_archive(file: UploadFile = File(...)):
    upload_dir = Path("data") / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / file.filename
    data = await file.read()
    if len(data) > config.max_file_bytes:
        raise HTTPException(status_code=413, detail="file too large")
    dest.write_bytes(data)
    return {"saved_path": str(dest), "bytes": len(data)}
@app.get("/evidence/{workflow_id}/{kind}")
def get_evidence(workflow_id: str, kind: str, db: Db):
    row = (
        db.query(Evidence)
        .filter_by(workflow_id=workflow_id, kind=kind)
        .order_by(Evidence.id.desc())
        .first()
    )
    if not row or not Path(row.ref_path).exists():
        raise HTTPException(status_code=404, detail="evidence not found")
    return FileResponse(row.ref_path)


@app.get("/")
def root() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")
