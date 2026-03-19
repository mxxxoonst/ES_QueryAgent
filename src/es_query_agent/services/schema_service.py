"""Schema understanding service for loading and flattening index mappings."""

from __future__ import annotations

from es_query_agent.core.config import AppSettings
from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode
from es_query_agent.models.schema import IndexSchema
from es_query_agent.services.schema_provider import (
    ElasticsearchMappingProvider,
    LocalFileMappingProvider,
    MappingProvider,
)


class SchemaService:
    """Load index schema via pluggable mapping providers."""

    def __init__(self, settings: AppSettings, provider: MappingProvider | None = None) -> None:
        self._settings = settings
        self._provider = provider or self._build_provider(settings)

    def load_index_schema(self, index: str) -> IndexSchema:
        """Load and flatten mapping for the given index."""
        payload = self._provider.get_mapping(index)
        mapping = self._extract_mapping_payload(payload, index=index)
        field_types = self._flatten_properties(mapping.get("properties", {}))

        if not field_types:
            raise QueryAgentError(
                code=ErrorCode.INVALID_REQUEST,
                message=f"Index '{index}' mapping has no properties.",
                suggestion="Check mapping configuration or target index.",
                status_code=400,
            )

        return IndexSchema(index=index, field_types=field_types)

    def _build_provider(self, settings: AppSettings) -> MappingProvider:
        if settings.use_mock_mapping:
            return LocalFileMappingProvider(settings.mock_mapping_dir)
        return ElasticsearchMappingProvider(
            base_url=settings.es_base_url,
            timeout_s=settings.es_request_timeout_s,
        )

    def _extract_mapping_payload(self, payload: dict, *, index: str) -> dict:
        if "mappings" in payload:
            return payload["mappings"]

        if index in payload and "mappings" in payload[index]:
            return payload[index]["mappings"]

        if payload:
            first_value = next(iter(payload.values()))
            if isinstance(first_value, dict) and "mappings" in first_value:
                return first_value["mappings"]

        raise QueryAgentError(
            code=ErrorCode.INVALID_REQUEST,
            message="Could not extract mappings from payload.",
            suggestion="Use ES mapping format containing a 'mappings' object.",
            status_code=400,
        )

    def _flatten_properties(self, properties: dict, prefix: str = "") -> dict[str, str]:
        field_types: dict[str, str] = {}
        for field_name, field_meta in properties.items():
            full_name = f"{prefix}.{field_name}" if prefix else field_name
            field_type = field_meta.get("type")
            if field_type:
                field_types[full_name] = field_type

            for sub_field, sub_meta in field_meta.get("fields", {}).items():
                sub_type = sub_meta.get("type")
                if sub_type:
                    field_types[f"{full_name}.{sub_field}"] = sub_type

            nested_properties = field_meta.get("properties")
            if isinstance(nested_properties, dict):
                field_types.update(self._flatten_properties(nested_properties, prefix=full_name))

        return field_types
