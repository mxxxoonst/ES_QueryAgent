"""Cost guardrails for policy model usage."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CostBudget(BaseModel):
    """Token/call budgets for model-driven policy decisions."""

    max_llm_calls: int = Field(default=10, ge=1, le=500)
    max_total_tokens: int = Field(default=50000, ge=1, le=5_000_000)


class CostLimitError(RuntimeError):
    """Raised when policy model usage exceeds configured budget."""


class CostTracker:
    """Track and enforce policy model call/token budgets."""

    def __init__(self, budget: CostBudget) -> None:
        self._budget = budget
        self._llm_calls = 0
        self._total_tokens = 0

    @property
    def llm_calls(self) -> int:
        return self._llm_calls

    @property
    def total_tokens(self) -> int:
        return self._total_tokens

    def record_model_call(self, token_usage: int | None = None) -> None:
        self._llm_calls += 1
        if self._llm_calls > self._budget.max_llm_calls:
            raise CostLimitError(f"llm calls exceeded max_llm_calls={self._budget.max_llm_calls}")

        if token_usage is not None:
            self._total_tokens += token_usage
            if self._total_tokens > self._budget.max_total_tokens:
                raise CostLimitError(f"token usage exceeded max_total_tokens={self._budget.max_total_tokens}")
