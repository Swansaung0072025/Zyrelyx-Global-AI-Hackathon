"""Append-only JSONL execution log — the source of truth for what ran and why.

Every agent action, tool call, state transition, and approval decision is
appended here as it happens. This file (plus the database) is what makes
ProofGrid's execution inspectable and replayable.
"""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Event:
    workflow_id: str
    type: str
    payload: dict[str, Any]
    timestamp: str

    def to_line(self) -> str:
        return json.dumps(
            {
                "workflow_id": self.workflow_id,
                "type": self.type,
                "payload": self.payload,
                "timestamp": self.timestamp,
            },
            ensure_ascii=False,
        )


class ExecutionLog:
    """Append-only JSONL log. One file per workflow; never overwritten."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def append(self, workflow_id: str, type: str, payload: dict[str, Any] | None = None) -> Event:
        event = Event(
            workflow_id=workflow_id,
            type=type,
            payload=payload or {},
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        with self._lock:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(event.to_line() + "\n")
        return event

    def read(self) -> list[Event]:
        if not self.path.exists():
            return []
        events: list[Event] = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                events.append(
                    Event(
                        workflow_id=data.get("workflow_id", ""),
                        type=data.get("type", ""),
                        payload=data.get("payload", {}),
                        timestamp=data.get("timestamp", ""),
                    )
                )
        return events
