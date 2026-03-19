"""Unit tests for composable guardrail engine behavior."""

import pytest

from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode
from es_query_agent.models.intent import ParsedIntent
from es_query_agent.services.guardrails import GuardrailEngine


def test_guardrail_rejects_write_operation_keyword() -> None:
    """Guardrails should reject explicit write-operation keywords."""
    engine = GuardrailEngine()
    intent = ParsedIntent(index="user", original_text="delete by query")

    with pytest.raises(QueryAgentError) as exc:
        engine.apply(raw_query_text="delete documents", dsl={"query": {"match_all": {}}}, intent=intent)

    assert exc.value.code == ErrorCode.UNSUPPORTED_OPERATION
    assert "delete" in exc.value.message


def test_guardrail_applies_default_size_and_timeout() -> None:
    """Guardrails should backfill default size/timeout when missing."""
    engine = GuardrailEngine()
    intent = ParsedIntent(index="user", original_text="status=active")

    context = engine.apply(raw_query_text="status=active", dsl={"query": {"bool": {"filter": []}}}, intent=intent)

    assert context.dsl["size"] == 20
    assert context.dsl["timeout"] == "5s"


def test_guardrail_marks_wildcard_heavy_query() -> None:
    """Guardrails should mark wildcard-heavy text as high-risk."""
    engine = GuardrailEngine()
    intent = ParsedIntent(index="user", original_text="name=*a*b*")

    context = engine.apply(raw_query_text="name=*a*b*", dsl={"query": {"match_all": {}}}, intent=intent)

    assert any("wildcard-heavy" in warning for warning in context.warnings)
