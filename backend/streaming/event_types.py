"""
streaming/event_types.py

Canonical Pydantic models for all streaming events.
Every event emitted over WebSocket must be an instance of StreamEvent.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional
import time

from pydantic import BaseModel, Field


class EventType(str, Enum):
    ACTION = "action"
    THINKING = "thinking"
    RESULT = "result"
    ERROR = "error"
    COMPLETE = "complete"
    PING = "ping"


class StreamEvent(BaseModel):
    """Wire format for all WebSocket messages."""

    event: EventType
    message: str
    data: Optional[Any] = None
    timestamp: float = Field(default_factory=time.time)
    step: Optional[str] = None       # which agent step produced this event
    session_id: Optional[str] = None

    def to_json(self) -> str:
        return self.model_dump_json()


# ── Factory helpers ────────────────────────────────────────────────────────

def make_action(message: str, step: str | None = None, data: Any = None, session_id: str | None = None) -> StreamEvent:
    return StreamEvent(event=EventType.ACTION, message=message, step=step, data=data, session_id=session_id)


def make_thinking(message: str, step: str | None = None, data: Any = None, session_id: str | None = None) -> StreamEvent:
    return StreamEvent(event=EventType.THINKING, message=message, step=step, data=data, session_id=session_id)


def make_result(message: str, step: str | None = None, data: Any = None, session_id: str | None = None) -> StreamEvent:
    return StreamEvent(event=EventType.RESULT, message=message, step=step, data=data, session_id=session_id)


def make_error(message: str, step: str | None = None, data: Any = None, session_id: str | None = None) -> StreamEvent:
    return StreamEvent(event=EventType.ERROR, message=message, step=step, data=data, session_id=session_id)


def make_complete(message: str = "Agent run complete.", data: Any = None, session_id: str | None = None) -> StreamEvent:
    return StreamEvent(event=EventType.COMPLETE, message=message, data=data, session_id=session_id)


def make_ping(session_id: str | None = None) -> StreamEvent:
    return StreamEvent(event=EventType.PING, message="ping", session_id=session_id)
