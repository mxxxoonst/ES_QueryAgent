"""Intent models produced by natural language parsing."""
## 内部意图模型，ParsedIntent 整个系统内部的中间表示，自然语言-->ParsedIntent-->
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class FilterClause(BaseModel):
    """A normalized filter clause extracted from natural language."""

    field: str
    operator: Literal["eq", "gt", "gte", "lt", "lte", "match"]
    value: str


class SortClause(BaseModel):
    """A normalized sort clause extracted from natural language."""

    field: str
    order: Literal["asc", "desc"] = "desc"


class ParsedIntent(BaseModel):
    """Structured intent result used by downstream modules."""

    index: str
    original_text: str
    language: Literal["zh", "en", "mixed", "unknown"] = "unknown"
    filters: list[FilterClause] = Field(default_factory=list)
    must: list[FilterClause] = Field(default_factory=list)
    should: list[FilterClause] = Field(default_factory=list)
    sorts: list[SortClause] = Field(default_factory=list)
    source_fields: list[str] | None = None
    size: int | None = None
    from_: int | None = Field(default=None, alias="from")
    query_types: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    model_config = {
        "populate_by_name": True,
    }

    @model_validator(mode="before")
    @classmethod
    def _normalize_legacy_keys(cls, value):
        """Accept legacy parser keys while converging on unified field names."""
        if not isinstance(value, dict):
            return value

        normalized = dict(value)
        if "query_types" not in normalized and "query_type" in normalized:
            normalized["query_types"] = normalized.pop("query_type")
        if "sorts" not in normalized and "sort" in normalized:
            normalized["sorts"] = normalized.pop("sort")
        if "from_" not in normalized and "from" in normalized:
            normalized["from_"] = normalized.get("from")
        return normalized
