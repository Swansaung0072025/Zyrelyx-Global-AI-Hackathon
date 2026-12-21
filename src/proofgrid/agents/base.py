"""Agent base class and completion contract.

Every specialist agent:
- declares its identity, purpose, input/output schemas, permitted tools,
  permissions, timeout, and budget;
- validates its handoff input before executing;
- reports a completion contract: status, work done, tools used, evidence,
  validation performed, limitations, failure details, next action.

A model response is never automatically a successful task. A task is complete
only when its defined completion checks pass.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AgentHandoff:
    task_id: str
    originating_agent: str
    receiving_agent: str
    objective: str
    input_data: dict[str, Any]
    constraints: dict[str, Any]
    available_tools: list[str]
    expected_output_schema: dict[str, Any]
    dependencies: list[str]
    success_conditions: list[str]
    deadline_or_timeout: int  # seconds
    execution_budget: dict[str, Any]  # max_tool_calls, max_tokens, etc.

    def validate(self) -> tuple[bool, str | None]:
        if not self.task_id:
            return False, "missing task_id"
        if not self.objective:
            return False, "missing objective"
        if not isinstance(self.available_tools, list):
            return False, "available_tools must be a list"
        return True, None


@dataclass(frozen=True)
class AgentCompletion:
    status: str  # executed | verified | rejected | failed | awaiting_approval
    work_completed: str
    tools_used: list[str] = field(default_factory=list)
    evidence: dict[str, Any] = field(default_factory=dict)
    validation: dict[str, Any] = field(default_factory=dict)
    limitations: list[str] = field(default_factory=list)
    failure: str | None = None
    next_action: str | None = None
    output: dict[str, Any] = field(default_factory=dict)

    def ok(self) -> bool:
        return self.status in {"executed", "verified"} and self.failure is None


class Agent(ABC):
    name: str = "agent"
    purpose: str = ""
    system_instructions: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)
    tools: list[str] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)
    timeout_seconds: int = 300
    max_tool_calls: int = 20
    success_conditions: list[str] = field(default_factory=list)

    @abstractmethod
    def run(self, handoff: AgentHandoff, call_tool) -> AgentCompletion:
        """Execute the agent's task. `call_tool(name, **kwargs)` invokes the registry."""
        raise NotImplementedError

    def execute(self, handoff: AgentHandoff, call_tool) -> AgentCompletion:
        ok, err = handoff.validate()
        if not ok:
            return AgentCompletion(
                status="failed",
                work_completed="",
                failure=err or "invalid handoff",
                next_action="correct handoff and resubmit",
            )
        start = time.monotonic()
        try:
            result = self.run(handoff, call_tool)
        except Exception as exc:  # noqa: BLE001
            return AgentCompletion(
                status="failed",
                work_completed="agent raised unhandled exception",
                failure=f"{type(exc).__name__}: {exc}",
                next_action="inspect agent implementation and input",
            )
        elapsed = time.monotonic() - start
        if elapsed > handoff.deadline_or_timeout:
            result = AgentCompletion(
                status="failed",
                work_completed=result.work_completed,
                tools_used=result.tools_used,
                evidence=result.evidence,
                validation=result.validation,
                limitations=result.limitations,
                failure="execution exceeded deadline",
                next_action="retry with smaller scope or raise timeout",
                output=result.output,
            )
        return result

    def describe(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "purpose": self.purpose,
            "tools": list(self.__dict__.get("tools") or self.tools or []),
            "permissions": list(self.__dict__.get("permissions") or []),
            "timeout_seconds": self.timeout_seconds,
            "max_tool_calls": self.max_tool_calls,
            "success_conditions": list(self.success_conditions),
        }
