"""External request and response contract models for the /_search API."""
# 定义了外部请求和响应、错误码、上下文、多步查询时的保存状态
from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class ErrorCode(StrEnum):
    """Standardized error codes for M0 contract."""

    UNKNOWN_FIELD = "UNKNOWN_FIELD"
    INVALID_FIELD_TYPE = "INVALID_FIELD_TYPE"
    UNSUPPORTED_OPERATION = "UNSUPPORTED_OPERATION"
    AMBIGUOUS_QUERY = "AMBIGUOUS_QUERY"
    INVALID_REQUEST = "INVALID_REQUEST"


class SearchOptions(BaseModel):
    """Optional execution-related options for query request."""

    size: int = Field(default=20, ge=1, le=1000)
    timeout_ms: int = Field(default=5000, ge=100, le=60000)
    allow_scroll: bool = False
    scroll_ttl: str | None = Field(default=None, description="Elasticsearch scroll keepalive, e.g. 1m")


class SearchContext(BaseModel):
    """Context fields for multi-step query references."""

    step_id: str | None = None
    depends_on: list[str] = Field(default_factory=list)


class SearchRequest(BaseModel):
    """Request contract for GET /_search."""

    session_id: str | None = None
    index: str = Field(..., min_length=1)
    query_text: str = Field(..., min_length=1)
    options: SearchOptions = Field(default_factory=SearchOptions)
    context: SearchContext = Field(default_factory=SearchContext)


class IntentSummary(BaseModel):
    """Compact intent summary included in successful responses."""

    index: str
    language: str
    query_types: list[str] = Field(default_factory=list)


class SearchData(BaseModel):
    """Execution result payload for search response."""

    hits: list[dict[str, Any]] = Field(default_factory=list)
    aggregations: dict[str, Any] | None = None
    scroll_id: str | None = None


class MemoryState(BaseModel):
    """Memory metadata for session/multi-step context."""

    session_id: str | None = None
    step_id: str | None = None
    stored: bool = False
    store: str = "none"


class ErrorDetail(BaseModel):
    """Structured API error payload."""

    code: ErrorCode
    message: str
    suggestion: str | None = None


class SearchResponse(BaseModel):
    """Successful response contract for GET /_search."""

    request_id: str = Field(default_factory=lambda: str(uuid4()))
    status: Literal["ok"] = "ok"
    intent: IntentSummary
    dsl: dict[str, Any]
    explanation: str
    warnings: list[str] = Field(default_factory=list)
    data: SearchData = Field(default_factory=SearchData)
    memory: MemoryState = Field(default_factory=MemoryState)
    error: None = None


class ErrorResponse(BaseModel):
    """Error response contract for GET /_search."""

    request_id: str = Field(default_factory=lambda: str(uuid4()))
    status: Literal["error"] = "error"
    error: ErrorDetail
