"""解释与告警生成模块测试。"""

from es_query_agent.models.contract import SearchRequest
from es_query_agent.models.intent import FilterClause, ParsedIntent, SortClause
from es_query_agent.services.explainer import QueryExplainer


def test_explanation_contains_index_filters_sort_size_fields() -> None:
    """解释文本应稳定包含索引、条件、排序、条数和字段。"""
    explainer = QueryExplainer()
    request = SearchRequest(index="user", query_text="status=active and age>=18 sort by created_at desc")
    intent = ParsedIntent(
        index="user",
        original_text=request.query_text,
        filters=[
            FilterClause(field="status", operator="eq", value="active"),
            FilterClause(field="age", operator="gte", value="18"),
        ],
        must=[
            FilterClause(field="status", operator="eq", value="active"),
            FilterClause(field="age", operator="gte", value="18"),
        ],
        sorts=[SortClause(field="created_at", order="desc")],
        source_fields=["id", "name"],
        size=20,
    )
    dsl = {
        "query": {"bool": {"filter": [{"term": {"status": "active"}}, {"range": {"age": {"gte": 18}}}]}},
        "size": 20,
        "from": 0,
        "_source": ["id", "name"],
    }

    explanation = explainer.build_explanation(request, intent, dsl)

    assert "索引 user" in explanation
    assert "status eq active" in explanation
    assert "排序：created_at desc" in explanation
    assert "返回 20 条" in explanation
    assert "id,name" in explanation


def test_warnings_categories_are_stable() -> None:
    """告警信息应覆盖歧义、默认值、高成本和字段语义不确定。"""
    explainer = QueryExplainer()
    request = SearchRequest(index="user", query_text="帮我查最近7天")
    intent = ParsedIntent(
        index="user",
        original_text=request.query_text,
        warnings=[
            "AMBIGUOUS_QUERY: no clear filter",
            "FIELD_SEMANTIC_UNCERTAIN: 最近N天默认映射到 created_at",
        ],
    )

    warnings = explainer.build_warnings(
        request,
        intent,
        validator_warnings=[],
        guardrail_warnings=[
            "High-risk query detected: wildcard-heavy pattern may impact performance.",
            "Unbounded query detected: match_all without explicit filter.",
        ],
    )

    assert any(item.startswith("AMBIGUOUS_QUERY") for item in warnings)
    assert any(item.startswith("DEFAULT_VALUE_APPLIED: size=20") for item in warnings)
    assert any(item.startswith("DEFAULT_VALUE_APPLIED: timeout=5s") for item in warnings)
    assert any(item.startswith("FIELD_SEMANTIC_UNCERTAIN") for item in warnings)
    assert any(item.startswith("HIGH_COST_QUERY") for item in warnings)
