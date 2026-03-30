"""Retry strategy for policy provider parse failures."""

from __future__ import annotations

from pydantic import BaseModel


class RetryDecision(BaseModel):
    """Decision for whether to retry and how to patch next prompt."""

    should_retry: bool
    reason: str
    next_prompt_patch: str | None = None


class PolicyRetryStrategy:
    """Simple bounded retry policy for parse/format failures."""

    def __init__(self, max_retries: int = 2) -> None:
        self._max_retries = max_retries

    def decide(self, attempt: int, error: Exception) -> RetryDecision:
        if attempt >= self._max_retries:
            return RetryDecision(should_retry=False, reason=str(error), next_prompt_patch=None)

        return RetryDecision(
            should_retry=True,
            reason=str(error),
            next_prompt_patch=(
                "Return strict JSON only. Do not include markdown, prose, or code fences. "
                "Required keys: action_type, tool_name(optional), tool_input, message(optional), reason(optional), confidence."
            ),
        )
