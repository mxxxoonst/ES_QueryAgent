"""Runtime metrics helpers."""

from __future__ import annotations

from pydantic import BaseModel, Field

from es_query_agent.agent.contracts import AgentStepTrace


class RunMetrics(BaseModel):
    """Aggregated run metrics for observability and diagnostics."""

    total_steps: int = Field(default=0, ge=0)
    tool_calls: int = Field(default=0, ge=0)
    total_latency_ms: int = Field(default=0, ge=0)
    llm_calls: int = Field(default=0, ge=0)
    token_usage_total: int = Field(default=0, ge=0)
    status: str


def build_run_metrics(
    *,
    trace: list[AgentStepTrace],
    status: str,
    total_latency_ms: int,
    tool_calls: int,
    llm_calls: int,
    token_usage_total: int,
) -> RunMetrics:
    """Build consistent run metrics from runtime artifacts."""
    return RunMetrics(
        total_steps=len(trace),
        tool_calls=tool_calls,
        total_latency_ms=max(total_latency_ms, 0),
        llm_calls=llm_calls,
        token_usage_total=token_usage_total,
        status=status,
    )
