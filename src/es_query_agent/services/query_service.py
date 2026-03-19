"""Orchestration service for parser-first query workflow."""

from __future__ import annotations

from es_query_agent.core.config import AppSettings
from es_query_agent.models.contract import MemoryState, SearchData, SearchRequest, SearchResponse
from es_query_agent.services.dsl_generator import DSLGenerator
from es_query_agent.services.es_adapter import ElasticsearchAdapter
from es_query_agent.services.guardrails import GuardrailEngine
from es_query_agent.services.parser import QueryParser
from es_query_agent.services.schema_service import SchemaService
from es_query_agent.services.validator import QueryValidator


class QueryService:
    """Coordinate parser, schema, validator, DSL generator, guardrails, and execution adapter."""

    def __init__(self, settings: AppSettings) -> None:
        self._parser = QueryParser()
        self._schema_service = SchemaService(settings)
        self._validator = QueryValidator()
        self._generator = DSLGenerator()
        self._guardrails = GuardrailEngine()
        self._adapter = ElasticsearchAdapter(settings)

    def search(self, request: SearchRequest) -> SearchResponse:
        """Execute parser-first pipeline with schema-aware validation and guardrails."""
        intent = self._parser.parse(request)
        schema = self._schema_service.load_index_schema(request.index)
        validator_warnings = self._validator.validate(intent, schema)
        dsl = self._generator.build(intent, schema, timeout_ms=request.options.timeout_ms)

        guardrail_context = self._guardrails.apply(
            raw_query_text=request.query_text,
            dsl=dsl,
            intent=intent,
        )

        execution_result = self._adapter.execute(
            index=request.index,
            dsl=guardrail_context.dsl,
            allow_scroll=request.options.allow_scroll,
            scroll_ttl=request.options.scroll_ttl,
        )

        return SearchResponse(
            intent={"index": request.index, "language": intent.language, "query_types": intent.query_types},
            dsl=guardrail_context.dsl,
            explanation=self._build_explanation(intent),
            warnings=validator_warnings + guardrail_context.warnings,
            data=SearchData(
                hits=execution_result.get("hits", []),
                aggregations=execution_result.get("aggregations"),
                scroll_id=execution_result.get("scroll_id"),
            ),
            memory=MemoryState(
                session_id=request.session_id,
                step_id=request.context.step_id,
                stored=bool(request.session_id or request.context.step_id),
                store="memory" if (request.session_id or request.context.step_id) else "none",
            ),
        )

    def _build_explanation(self, intent) -> str:
        filter_count = len(intent.filters)
        sort_count = len(intent.sorts)
        source_note = "with selected fields" if intent.source_fields else "with full source"
        return (
            f"Parsed {filter_count} filter(s), {sort_count} sort rule(s), "
            f"size={intent.size}, {source_note}."
        )
