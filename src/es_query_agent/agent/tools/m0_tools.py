"""M0 capability wrappers exposed as phase-2 runtime tools."""

from __future__ import annotations

from typing import Any

from es_query_agent.core.config import AppSettings
from es_query_agent.models.contract import SearchRequest
from es_query_agent.models.intent import ParsedIntent
from es_query_agent.models.schema import IndexSchema
from es_query_agent.query_ir.models import QueryIR, QueryIRFilter, QueryIRSort
from es_query_agent.services.dsl_generator import DSLGenerator
from es_query_agent.services.es_adapter import ElasticsearchAdapter
from es_query_agent.services.guardrails import GuardrailEngine
from es_query_agent.services.parser import QueryParser
from es_query_agent.services.schema_service import SchemaService
from es_query_agent.services.validator import QueryValidator


class M0Tools:
    """Expose existing M0 services behind runtime-friendly tool call signatures."""

    def __init__(self, settings: AppSettings) -> None:
        self._parser = QueryParser()
        self._schema_service = SchemaService(settings)
        self._validator = QueryValidator()
        self._dsl_generator = DSLGenerator()
        self._guardrails = GuardrailEngine()
        self._adapter = ElasticsearchAdapter(settings)

    def compile_query_ir(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = payload["request"]
        if not isinstance(request, SearchRequest):
            raise TypeError("request must be SearchRequest")

        intent = self._parser.parse(request)
        query_ir = QueryIR(
            index=request.index,
            query_text=request.query_text,
            language=intent.language,
            must=[QueryIRFilter(field=f.field, operator=f.operator, value=f.value) for f in intent.must],
            should=[QueryIRFilter(field=f.field, operator=f.operator, value=f.value) for f in intent.should],
            sorts=[QueryIRSort(field=s.field, order=s.order) for s in intent.sorts],
            source_fields=intent.source_fields,
            size=intent.size or request.options.size,
            from_=intent.from_ or 0,
            timeout_ms=request.options.timeout_ms,
            needs_clarification=any("AMBIGUOUS_QUERY" in warning for warning in intent.warnings),
            clarification_question=(
                "请补充至少一个明确过滤条件，例如 status=active 或 created_at>=2025-01-01。"
                if any("AMBIGUOUS_QUERY" in warning for warning in intent.warnings)
                else None
            ),
            session_id=request.session_id,
            step_id=request.context.step_id,
            depends_on_step_ids=request.context.depends_on,
            metadata={"query_types": intent.query_types},
        )

        return {
            "intent": intent,
            "query_ir": query_ir,
            "parser_warnings": list(intent.warnings),
        }

    def load_schema(self, payload: dict[str, Any]) -> dict[str, Any]:
        index = payload["index"]
        if not isinstance(index, str):
            raise TypeError("index must be str")
        schema = self._schema_service.load_index_schema(index)
        return {"schema": schema}

    def validate_query_ir(self, payload: dict[str, Any]) -> dict[str, Any]:
        intent = payload["intent"]
        schema = payload["schema"]
        if not isinstance(intent, ParsedIntent):
            raise TypeError("intent must be ParsedIntent")
        if not isinstance(schema, IndexSchema):
            raise TypeError("schema must be IndexSchema")

        warnings = self._validator.validate(intent, schema)
        return {"validator_warnings": warnings}

    def generate_dsl(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = payload["request"]
        intent = payload["intent"]
        schema = payload["schema"]

        if not isinstance(request, SearchRequest):
            raise TypeError("request must be SearchRequest")
        if not isinstance(intent, ParsedIntent):
            raise TypeError("intent must be ParsedIntent")
        if not isinstance(schema, IndexSchema):
            raise TypeError("schema must be IndexSchema")

        dsl = self._dsl_generator.build(intent, schema, timeout_ms=request.options.timeout_ms)
        context = self._guardrails.apply(raw_query_text=request.query_text, dsl=dsl, intent=intent)
        return {
            "dsl": context.dsl,
            "guardrail_warnings": context.warnings,
        }

    def execute_search(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = payload["request"]
        dsl = payload["dsl"]
        if not isinstance(request, SearchRequest):
            raise TypeError("request must be SearchRequest")
        if not isinstance(dsl, dict):
            raise TypeError("dsl must be dict")

        result = self._adapter.execute(
            index=request.index,
            dsl=dsl,
            allow_scroll=request.options.allow_scroll,
            scroll_ttl=request.options.scroll_ttl,
        )
        return {"execution_result": result}
