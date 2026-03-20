"""查询语句生成器测试：覆盖最小可行版本核心语法边界。"""

from es_query_agent.models.intent import FilterClause, ParsedIntent, SortClause
from es_query_agent.models.schema import IndexSchema
from es_query_agent.services.dsl_generator import DSLGenerator


SCHEMA = IndexSchema(
    index="user",
    field_types={
        "status": "keyword",
        "name": "text",
        "age": "integer",
        "created_at": "date",
        "id": "keyword",
    },
)


def test_dsl_single_term() -> None:
    """单 term 条件应生成 term 子句。"""
    generator = DSLGenerator()
    intent = ParsedIntent(
        index="user",
        original_text="status=active",
        filters=[FilterClause(field="status", operator="eq", value="active")],
        must=[FilterClause(field="status", operator="eq", value="active")],
    )

    dsl = generator.build(intent, SCHEMA, timeout_ms=5000)

    assert dsl["query"]["bool"]["filter"] == [{"term": {"status": "active"}}]


def test_dsl_single_match() -> None:
    """单 match 条件应生成 match 子句。"""
    generator = DSLGenerator()
    intent = ParsedIntent(
        index="user",
        original_text="name contains tom",
        filters=[FilterClause(field="name", operator="match", value="tom")],
        must=[FilterClause(field="name", operator="match", value="tom")],
    )

    dsl = generator.build(intent, SCHEMA, timeout_ms=5000)

    assert dsl["query"]["bool"]["filter"] == [{"match": {"name": "tom"}}]


def test_dsl_single_range() -> None:
    """单 range 条件应生成 range 子句。"""
    generator = DSLGenerator()
    intent = ParsedIntent(
        index="user",
        original_text="age>=18",
        filters=[FilterClause(field="age", operator="gte", value="18")],
        must=[FilterClause(field="age", operator="gte", value="18")],
    )

    dsl = generator.build(intent, SCHEMA, timeout_ms=5000)

    assert dsl["query"]["bool"]["filter"] == [{"range": {"age": {"gte": 18}}}]


def test_dsl_bool_filter_combination() -> None:
    """布尔过滤组合应稳定输出到过滤上下文中。"""
    generator = DSLGenerator()
    intent = ParsedIntent(
        index="user",
        original_text="status=active and age>=18",
        filters=[
            FilterClause(field="status", operator="eq", value="active"),
            FilterClause(field="age", operator="gte", value="18"),
        ],
        must=[
            FilterClause(field="status", operator="eq", value="active"),
            FilterClause(field="age", operator="gte", value="18"),
        ],
    )

    dsl = generator.build(intent, SCHEMA, timeout_ms=5000)

    assert dsl["query"]["bool"]["filter"] == [
        {"term": {"status": "active"}},
        {"range": {"age": {"gte": 18}}},
    ]


def test_dsl_sort_and_pagination() -> None:
    """排序与分页参数应正确生成。"""
    generator = DSLGenerator()
    intent = ParsedIntent(
        index="user",
        original_text="sort by created_at desc",
        sorts=[SortClause(field="created_at", order="desc")],
        size=10,
        from_=20,
    )

    dsl = generator.build(intent, SCHEMA, timeout_ms=5000)

    assert dsl["sort"] == [{"created_at": {"order": "desc"}}]
    assert dsl["size"] == 10
    assert dsl["from"] == 20


def test_dsl_source_fields() -> None:
    """字段选择应映射到 _source。"""
    generator = DSLGenerator()
    intent = ParsedIntent(index="user", original_text="fields id,name", source_fields=["id", "name"])

    dsl = generator.build(intent, SCHEMA, timeout_ms=5000)

    assert dsl["_source"] == ["id", "name"]


def test_dsl_timeout_default() -> None:
    """当 timeout 缺省时应回落到 5s。"""
    generator = DSLGenerator()
    intent = ParsedIntent(index="user", original_text="status=active")

    dsl = generator.build(intent, SCHEMA, timeout_ms=None)

    assert dsl["timeout"] == "5s"
