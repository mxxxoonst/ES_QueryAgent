"""Guardrail validation for parsed query intent and schema constraints."""

from __future__ import annotations

from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode
from es_query_agent.models.intent import ParsedIntent
from es_query_agent.models.schema import IndexSchema


class QueryValidator:
    """Validate read-only constraints, field existence, and basic type compatibility."""

    _BLOCKED_KEYWORDS = ("delete", "update", "bulk", "_delete_by_query")

    def validate(self, intent: ParsedIntent, schema: IndexSchema) -> list[str]:
        """Validate parsed intent and return non-blocking warnings."""
        lowered_text = intent.original_text.lower()
        for keyword in self._BLOCKED_KEYWORDS:
            if keyword in lowered_text:
                raise QueryAgentError(
                    code=ErrorCode.UNSUPPORTED_OPERATION,
                    message=f"Detected unsupported write-related keyword: {keyword}",
                    suggestion="Use read-only search expressions only.",
                    status_code=400,
                )

        self._validate_fields(intent, schema)

        warnings = list(intent.warnings)
        if not intent.filters:
            warnings.append("No filter detected; query may scan broad data.")

        return warnings

    def _validate_fields(self, intent: ParsedIntent, schema: IndexSchema) -> None:
        for clause in intent.filters:
            if not schema.has_field(clause.field):
                suggestion = schema.suggest_field(clause.field)
                raise QueryAgentError(
                    code=ErrorCode.UNKNOWN_FIELD,
                    message=f"Field '{clause.field}' does not exist in index '{schema.index}'.",
                    suggestion=(
                        f"Did you mean '{suggestion}'?"
                        if suggestion
                        else "Check field naming against index mapping."
                    ),
                    status_code=400,
                )

            if clause.operator == "eq" and not schema.can_term(clause.field):
                raise QueryAgentError(
                    code=ErrorCode.INVALID_FIELD_TYPE,
                    message=f"Term operator is not supported for field '{clause.field}' of type '{schema.field_type(clause.field)}'.",
                    suggestion="Use keyword/numeric/date/boolean-like fields for term conditions.",
                    status_code=400,
                )

            if clause.operator in {"gt", "gte", "lt", "lte"} and not schema.can_range(clause.field):
                raise QueryAgentError(
                    code=ErrorCode.INVALID_FIELD_TYPE,
                    message=f"Range operator is not supported for field '{clause.field}' of type '{schema.field_type(clause.field)}'.",
                    suggestion="Use numeric/date fields for range conditions.",
                    status_code=400,
                )

            if clause.operator == "match" and not schema.can_match(clause.field):
                raise QueryAgentError(
                    code=ErrorCode.INVALID_FIELD_TYPE,
                    message=f"Match query is not supported for field '{clause.field}' of type '{schema.field_type(clause.field)}'.",
                    suggestion="Use text/keyword-like fields for match conditions.",
                    status_code=400,
                )

        for sort in intent.sorts:
            if not schema.has_field(sort.field):
                suggestion = schema.suggest_field(sort.field)
                raise QueryAgentError(
                    code=ErrorCode.UNKNOWN_FIELD,
                    message=f"Sort field '{sort.field}' does not exist in index '{schema.index}'.",
                    suggestion=(
                        f"Did you mean '{suggestion}'?"
                        if suggestion
                        else "Check sort field against index mapping."
                    ),
                    status_code=400,
                )

            if schema.field_type(sort.field) == "text" and schema.has_field(f"{sort.field}.keyword"):
                raise QueryAgentError(
                    code=ErrorCode.INVALID_FIELD_TYPE,
                    message=f"Sorting by text field '{sort.field}' is not supported.",
                    suggestion=f"Use '{sort.field}.keyword' for sorting.",
                    status_code=400,
                )

            if not schema.can_sort(sort.field):
                raise QueryAgentError(
                    code=ErrorCode.INVALID_FIELD_TYPE,
                    message=f"Sort is not supported for field '{sort.field}' of type '{schema.field_type(sort.field)}'.",
                    suggestion="Use keyword/date/numeric/boolean fields for sorting.",
                    status_code=400,
                )

        if intent.source_fields:
            for source_field in intent.source_fields:
                if not schema.has_field(source_field):
                    suggestion = schema.suggest_field(source_field)
                    raise QueryAgentError(
                        code=ErrorCode.UNKNOWN_FIELD,
                        message=f"_source field '{source_field}' does not exist in index '{schema.index}'.",
                        suggestion=(
                            f"Did you mean '{suggestion}'?"
                            if suggestion
                            else "Check _source fields against index mapping."
                        ),
                        status_code=400,
                    )
