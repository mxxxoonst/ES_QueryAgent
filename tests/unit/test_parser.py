"""Unit tests for minimal natural language query parser."""

from es_query_agent.models.contract import SearchOptions, SearchRequest
from es_query_agent.services.parser import QueryParser


def test_parser_extracts_en_filters_sort_and_top_size() -> None:
    """Parser should extract basic English clauses."""
    parser = QueryParser()
    request = SearchRequest(
        index="user",
        query_text="status=active and age>=18 sort by created_at desc top 10",
        options=SearchOptions(size=20),
    )

    intent = parser.parse(request)

    assert intent.language in {"en", "mixed"}
    assert len(intent.filters) == 2
    assert intent.sorts[0].field == "created_at"
    assert intent.sorts[0].order == "desc"
    assert intent.size == 10
    assert "range" in intent.query_types
    assert "term" in intent.query_types


def test_parser_extracts_source_fields() -> None:
    """Parser should extract selected _source fields from Chinese expression."""
    parser = QueryParser()
    request = SearchRequest(index="user", query_text="查询 status=active，只要 id,name")

    intent = parser.parse(request)

    assert intent.source_fields == ["id", "name"]
    assert "_source" in intent.query_types
