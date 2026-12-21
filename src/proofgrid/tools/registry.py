"""Tool registry: controlled, auditable tool execution for agents.

Design rules:
- Every tool declares its purpose, input schema, and permissions.
- Read-only tools are the default; write/destructive tools require explicit authorization.
- Every call returns a structured ToolResult and is logged (by the orchestrator).
- Tools never call models; they execute deterministic code only.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    data: dict[str, Any] | None = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class Tool(ABC):
    """Base class for all tools.

    Subclasses set class attributes and implement execute().
    """

    name: str = ""
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    read_only: bool = True
    requires_approval: bool = False

    @abstractmethod
    def execute(self, **kwargs: Any) -> ToolResult:
        raise NotImplementedError

    def validate_input(self, kwargs: dict[str, Any]) -> tuple[bool, str | None]:
        required = self.input_schema.get("required", [])
        for key in required:
            if key not in kwargs:
                return False, f"missing required field: {key}"
        return True, None


class Registry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if not tool.name:
            raise ValueError("tool must have a name")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return sorted(self._tools)

    def describe(self) -> list[dict[str, Any]]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "input_schema": t.input_schema,
                "read_only": t.read_only,
                "requires_approval": t.requires_approval,
            }
            for t in self._tools.values()
        ]

    def call(self, name: str, authorization: bool = False, **kwargs: Any) -> ToolResult:
        tool = self.get(name)
        if tool is None:
            return ToolResult(ok=False, error=f"unknown tool: {name}")
        ok, err = tool.validate_input(kwargs)
        if not ok:
            return ToolResult(ok=False, error=err or "invalid input")
        if (not tool.read_only) or tool.requires_approval:
            if not authorization:
                return ToolResult(
                    ok=False,
                    error=f"tool {name} requires explicit authorization",
                    metadata={"authorization_required": True},
                )
        return tool.execute(**kwargs)
