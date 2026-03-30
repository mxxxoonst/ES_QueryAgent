"""Runtime limiter and cost guardrail tests."""

import pytest

from es_query_agent.agent.cost_guardrails import CostBudget, CostLimitError, CostTracker
from es_query_agent.agent.runtime_limits import RuntimeLimitError, RuntimeLimiter, RuntimeLimits


def test_runtime_limiter_tool_call_budget() -> None:
    limiter = RuntimeLimiter(RuntimeLimits(max_steps=5, max_tool_calls=1, max_runtime_ms=1000))
    limiter.register_tool_call()
    with pytest.raises(RuntimeLimitError):
        limiter.register_tool_call()


def test_cost_tracker_budget() -> None:
    tracker = CostTracker(CostBudget(max_llm_calls=1, max_total_tokens=10))
    tracker.record_model_call(5)
    with pytest.raises(CostLimitError):
        tracker.record_model_call(6)
