"""ParsedIntent contract alignment regression tests."""

from es_query_agent.models.intent import ParsedIntent, SortClause
from es_query_agent.models.contract import SearchRequest
from es_query_agent.services.parser import QueryParser


def test_parsed_intent_accepts_legacy_keys() -> None:
    """Legacy keys should be normalized to unified ParsedIntent fields."""
    intent = ParsedIntent(
        index="user",
        original_text="status=active sort by created_at desc",
        query_type=["term", "sort"],
        sort=[SortClause(field="created_at", order="desc")],
        **{"from": 10},
    )

    assert intent.query_types == ["term", "sort"]
    assert intent.sorts[0].field == "created_at"
    assert intent.from_ == 10


def test_parser_populates_unified_fields() -> None:
    """Parser output should fill query_types/sorts/must under unified contract."""
    parser = QueryParser()
    intent = parser.parse(
        SearchRequest(index="user", query_text="status=active and age>=18 sort by created_at desc")
    )

    assert len(intent.must) >= 2
    assert intent.sorts[0].field == "created_at"
    assert "term" in intent.query_types
    assert "range" in intent.query_types
    assert "sort" in intent.query_types
