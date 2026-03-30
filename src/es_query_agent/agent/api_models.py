"""Additional API models for phase-3 agent continuation workflow."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AgentContinueRequest(BaseModel):
    """Request contract for continuing a clarification-paused session."""

    session_id: str = Field(..., min_length=1)
    user_answer: str = Field(..., min_length=1)
