"""Prompt-level policy IO contracts for pluggable LLM policy."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class PolicyInput(BaseModel):
    """Structured policy input independent from transport/model provider."""

    session_id: str
    step_no: int
    user_goal: str
    allowed_tools: list[str] = Field(default_factory=list)
    artifacts: dict[str, Any] = Field(default_factory=dict)


class PolicyOutput(BaseModel):
    """Structured policy output before runtime action validation."""

    action_type: str
    tool_name: str | None = None
    tool_input: dict[str, Any] = Field(default_factory=dict)
    message: str | None = None
    reason: str | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
