"""Unit tests for DSL generation edge coverage."""

from es_query_agent.models.intent import FilterClause, ParsedIntent, SortClause
from es_query_agent.models.schema import IndexSchema
from es_query_agent.services.dsl_generator import DSLGenerator


def test_dsl_generator_builds_bool_filter_sort_pagination_source() -> None:
    """DSL generator should compose M0 query pieces into one request."""
    generator = DSLGenerator()
    schema = IndexSchema(
        index="user",
        field_types={
            "status": "keyword",
            "age": "integer",
            "created_at": "date",
            "id": "keyword",
            "name": "text",
        },
    )
    intent = ParsedIntent(
        index="user",
        original_text="status=active and age>=18",
        filters=[
            FilterClause(field="status", operator="eq", value="active"),
            FilterClause(field="age", operator="gte", value="18"),
        ],
        sorts=[SortClause(field="created_at", order="desc")],
        source_fields=["id", "name"],
        size=10,
        from_=20,
    )

    dsl = generator.build(intent, schema, timeout_ms=5000)

    assert dsl["query"]["bool"]["filter"][0] == {"term": {"status": "active"}}
    assert dsl["query"]["bool"]["filter"][1] == {"range": {"age": {"gte": 18}}}
    assert dsl["sort"][0] == {"created_at": {"order": "desc"}}
    assert dsl["size"] == 10
    assert dsl["from"] == 20
    assert dsl["_source"] == ["id", "name"]
