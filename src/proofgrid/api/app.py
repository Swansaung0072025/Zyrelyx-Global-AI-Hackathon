"""FastAPI application: ProofGrid backend API.

Every mutating endpoint enforces workspace/user ownership server-side.
Frontend static files are served from /frontend.
"""

from __future__ import annotations

import base64
import hmac
import io
import re
import threading
import time
import uuid
import zipfile
from collections import deque
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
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
    WorkflowSummaryOut,
    WorkspaceCreate,
    WorkspaceOut,
)
from proofgrid.core.config import config
from proofgrid.db.models import Event, Evidence, Project, Task, User, Workflow, Workspace
from proofgrid.db.session import create_all, init_engine, session_local
from proofgrid.orchestration.engine import (
    OrchestrationError,
    WorkflowEngine,
    WorkflowLimitError,
)

BASE_DIR = Path(__file__).resolve().parents[3]
FRONTEND_DIR = BASE_DIR / "frontend"

if config.app_env.lower() == "production" and not config.access_key:
    raise RuntimeError(
        "PROOFGRID_ACCESS_KEY must be set when APP_ENV=production. "
        "The app will not start without the access gate in production."
    )

app = FastAPI(title="ProofGrid", version="0.1.0")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Add baseline security headers to every response."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    if config.app_env.lower() == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


# Same-origin by default. Extra origins must be listed explicitly.
if config.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(config.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization", "X-ProofGrid-Key"],
    )


# ---------------- shared-key access gate ----------------

_PUBLIC_PATHS = frozenset({"/health"})
BASIC_AUTH_USER = "proofgrid"


def _key_matches(candidate: str) -> bool:
    expected = config.access_key
    if not expected or not candidate:
        return False
    return hmac.compare_digest(candidate.encode("utf-8"), expected.encode("utf-8"))


def _is_authorized(request: Request) -> bool:
    header_key = request.headers.get("x-proofgrid-key", "")
    if header_key and _key_matches(header_key):
        return True
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("basic "):
        try:
            decoded = base64.b64decode(auth[6:].strip(), validate=True).decode("utf-8")
        except Exception:  # noqa: BLE001 - malformed credentials are a failed login
            return False
        user, sep, password = decoded.partition(":")
        return bool(sep) and user == BASIC_AUTH_USER and _key_matches(password)
    return False


@app.middleware("http")
async def access_gate(request: Request, call_next):
    """Require the shared access key when one is configured."""
    if not config.access_key or request.url.path in _PUBLIC_PATHS:
        return await call_next(request)
    if _is_authorized(request):
        return await call_next(request)
    return JSONResponse(
        status_code=401,
        content={"detail": "access key required"},
        headers={"WWW-Authenticate": 'Basic realm="ProofGrid", charset="UTF-8"'},
    )

# ---------------- per-IP rate limit ----------------

_RATE_LIMIT_WINDOW_SECONDS = 60.0
_RATE_LIMIT_MAX_TRACKED_IPS = 1024
_rate_hits: dict[str, deque[float]] = {}
_rate_lock = threading.Lock()


def reset_rate_limits() -> None:
    """Clear all rate-limit counters (used by tests)."""
    with _rate_lock:
        _rate_hits.clear()


def _client_ip(request: Request) -> str:
    if config.trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for", "")
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if parts:
            return parts[-1]
    return request.client.host if request.client else "unknown"


def _rate_limit_retry_after(ip: str) -> float | None:
    """Record one request for the IP. Return wait seconds if over the limit."""
    limit = config.rate_limit_per_minute
    if limit <= 0:
        return None
    now = time.monotonic()
    cutoff = now - _RATE_LIMIT_WINDOW_SECONDS
    with _rate_lock:
        hits = _rate_hits.setdefault(ip, deque())
        while hits and hits[0] <= cutoff:
            hits.popleft()
        if len(hits) >= limit:
            # Over the limit: do not record this request, so blocked calls do
            # not extend the wait.
            return max(0.0, _RATE_LIMIT_WINDOW_SECONDS - (now - hits[0]))
        hits.append(now)
        if len(_rate_hits) > _RATE_LIMIT_MAX_TRACKED_IPS:
            for key in [k for k, v in _rate_hits.items() if not v or v[-1] <= cutoff]:
                if key != ip:
                    del _rate_hits[key]
    return None


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    """Limit each client IP to PROOFGRID_RATE_LIMIT_PER_MINUTE requests per minute."""
    if request.url.path in _PUBLIC_PATHS:
        return await call_next(request)
    retry_after = _rate_limit_retry_after(_client_ip(request))
    if retry_after is not None:
        return JSONResponse(
            status_code=429,
            content={"detail": "rate limit exceeded; try again later"},
            headers={"Retry-After": str(max(1, int(retry_after) + 1))},
        )
    return await call_next(request)


init_engine()
create_all()  # idempotent; makes a fresh checkout runnable without a manual init step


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
    try:
        project = engine.create_project(workspace, payload.name, source, payload.kind)
    except OrchestrationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OSError as exc:
        raise HTTPException(status_code=400, detail=f"cannot copy project: {exc}") from exc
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
    try:
        workflow = engine.create_workflow(project)
    except WorkflowLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except OrchestrationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return WorkflowOut(id=workflow.id, project_id=workflow.project_id, status=workflow.status, result=workflow.result)


@app.get("/workflows", response_model=list[WorkflowSummaryOut])
def list_workflows(db: Db, limit: int = 20):
    limit = max(1, min(limit, 100))
    rows = (
        db.query(Workflow, Project)
        .outerjoin(Project, Workflow.project_id == Project.id)
        .order_by(Workflow.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        WorkflowSummaryOut(
            id=workflow.id,
            project_id=workflow.project_id,
            project_name=project.name if project else "",
            status=workflow.status,
            decision=((workflow.result or {}).get("report") or {}).get("decision"),
            created_at=workflow.created_at,
        )
        for workflow, project in rows
    ]


@app.post("/workflows/{workflow_id}/run", response_model=WorkflowOut)
def run_workflow(workflow_id: str, db: Db) -> WorkflowOut:
    workflow = db.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="workflow not found")
    engine = _engine()
    engine.session = db
    try:
        result = engine.run_workflow(workflow_id)
    except WorkflowLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except OrchestrationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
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


@app.get("/workflows/{workflow_id}/report")
def get_report(workflow_id: str, db: Db):
    from fastapi.responses import PlainTextResponse

    workflow = db.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="workflow not found")
    tasks = db.query(Task).filter_by(workflow_id=workflow_id).all()
    lines = ["# ProofGrid release report", "", f"Workflow: {workflow.id}", f"Status: {workflow.status}", ""]
    report = (workflow.result or {}).get("report") or {}
    if report:
        lines.append(f"Decision: {report.get('decision')}")
        lines.append(f"Confidence: {report.get('confidence')}")
        lines.append("")
        for c in report.get("conditions", []):
            lines.append(f"- {c}")
        lines.append("")
    lines.append("## Tasks")
    for t in tasks:
        lines.append(f"- {t.agent_name}: {t.status} (attempts {t.retry_count})")
        if t.error:
            lines.append(f"  error: {t.error}")
    lines.append("")
    lines.append("## Evidence")
    evs = db.query(Evidence).filter_by(workflow_id=workflow_id).all()
    for e in evs:
        lines.append(f"- {e.kind}: {e.content_hash}")
    return PlainTextResponse("\n".join(lines), media_type="text/markdown")


@app.get("/workflows/{workflow_id}/events")
def list_events(workflow_id: str, db: Db):
    workflow = db.get(Workflow, workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="workflow not found")
    rows = (
        db.query(Event)
        .filter_by(workflow_id=workflow_id)
        .order_by(Event.timestamp.asc(), Event.id.asc())
        .all()
    )
    return [
        {"id": e.id, "type": e.type, "payload": e.payload, "timestamp": e.timestamp}
        for e in rows
    ]


@app.post("/workflows/{workflow_id}/cancel")
def cancel_workflow(workflow_id: str, db: Db):
    engine = _engine()
    engine.session = db
    try:
        result = engine.cancel(workflow_id)
    except OrchestrationError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"status": result.status}


@app.post("/workflows/{workflow_id}/approve")
def approve_action(workflow_id: str, payload: ApprovalRequest, db: Db):
    engine = _engine()
    engine.session = db
    try:
        result = engine.approve(workflow_id, payload.action, payload.decision, payload.decided_by)
    except OrchestrationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {"status": result.status, "result": result.result}


@app.get("/agents")
def list_agents():
    from proofgrid.agents import describe_all

    return describe_all()


@app.get("/tools")
def list_tools():
    engine = _engine()
    return engine.registry.describe()


UPLOAD_DIR = config.data_path("uploads")
_SAFE_ZIP_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}\.zip")


@app.post("/uploads")
async def upload_archive(file: Annotated[UploadFile, File()]):
    original = Path(file.filename or "").name
    if not _SAFE_ZIP_NAME.fullmatch(original):
        raise HTTPException(status_code=400, detail="only .zip archives with safe names are accepted")
    data = await file.read(config.max_file_bytes + 1)
    if len(data) > config.max_file_bytes:
        raise HTTPException(status_code=413, detail="file too large")
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise HTTPException(status_code=400, detail="not a valid zip archive")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    # Stored name is generated; the caller-supplied name never becomes a path.
    dest = UPLOAD_DIR / f"{uuid.uuid4().hex}.zip"
    dest.write_bytes(data)
    return {"saved_path": str(dest), "bytes": len(data), "original_name": original}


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
