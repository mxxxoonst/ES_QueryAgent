"""可组合护栏引擎行为单元测试。"""

import pytest

from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode
from es_query_agent.models.intent import ParsedIntent
from es_query_agent.services.guardrails import GuardrailEngine


def test_guardrail_rejects_write_operation_keyword() -> None:
    """护栏规则应拒绝显式写操作关键词。"""
    engine = GuardrailEngine()
    intent = ParsedIntent(index="user", original_text="delete by query")

    with pytest.raises(QueryAgentError) as exc:
        engine.apply(raw_query_text="delete documents", dsl={"query": {"match_all": {}}}, intent=intent)

    assert exc.value.code == ErrorCode.UNSUPPORTED_OPERATION
    assert "delete" in exc.value.message


def test_guardrail_applies_default_size_and_timeout() -> None:
    """缺少 size/timeout 时应由 Guardrails 自动补全。"""
    engine = GuardrailEngine()
    intent = ParsedIntent(index="user", original_text="status=active")

    context = engine.apply(raw_query_text="status=active", dsl={"query": {"bool": {"filter": []}}}, intent=intent)

    assert context.dsl["size"] == 20
    assert context.dsl["timeout"] == "5s"


def test_guardrail_marks_wildcard_heavy_query() -> None:
    """包含大量通配符的文本应被标记为高风险。"""
    engine = GuardrailEngine()
    intent = ParsedIntent(index="user", original_text="name=*a*b*")

    context = engine.apply(raw_query_text="name=*a*b*", dsl={"query": {"match_all": {}}}, intent=intent)

    assert any("wildcard-heavy" in warning for warning in context.warnings)
