"""Elasticsearch execution adapter with mock and real modes."""

from __future__ import annotations

import httpx

from es_query_agent.core.config import AppSettings
from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode


class ElasticsearchAdapter:
    """Execute search requests either in mock mode or against real ES."""

    def __init__(self, settings: AppSettings) -> None:
        self._settings = settings

    def execute(self, *, index: str, dsl: dict, allow_scroll: bool, scroll_ttl: str | None) -> dict:
        """Execute query and return normalized data payload."""
        if self._settings.es_execution_mode.lower() == "mock":
            return {
                "hits": [],
                "aggregations": None,
                "scroll_id": "mock-scroll-id" if allow_scroll else None,
                "index": index,
                "mode": "mock",
                "dsl_preview": dsl,
            }

        return self._execute_real(index=index, dsl=dsl, allow_scroll=allow_scroll, scroll_ttl=scroll_ttl)

    def _execute_real(self, *, index: str, dsl: dict, allow_scroll: bool, scroll_ttl: str | None) -> dict:
        url = f"{self._settings.es_base_url.rstrip('/')}/{index}/_search"
        params = {"scroll": scroll_ttl} if allow_scroll and scroll_ttl else None
        try:
            response = httpx.post(url, json=dsl, params=params, timeout=self._settings.es_request_timeout_s)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise QueryAgentError(
                code=ErrorCode.UNSUPPORTED_OPERATION,
                message=f"Elasticsearch rejected query for index '{index}'.",
                suggestion="Check generated DSL and index mapping.",
                status_code=502,
            ) from exc
        except httpx.HTTPError as exc:
            raise QueryAgentError(
                code=ErrorCode.UNSUPPORTED_OPERATION,
                message="Failed to connect to Elasticsearch.",
                suggestion="Check ES_BASE_URL/network and service status.",
                status_code=502,
            ) from exc

        payload = response.json()
        return {
            "hits": payload.get("hits", {}).get("hits", []),
            "aggregations": payload.get("aggregations"),
            "scroll_id": payload.get("_scroll_id"),
            "index": index,
            "mode": "real",
        }
