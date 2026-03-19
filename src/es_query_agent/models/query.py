"""Compatibility re-exports for previous query model imports."""

from es_query_agent.models.contract import (
    ErrorCode,
    ErrorResponse,
    IntentSummary,
    SearchContext,
    SearchData,
    SearchOptions,
    SearchRequest,
    SearchResponse,
)

__all__ = [
    "SearchRequest",
    "SearchResponse",
    "IntentSummary",
    "ErrorResponse",
    "ErrorCode",
    "SearchOptions",
    "SearchContext",
    "SearchData",
]
