"""Unit tests for schema-aware validation guardrails."""

import pytest

from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode
from es_query_agent.models.intent import FilterClause, ParsedIntent, SortClause
from es_query_agent.models.schema import IndexSchema
from es_query_agent.services.validator import QueryValidator


def test_validator_known_fields_pass() -> None:
    """Validator should pass when fields and operators match schema capabilities."""
    validator = QueryValidator()
    schema = IndexSchema(
        index="user",
        field_types={
            "status": "keyword",
            "user_age": "integer",
            "created_at": "date",
            "name": "text",
            "name.keyword": "keyword",
        },
    )
    intent = ParsedIntent(
        index="user",
        original_text="status=active and user_age>=18 sort by created_at desc",
        filters=[
            FilterClause(field="status", operator="eq", value="active"),
            FilterClause(field="user_age", operator="gte", value="18"),
        ],
        sorts=[SortClause(field="created_at", order="desc")],
    )

    warnings = validator.validate(intent, schema)
    assert isinstance(warnings, list)


def test_validator_rejects_unknown_field_with_suggestion() -> None:
    """Validator should reject unknown fields and provide typo suggestions."""
    validator = QueryValidator()
    schema = IndexSchema(index="user", field_types={"user_age": "integer"})
    intent = ParsedIntent(index="user", original_text="user_agee=1", filters=[FilterClause(field="user_agee", operator="eq", value="1")])

    with pytest.raises(QueryAgentError) as exc:
        validator.validate(intent, schema)

    assert exc.value.code == ErrorCode.UNKNOWN_FIELD
    assert "user_age" in (exc.value.suggestion or "")


def test_validator_rejects_invalid_field_type() -> None:
    """Validator should reject type-incompatible operator usage."""
    validator = QueryValidator()
    schema = IndexSchema(index="user", field_types={"name": "text"})
    intent = ParsedIntent(index="user", original_text="name>=18", filters=[FilterClause(field="name", operator="gte", value="18")])

    with pytest.raises(QueryAgentError) as exc:
        validator.validate(intent, schema)

    assert exc.value.code == ErrorCode.INVALID_FIELD_TYPE


def test_validator_rejects_text_sort_with_keyword_suggestion() -> None:
    """Validator should suggest .keyword when sorting by text field."""
    validator = QueryValidator()
    schema = IndexSchema(index="user", field_types={"name": "text", "name.keyword": "keyword"})
    intent = ParsedIntent(index="user", original_text="sort by name desc", sorts=[SortClause(field="name", order="desc")])

    with pytest.raises(QueryAgentError) as exc:
        validator.validate(intent, schema)

    assert exc.value.code == ErrorCode.INVALID_FIELD_TYPE
    assert "name.keyword" in (exc.value.suggestion or "")
