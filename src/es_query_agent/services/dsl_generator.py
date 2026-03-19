"""Generate Elasticsearch DSL from parsed intent."""

from __future__ import annotations

from es_query_agent.models.intent import ParsedIntent
from es_query_agent.models.schema import IndexSchema


class DSLGenerator:
    """Generate a minimal read-only DSL query from parsed intent and schema."""

    _INTEGER_TYPES = {"integer", "long", "short", "byte", "unsigned_long"}
    _FLOAT_TYPES = {"float", "double", "half_float", "scaled_float"}

    def build(self, intent: ParsedIntent, schema: IndexSchema, *, timeout_ms: int) -> dict:
        """Build a DSL document aligned with M0 query types."""
        filter_clauses: list[dict] = []

        for clause in intent.filters:
            value = self._cast_value(schema.field_type(clause.field), clause.value)
            if clause.operator == "eq":
                filter_clauses.append({"term": {clause.field: value}})
            elif clause.operator == "match":
                filter_clauses.append({"match": {clause.field: str(value)}})
            else:
                range_operator = {
                    "gt": "gt",
                    "gte": "gte",
                    "lt": "lt",
                    "lte": "lte",
                }[clause.operator]
                filter_clauses.append({"range": {clause.field: {range_operator: value}}})

        query = {"match_all": {}}
        if filter_clauses:
            query = {"bool": {"filter": filter_clauses}}

        dsl: dict = {
            "query": query,
            "size": intent.size if intent.size is not None else 20,
            "from": intent.from_ if intent.from_ is not None else 0,
            "timeout": f"{max(int(timeout_ms / 1000), 1)}s",
        }

        if intent.sorts:
            dsl["sort"] = [{sort.field: {"order": sort.order}} for sort in intent.sorts]
        if intent.source_fields:
            dsl["_source"] = intent.source_fields

        return dsl

    def _cast_value(self, field_type: str | None, raw_value: str):
        if field_type in self._INTEGER_TYPES:
            return int(raw_value)
        if field_type in self._FLOAT_TYPES:
            return float(raw_value)
        if field_type == "boolean":
            return raw_value.strip().lower() in {"1", "true", "yes", "on"}
        return raw_value
