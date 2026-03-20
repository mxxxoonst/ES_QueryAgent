"""解释与告警生成模块（独立于 HTTP handler）。"""

from __future__ import annotations

from es_query_agent.models.contract import SearchRequest
from es_query_agent.models.intent import ParsedIntent


class QueryExplainer:
    """根据 intent 与 DSL 生成稳定 explanation 和 warnings。"""

    def build_explanation(self, request: SearchRequest, intent: ParsedIntent, dsl: dict) -> str:
        """生成简洁自然语言说明：索引、条件、排序、返回条数与字段。"""
        filter_text = self._format_filters(intent)
        sort_text = self._format_sort(intent)
        size = dsl.get("size", 20)
        source_fields = dsl.get("_source")
        field_text = "全部字段" if not source_fields else ",".join(source_fields)
        return (
            f"在索引 {request.index} 中，{filter_text}；{sort_text}；"
            f"返回 {size} 条，字段：{field_text}。"
        )

    def build_warnings(
        self,
        request: SearchRequest,
        intent: ParsedIntent,
        *,
        validator_warnings: list[str],
        guardrail_warnings: list[str],
    ) -> list[str]:
        """按分类生成稳定 warning 列表。"""
        warnings: list[str] = []

        for warning in intent.warnings:
            if "AMBIGUOUS_QUERY" in warning:
                warnings.append(warning)
            elif "FIELD_SEMANTIC_UNCERTAIN" in warning:
                warnings.append(warning)

        options_fields_set = request.options.__pydantic_fields_set__
        request_fields_set = request.__pydantic_fields_set__
        options_explicit = "options" in request_fields_set

        if not options_explicit or "size" not in options_fields_set:
            warnings.append("DEFAULT_VALUE_APPLIED: size=20")
        if not options_explicit or "timeout_ms" not in options_fields_set:
            warnings.append("DEFAULT_VALUE_APPLIED: timeout=5s")

        for warning in validator_warnings + guardrail_warnings:
            lowered = warning.lower()
            if "wildcard" in lowered or "unbounded" in lowered or "large result" in lowered or "depth" in lowered:
                warnings.append(f"HIGH_COST_QUERY: {warning}")

        return self._dedupe_keep_order(warnings)

    def _format_filters(self, intent: ParsedIntent) -> str:
        """格式化主要过滤条件。"""
        clauses = intent.must if intent.must else intent.filters
        if not clauses:
            return "未识别明确过滤条件"

        parts: list[str] = []
        for clause in clauses[:3]:
            parts.append(f"{clause.field} {clause.operator} {clause.value}")

        extra = "" if len(clauses) <= 3 else f" 等{len(clauses)}个条件"
        return f"过滤条件：{'; '.join(parts)}{extra}"

    def _format_sort(self, intent: ParsedIntent) -> str:
        """格式化排序说明。"""
        if not intent.sorts:
            return "未指定排序"
        first = intent.sorts[0]
        return f"排序：{first.field} {first.order}"

    def _dedupe_keep_order(self, values: list[str]) -> list[str]:
        """按出现顺序去重。"""
        seen: set[str] = set()
        result: list[str] = []
        for value in values:
            if value not in seen:
                seen.add(value)
                result.append(value)
        return result
