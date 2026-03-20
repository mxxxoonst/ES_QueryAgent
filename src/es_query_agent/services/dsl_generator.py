"""根据标准化 intent 生成 Elasticsearch DSL。"""

from __future__ import annotations

from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode
from es_query_agent.models.intent import FilterClause, ParsedIntent
from es_query_agent.models.schema import IndexSchema


class DSLGenerator:
    """将 M0 范围内的 intent 稳定映射为 DSL。"""

    _INTEGER_TYPES = {"integer", "long", "short", "byte", "unsigned_long"}
    _FLOAT_TYPES = {"float", "double", "half_float", "scaled_float"}

    def build(self, intent: ParsedIntent, schema: IndexSchema, *, timeout_ms: int | None) -> dict:
        """生成 M0 范围内的安全 DSL 结构。"""
        timeout = self._resolve_timeout(timeout_ms)

        # Backward-compatible with current ParsedIntent model where must/should
        # may not exist yet.
        intent_must = getattr(intent, "must", None) or []
        intent_should = getattr(intent, "should", None) or []
        must_clauses = intent_must if intent_must else intent.filters
        filter_clauses = [self._clause_to_dsl(clause, schema) for clause in must_clauses]
        should_clauses = [self._clause_to_dsl(clause, schema) for clause in intent_should]

        if filter_clauses or should_clauses:
            query: dict = {"bool": {}}
            if filter_clauses:
                query["bool"]["filter"] = filter_clauses
            if should_clauses:
                query["bool"]["should"] = should_clauses
                query["bool"]["minimum_should_match"] = 1
        else:
            query = {"match_all": {}}

        dsl: dict = {
            "query": query,
            "size": intent.size if intent.size is not None else 20,
            "from": intent.from_ if intent.from_ is not None else 0,
            "timeout": timeout,
        }

        if intent.sorts:
            dsl["sort"] = [{sort.field: {"order": sort.order}} for sort in intent.sorts]
        if intent.source_fields:
            dsl["_source"] = intent.source_fields

        return dsl

    def explain(self, intent: ParsedIntent, dsl: dict) -> str:
        """生成简短、稳定的 DSL 可解释说明。"""
        query_type = "bool" if "bool" in dsl.get("query", {}) else "match_all"
        clause_count = len(intent.filters)
        sort_count = len(intent.sorts)
        return f"DSL生成完成：query={query_type}，条件数={clause_count}，排序数={sort_count}。"

    def _resolve_timeout(self, timeout_ms: int | None) -> str:
        """将毫秒超时转换为 ES timeout 字符串，缺省回落到 5s。"""
        if not timeout_ms or timeout_ms <= 0:
            return "5s"
        return f"{max(int(timeout_ms / 1000), 1)}s"

    def _clause_to_dsl(self, clause: FilterClause, schema: IndexSchema) -> dict:
        """将单个过滤条件映射为 DSL 子句，不可映射时抛明确错误。"""
        value = self._cast_value(schema.field_type(clause.field), clause.value)

        if clause.operator == "eq":
            return {"term": {clause.field: value}}
        if clause.operator == "match":
            return {"match": {clause.field: str(value)}}
        if clause.operator in {"gt", "gte", "lt", "lte"}:
            return {"range": {clause.field: {clause.operator: value}}}

        raise QueryAgentError(
            code=ErrorCode.INVALID_REQUEST,
            message=f"无法可靠生成DSL：不支持的操作符 '{clause.operator}'。",
            suggestion="请使用 eq/match/gt/gte/lt/lte。",
            status_code=400,
        )

    def _cast_value(self, field_type: str | None, raw_value: str):
        """按字段类型做安全转换，失败时返回可解释错误。"""
        try:
            if field_type in self._INTEGER_TYPES:
                return int(raw_value)
            if field_type in self._FLOAT_TYPES:
                return float(raw_value)
            if field_type == "boolean":
                return raw_value.strip().lower() in {"1", "true", "yes", "on"}
            return raw_value
        except ValueError as exc:
            raise QueryAgentError(
                code=ErrorCode.INVALID_FIELD_TYPE,
                message=f"字段值类型不匹配：'{raw_value}' 无法转换为 '{field_type}'。",
                suggestion="请检查输入值与 mapping 字段类型是否一致。",
                status_code=400,
            ) from exc
