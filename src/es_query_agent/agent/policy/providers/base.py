"""Provider-level contracts for policy model calls."""

from __future__ import annotations

from typing import Protocol

from pydantic import BaseModel, Field

from es_query_agent.agent.policy.prompt_contract import PolicyInput


class PolicyRawResponse(BaseModel):
    """Raw model output envelope before strict parsing."""

    text: str
    token_usage: int | None = Field(default=None, ge=0)
    provider: str


class PolicyProvider(Protocol):
    """Abstract model provider interface."""

    def generate(self, payload: PolicyInput) -> PolicyRawResponse:
        """Generate raw structured-action text for policy parser."""
