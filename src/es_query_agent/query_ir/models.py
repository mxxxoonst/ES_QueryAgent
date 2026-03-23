"""Structured query semantics contract used between policy and deterministic compiler."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class QueryIRFilter(BaseModel):
    """One normalized filter expression before DSL generation."""

    field: str
    operator: Literal["eq", "gt", "gte", "lt", "lte", "match"]
    value: Any


class QueryIRSort(BaseModel):
    """One normalized sort expression before DSL generation."""

    field: str
    order: Literal["asc", "desc"] = "desc"


class QueryIR(BaseModel):
    """Policy-produced query semantics draft after program-side normalization."""

    index: str
    query_text: str
    language: Literal["zh", "en", "mixed", "unknown"] = "unknown"

    must: list[QueryIRFilter] = Field(default_factory=list)
    should: list[QueryIRFilter] = Field(default_factory=list)
    sorts: list[QueryIRSort] = Field(default_factory=list)

    source_fields: list[str] | None = None
    size: int = Field(default=20, ge=1, le=1000)
    from_: int = Field(default=0, alias="from", ge=0)
    timeout_ms: int = Field(default=5000, ge=100, le=60000)

    needs_clarification: bool = False
    clarification_question: str | None = None

    session_id: str | None = None
    step_id: str | None = None
    depends_on_step_ids: list[str] = Field(default_factory=list)

    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = {
        "populate_by_name": True,
    }

    @model_validator(mode="after")
    def _validate_clarification(self):
        if self.needs_clarification and not self.clarification_question:
            raise ValueError("clarification_question is required when needs_clarification=true")
        return self
