"""API request/response schemas (Pydantic v2)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    user_email: str = Field(default="demo@proofgrid.local")


class WorkspaceOut(BaseModel):
    id: str
    user_email: str
    name: str

    class Config:
        from_attributes = True


class ProjectCreate(BaseModel):
    workspace_id: str
    name: str = Field(min_length=1, max_length=100)
    source_path: str | None = None  # local path to copy
    kind: str = "path"  # "path" | "archive"


class ProjectOut(BaseModel):
    id: str
    workspace_id: str
    name: str
    kind: str
    source_path: str

    class Config:
        from_attributes = True


class WorkflowCreate(BaseModel):
    project_id: str


class TaskOut(BaseModel):
    id: str
    agent_name: str
    status: str
    output: dict | None = None
    error: str | None = None
    retry_count: int

    class Config:
        from_attributes = True


class WorkflowOut(BaseModel):
    id: str
    project_id: str
    status: str
    result: dict | None = None

    class Config:
        from_attributes = True


class WorkflowSummaryOut(BaseModel):
    id: str
    project_id: str
    project_name: str
    status: str
    decision: str | None = None
    created_at: str | None = None


class EvidenceOut(BaseModel):
    id: str
    task_id: str | None
    kind: str
    ref_path: str
    content_hash: str | None

    class Config:
        from_attributes = True


class ApprovalRequest(BaseModel):
    action: str = "release_publish"
    decision: bool
    decided_by: str = "human"


class HealthOut(BaseModel):
    status: str
    version: str = "0.1.0"
    database: str
    model_provider: str
