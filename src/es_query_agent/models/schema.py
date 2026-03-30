"""Index mapping schema models used by validation and DSL generation."""
##ES mapping 扁平化得到field->type
##判断某个field是否适合做term/match/range/sort等查询类型，供DSL生成等模块使用
from __future__ import annotations

from difflib import get_close_matches

from pydantic import BaseModel, Field


class IndexSchema(BaseModel):
    """Flattened representation of an Elasticsearch index mapping."""
    #index，field_types 是 Pydantic模型字段会参与实例化
    index: str
    field_types: dict[str, str] = Field(default_factory=dict)
    #类变量，不参与实例化
    #Pydantic模型会将下划线开头的类变量视为私有属性，不会将其作为模型字段进行实例化。
    # 这些类变量在IndexSchema类中定义了不同类型的ES字段集合，用于判断某个字段是否适合做term/match/range/sort等查询类型，供DSL生成等模块使用。
    _NUMERIC_TYPES = {
        "integer",
        "long",
        "short",
        "byte",
        "float",
        "double",
        "half_float",
        "scaled_float",
        "unsigned_long",
    }
    _RANGE_TYPES = _NUMERIC_TYPES | {"date", "date_nanos"}
    _MATCH_TYPES = {"text", "keyword", "wildcard", "constant_keyword"}
    _TERM_TYPES = _NUMERIC_TYPES | {"keyword", "boolean", "date", "date_nanos", "wildcard", "constant_keyword"}
    _SORT_TYPES = _NUMERIC_TYPES | {"date", "date_nanos", "keyword", "boolean"}

    def has_field(self, field: str) -> bool:
        """Return whether a field exists in the flattened mapping."""
        return field in self.field_types

    def field_type(self, field: str) -> str | None:
        """Get mapped ES type for a field, if present."""
        return self.field_types.get(field)

    def all_fields(self) -> list[str]:
        """Return sorted field names known by this schema."""
        return sorted(self.field_types.keys())

    def suggest_field(self, field: str) -> str | None:
        """Suggest a likely field name for typo-like unknown fields."""
        match = get_close_matches(field, self.field_types.keys(), n=1, cutoff=0.6)
        return match[0] if match else None
    
    ## 判断field 类型是否与某种查询类型兼容的工具方法，供DSL生成等模块使用
    def can_term(self, field: str) -> bool:
        """Return whether field type is suitable for term-like queries."""
        field_type = self.field_type(field)
        return field_type in self._TERM_TYPES

    def can_match(self, field: str) -> bool:
        """Return whether field type is suitable for match-like queries."""
        field_type = self.field_type(field)
        return field_type in self._MATCH_TYPES

    def can_range(self, field: str) -> bool:
        """Return whether field type is suitable for range queries."""
        field_type = self.field_type(field)
        return field_type in self._RANGE_TYPES

    def can_sort(self, field: str) -> bool:
        """Return whether field type is suitable for sorting."""
        field_type = self.field_type(field)
        return field_type in self._SORT_TYPES

    def capabilities(self, field: str) -> dict[str, bool]:
        """Return simplified M0 capability flags for a field."""
        return {
            "term": self.can_term(field),
            "match": self.can_match(field),
            "range": self.can_range(field),
            "sort": self.can_sort(field),
        }
