"""最小可行版本规则优先解析器单元测试。"""

from es_query_agent.models.contract import SearchRequest
from es_query_agent.services.parser import QueryParser


def test_parser_zh_exact_term_query() -> None:
    """中文精确查询应提取 term 条件。"""
    parser = QueryParser()
    intent = parser.parse(SearchRequest(index="user", query_text="查询 status=active"))

    assert intent.index == "user"
    assert intent.filters[0].field == "status"
    assert intent.filters[0].operator == "eq"
    assert "term" in intent.query_types


def test_parser_en_match_query() -> None:
    """英文 contains 查询应提取 match 条件。"""
    parser = QueryParser()
    intent = parser.parse(SearchRequest(index="user", query_text="name contains tom"))

    assert intent.filters[0].operator == "match"
    assert intent.filters[0].field == "name"
    assert "match" in intent.query_types


def test_parser_range_query_with_time_expression() -> None:
    """范围查询应支持比较操作符与基础时间表达。"""
    parser = QueryParser()
    intent = parser.parse(
        SearchRequest(index="user", query_text="age>=18 and last 7 days")
    )

    assert any(clause.field == "age" and clause.operator == "gte" for clause in intent.filters)
    assert any(clause.field == "created_at" and clause.value == "now-7d/d" for clause in intent.filters)
    assert "range" in intent.query_types


def test_parser_combined_conditions_and_sort() -> None:
    """组合条件 + 排序应提取 bool/filter 与 sort。"""
    parser = QueryParser()
    intent = parser.parse(
        SearchRequest(
            index="user",
            query_text="status=active and age>=18 sort by created_at desc",
        )
    )

    assert len(intent.must) >= 2
    assert intent.sorts[0].field == "created_at"
    assert intent.sorts[0].order == "desc"
    assert "bool" in intent.query_types
    assert "sort" in intent.query_types


def test_parser_pagination_and_source_fields() -> None:
    """分页 + 返回字段应提取 size/from/_source。"""
    parser = QueryParser()
    intent = parser.parse(
        SearchRequest(
            index="user",
            query_text="第2页每页20条，只要 id,name",
        )
    )

    assert intent.size == 20
    assert intent.from_ == 20
    assert intent.source_fields == ["id", "name"]


def test_parser_ambiguous_input_warning() -> None:
    """歧义输入应返回 AMBIGUOUS_QUERY warning。"""
    parser = QueryParser()
    intent = parser.parse(SearchRequest(index="user", query_text="帮我查一下"))

    assert any("AMBIGUOUS_QUERY" in warning for warning in intent.warnings)
