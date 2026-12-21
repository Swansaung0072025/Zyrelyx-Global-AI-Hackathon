"""SQLAlchemy ORM models.

All ownership is enforced through foreign keys (user -> workspace -> project ->
workflow -> task/evidence/approval/event). The API layer re-checks ownership on
every request; the database never relies on frontend filtering.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

from proofgrid.db.session import Base


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def uid() -> str:
    return uuid4().hex


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=uid)
    email = Column(String, unique=True, nullable=False, index=True)
    created_at = Column(String, default=now)

    workspaces = relationship("Workspace", back_populates="user", cascade="all, delete-orphan")


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(String, primary_key=True, default=uid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    created_at = Column(String, default=now)

    user = relationship("User", back_populates="workspaces")
    projects = relationship("Project", back_populates="workspace", cascade="all, delete-orphan")
    workflows = relationship("Workflow", back_populates="workspace", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True, default=uid)
    workspace_id = Column(
        String, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False)  # "path" | "archive"
    source_path = Column(String, nullable=False)  # isolated copy on disk
    created_at = Column(String, default=now)

    workspace = relationship("Workspace", back_populates="projects")
    workflows = relationship("Workflow", back_populates="project", cascade="all, delete-orphan")


class Workflow(Base):
    __tablename__ = "workflows"

    id = Column(String, primary_key=True, default=uid)
    workspace_id = Column(
        String, ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id = Column(String, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    definition = Column(JSON, nullable=False)  # typed DAG: tasks + dependencies
    status = Column(String, nullable=False, index=True)  # pending|running|completed|blocked|failed|cancelled
    result = Column(JSON, nullable=True)  # final release decision payload
    created_at = Column(String, default=now)
    updated_at = Column(String, default=now, onupdate=now)
    completed_at = Column(String, nullable=True)

    workspace = relationship("Workspace", back_populates="workflows")
    project = relationship("Project", back_populates="workflows")
    tasks = relationship("Task", back_populates="workflow", cascade="all, delete-orphan")
    evidence = relationship("Evidence", back_populates="workflow", cascade="all, delete-orphan")
    approvals = relationship("Approval", back_populates="workflow", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="workflow", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True, default=uid)
    workflow_id = Column(String, ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    agent_name = Column(String, nullable=False)
    status = Column(String, nullable=False, index=True)  # pending|proposed|executed|verified|rejected|awaiting_approval|failed|cancelled
    input = Column(JSON, nullable=False)
    output = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    started_at = Column(String, nullable=True)
    finished_at = Column(String, nullable=True)

    workflow = relationship("Workflow", back_populates="tasks")
    tool_calls = relationship("ToolCall", back_populates="task", cascade="all, delete-orphan")


class ToolCall(Base):
    __tablename__ = "tool_calls"

    id = Column(String, primary_key=True, default=uid)
    task_id = Column(String, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    tool_name = Column(String, nullable=False)
    input = Column(JSON, nullable=False)
    output = Column(JSON, nullable=True)
    ok = Column(Boolean, nullable=False)
    error = Column(Text, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    timestamp = Column(String, default=now)

    task = relationship("Task", back_populates="tool_calls")


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(String, primary_key=True, default=uid)
    workflow_id = Column(String, ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(String, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=True, index=True)
    kind = Column(String, nullable=False)  # test_output|static_report|dependency_report|diff|verification|decision
    ref_path = Column(String, nullable=False)  # path under data/evidence/<workflow_id>/
    content_hash = Column(String, nullable=True)
    created_at = Column(String, default=now)

    workflow = relationship("Workflow", back_populates="evidence")


class Approval(Base):
    __tablename__ = "approvals"

    id = Column(String, primary_key=True, default=uid)
    workflow_id = Column(String, ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    action = Column(String, nullable=False)  # publish|merge|deploy|destructive
    status = Column(String, nullable=False, index=True)  # pending|approved|rejected
    requested_by = Column(String, nullable=True)
    decided_by = Column(String, nullable=True)
    decided_at = Column(String, nullable=True)

    workflow = relationship("Workflow", back_populates="approvals")


class Event(Base):
    __tablename__ = "events"

    id = Column(String, primary_key=True, default=uid)
    workflow_id = Column(String, ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String, nullable=False, index=True)
    payload = Column(JSON, nullable=False)
    timestamp = Column(String, default=now)

    workflow = relationship("Workflow", back_populates="events")


# Re-exported Base for Alembic env.py
__all__ = [
    "User",
    "Workspace",
    "Project",
    "Workflow",
    "Task",
    "ToolCall",
    "Evidence",
    "Approval",
    "Event",
    "Base",
]
