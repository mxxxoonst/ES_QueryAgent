"""Mapping provider abstractions for schema understanding."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable, Protocol

import httpx

from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode

#从ES的_mapping API中读取mapping
#Protocol 定义协议接口，任何对象只要有get_mapping(self, index: str) -> dict这个方法就可以当做MappingProvider使用。
# LocalFileMappingProvider 和 ElasticsearchMappingProvider 实现了这个接口，提供了从本地文件和ES API获取mapping的功能。
class MappingProvider(Protocol):
    """Abstract mapping provider used by schema service."""

    def get_mapping(self, index: str) -> dict:
        """Return raw mapping payload for the given index."""


class LocalFileMappingProvider:
    """Load mapping payload from local JSON files."""

    def __init__(self, base_dir: str) -> None:
        self._base_dir = Path(base_dir)

    def get_mapping(self, index: str) -> dict:
        candidate_paths = [
            self._base_dir / f"{index}_mapping.json",
            self._base_dir / f"{index}.json",
        ]
        for path in candidate_paths:
            if path.exists():
                return json.loads(path.read_text(encoding="utf-8"))

        raise QueryAgentError(
            code=ErrorCode.INVALID_REQUEST,
            message=f"Mock mapping for index '{index}' not found under {self._base_dir}.",
            suggestion=f"Add '{index}_mapping.json' into {self._base_dir}.",
            status_code=404,
        )


class ElasticsearchMappingProvider:
    """Load mapping payload from Elasticsearch mapping API."""

    def __init__(
        self,
        *,
        base_url: str,
        timeout_s: float,
        fetcher: Callable[..., httpx.Response] | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_s = timeout_s
        self._fetcher = fetcher or httpx.get

    def get_mapping(self, index: str) -> dict:
        url = f"{self._base_url}/{index}/_mapping"
        try:
            response = self._fetcher(url, timeout=self._timeout_s)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as exc:
            raise QueryAgentError(
                code=ErrorCode.UNSUPPORTED_OPERATION,
                message=f"Failed to fetch mapping for index '{index}' from Elasticsearch.",
                suggestion="Check ES_BASE_URL/network/index existence.",
                status_code=502,
            ) from exc
