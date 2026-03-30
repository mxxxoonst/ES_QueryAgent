"""规则优先的 M0 查询意图解析模块。"""

from __future__ import annotations

import re

from es_query_agent.models.contract import SearchRequest
from es_query_agent.models.intent import FilterClause, ParsedIntent, SortClause


class QueryParser:
    """将中英文较结构化查询语句解析为标准 intent。"""

    _COMPARE_PATTERN = re.compile(
        r"(?P<field>[A-Za-z_][A-Za-z0-9_.]*)\s*(?P<op>>=|<=|>|<|=)\s*(?P<value>[A-Za-z0-9_:\-.]+)"
    )
    _CONTAINS_EN_PATTERN = re.compile(
        r"(?P<field>[A-Za-z_][A-Za-z0-9_.]*)\s+contains\s+(?P<value>[A-Za-z0-9_\-.]+)",
        re.IGNORECASE,
    )
    _CONTAINS_ZH_PATTERN = re.compile(
        r"(?P<field>[A-Za-z_][A-Za-z0-9_.]*)\s*包含\s*(?P<value>[A-Za-z0-9_\-.]+)"
    )

    _LAST_DAYS_EN_PATTERN = re.compile(r"last\s+(?P<days>\d+)\s+days", re.IGNORECASE)
    _LAST_DAYS_ZH_PATTERN = re.compile(r"最近\s*(?P<days>\d+)\s*天")

    _SORT_EN_PATTERN = re.compile(
        r"sort\s+by\s+(?P<field>[A-Za-z_][A-Za-z0-9_.]*)\s*(?P<order>asc|desc)?",
        re.IGNORECASE,
    )
    _SORT_ZH_PATTERN = re.compile(r"按\s*(?P<field>[A-Za-z_][A-Za-z0-9_.]*)\s*(?P<order>升序|降序|倒序)?")

    _FIELDS_ZH_PATTERN = re.compile(r"(?:只要|仅返回|返回字段)\s*[:：]?\s*(?P<fields>[A-Za-z0-9_,\s]+)")
    _FIELDS_EN_PATTERN = re.compile(
        r"(?:fields|return\s+fields)\s*[:=]?\s*(?P<fields>[A-Za-z0-9_,\s]+)",
        re.IGNORECASE,
    )

    _TOP_EN_PATTERN = re.compile(r"top\s+(?P<size>\d+)", re.IGNORECASE)
    _TOP_ZH_PATTERN = re.compile(r"前\s*(?P<size>\d+)\s*条")
    _PAGE_SIZE_EN_PATTERN = re.compile(r"page\s*(?P<page>\d+)\s*size\s*(?P<size>\d+)", re.IGNORECASE)
    _PAGE_SIZE_ZH_PATTERN = re.compile(r"第\s*(?P<page>\d+)\s*页\s*每页\s*(?P<size>\d+)\s*条")

    _OR_HINTS = (" or ", " OR ", " 或 ")

    def parse(self, request: SearchRequest) -> ParsedIntent:
        """解析请求文本并输出标准化 intent。"""
        text = request.query_text.strip()
        language = self._detect_language(text)

        filters = self._parse_filters(text)
        must, should = self._split_bool_groups(text, filters)
        sorts = self._parse_sort(text)
        source_fields = self._parse_source_fields(text)
        parsed_size, parsed_from = self._parse_pagination(text)

        effective_size = parsed_size if parsed_size is not None else request.options.size
        effective_from = parsed_from if parsed_from is not None else 0

        query_types = self._collect_query_types(filters, sorts, effective_size, source_fields)
        warnings: list[str] = []

        if self._contains_relative_time(text):
            warnings.append("FIELD_SEMANTIC_UNCERTAIN: 最近N天/last N days 默认映射到 created_at 字段")

        if not filters and not sorts and not source_fields:
            warnings.append("AMBIGUOUS_QUERY: no clear filter/sort/source intent detected; fallback may be broad.")

        return ParsedIntent(
            index=request.index,
            original_text=text,
            language=language,
            query_types=query_types,
            filters=filters,
            must=must,
            should=should,
            sorts=sorts,
            source_fields=source_fields,
            size=effective_size,
            from_=effective_from,
            warnings=warnings,
        )

    def _detect_language(self, text: str) -> str:
        """检测输入文本语言类型。"""
        if re.search(r"[\u4e00-\u9fff]", text) and re.search(r"[A-Za-z]", text):
            return "mixed"
        if re.search(r"[\u4e00-\u9fff]", text):
            return "zh"
        if re.search(r"[A-Za-z]", text):
            return "en"
        return "unknown"

    def _parse_filters(self, text: str) -> list[FilterClause]:
        """提取 term/match/range 条件。"""
        filters: list[FilterClause] = []

        for match in self._COMPARE_PATTERN.finditer(text):
            filters.append(
                FilterClause(
                    field=match.group("field"),
                    operator=self._map_operator(match.group("op")),
                    value=match.group("value"),
                )
            )

        for match in self._CONTAINS_EN_PATTERN.finditer(text):
            filters.append(FilterClause(field=match.group("field"), operator="match", value=match.group("value")))

        for match in self._CONTAINS_ZH_PATTERN.finditer(text):
            filters.append(FilterClause(field=match.group("field"), operator="match", value=match.group("value")))

        for match in self._LAST_DAYS_EN_PATTERN.finditer(text):
            days = int(match.group("days"))
            filters.append(FilterClause(field="created_at", operator="gte", value=f"now-{days}d/d"))

        for match in self._LAST_DAYS_ZH_PATTERN.finditer(text):
            days = int(match.group("days"))
            filters.append(FilterClause(field="created_at", operator="gte", value=f"now-{days}d/d"))

        return filters

    def _split_bool_groups(self, text: str, filters: list[FilterClause]) -> tuple[list[FilterClause], list[FilterClause]]:
        """按 OR 线索拆分 must/should。"""
        if not filters:
            return [], []
        if any(hint in text for hint in self._OR_HINTS):
            return [], filters
        return filters, []

    def _parse_sort(self, text: str) -> list[SortClause]:
        """提取排序规则。"""
        match_en = self._SORT_EN_PATTERN.search(text)
        if match_en:
            order = (match_en.group("order") or "desc").lower()
            return [SortClause(field=match_en.group("field"), order=order)]

        match_zh = self._SORT_ZH_PATTERN.search(text)
        if match_zh:
            raw_order = match_zh.group("order") or "倒序"
            order = "asc" if raw_order == "升序" else "desc"
            return [SortClause(field=match_zh.group("field"), order=order)]

        return []

    def _parse_source_fields(self, text: str) -> list[str] | None:
        """提取 _source 字段选择。"""
        match_zh = self._FIELDS_ZH_PATTERN.search(text)
        if match_zh:
            return self._split_fields(match_zh.group("fields"))

        match_en = self._FIELDS_EN_PATTERN.search(text)
        if match_en:
            return self._split_fields(match_en.group("fields"))

        return None

    def _parse_pagination(self, text: str) -> tuple[int | None, int | None]:
        """提取分页参数（page/size 或 前N条）。"""
        match_page_en = self._PAGE_SIZE_EN_PATTERN.search(text)
        if match_page_en:
            page = int(match_page_en.group("page"))
            size = int(match_page_en.group("size"))
            return size, max(page - 1, 0) * size

        match_page_zh = self._PAGE_SIZE_ZH_PATTERN.search(text)
        if match_page_zh:
            page = int(match_page_zh.group("page"))
            size = int(match_page_zh.group("size"))
            return size, max(page - 1, 0) * size

        match_top_en = self._TOP_EN_PATTERN.search(text)
        if match_top_en:
            return int(match_top_en.group("size")), 0

        match_top_zh = self._TOP_ZH_PATTERN.search(text)
        if match_top_zh:
            return int(match_top_zh.group("size")), 0

        return None, None

    def _split_fields(self, text: str) -> list[str]:
        """拆分字段列表字符串。"""
        parts = [part.strip() for part in text.replace("，", ",").split(",")]
        return [part for part in parts if part]

    def _map_operator(self, operator: str) -> str:
        """将比较符映射为标准操作符。"""
        return {"=": "eq", ">": "gt", ">=": "gte", "<": "lt", "<=": "lte"}[operator]

    def _contains_relative_time(self, text: str) -> bool:
        """判断是否出现最近N天/last N days 表达。"""
        return bool(self._LAST_DAYS_EN_PATTERN.search(text) or self._LAST_DAYS_ZH_PATTERN.search(text))

        self,
    def _collect_query_types(
        self,
        filters: list[FilterClause],
        sorts: list[SortClause],
        size: int,
        source_fields: list[str] | None,
    ) -> list[str]:
        """根据解析结果归纳 query_type 标签。"""
        query_types: set[str] = set()

        for clause in filters:
            if clause.operator in {"gt", "gte", "lt", "lte"}:
                query_types.add("range")
            elif clause.operator == "match":
                query_types.add("match")
            elif clause.operator == "eq":
                query_types.add("term")

        if len(filters) > 1:
            query_types.add("bool")
            query_types.add("filter")
        if sorts:
            query_types.add("sort")
        if size != 20:
            query_types.add("pagination")
        if source_fields:
            query_types.add("_source")

        return sorted(query_types)
