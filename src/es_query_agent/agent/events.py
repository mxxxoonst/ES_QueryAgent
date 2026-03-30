"""Event models for agent runtime observability."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class EventType(StrEnum):
    """Runtime event type."""

    RUN_STARTED = "run_started"
    ACTION_DECIDED = "action_decided"
    TOOL_EXECUTED = "tool_executed"
    RUN_FINISHED = "run_finished"


class TraceEvent(BaseModel):
    """One structured runtime trace event."""

    run_id: str
    session_id: str
    step_no: int = Field(default=0, ge=0)
    event_type: EventType

    action_type: str | None = None
    tool_name: str | None = None

    ok: bool = True
    latency_ms: int | None = Field(default=None, ge=0)
    token_usage: int | None = Field(default=None, ge=0)
    error_code: str | None = None
    message: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
