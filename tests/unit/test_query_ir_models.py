"""Phase-1 QueryIR draft model tests."""

import pytest
from pydantic import ValidationError

from es_query_agent.query_ir.models import QueryIR, QueryIRFilter, QueryIRSort


def test_query_ir_supports_alias_and_core_fields() -> None:
    """QueryIR should support alias 'from' and preserve core semantics."""
    ir = QueryIR(
        index="user",
        query_text="status=active",
        must=[QueryIRFilter(field="status", operator="eq", value="active")],
        sorts=[QueryIRSort(field="created_at", order="desc")],
        **{"from": 10},
    )

    assert ir.from_ == 10
    assert ir.must[0].field == "status"
    assert ir.sorts[0].field == "created_at"


def test_query_ir_clarification_requires_question() -> None:
    """needs_clarification should require clarification_question."""
    with pytest.raises(ValidationError):
        QueryIR(index="user", query_text="help", needs_clarification=True)

    ir = QueryIR(
        index="user",
        query_text="help",
        needs_clarification=True,
        clarification_question="请提供具体过滤条件字段，例如 status 或 created_at。",
    )
    assert ir.needs_clarification is True
