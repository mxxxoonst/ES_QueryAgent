"""HTTP routes for health checks and parser-first search flow."""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends
from fastapi.responses import JSONResponse

from es_query_agent.api.deps import get_query_service
from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorDetail, ErrorResponse, SearchRequest, SearchResponse
from es_query_agent.services.query_service import QueryService

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    """Return a minimal health response for liveness checks."""
    return {"status": "ok"}


@router.get("/_search", response_model=SearchResponse)
def search(
    request: SearchRequest = Body(...),
    service: QueryService = Depends(get_query_service),
) -> SearchResponse | JSONResponse:
    """Execute parser-first placeholder query workflow."""
    try:
        return service.search(request)
    except QueryAgentError as exc:
        error_response = ErrorResponse(error=ErrorDetail(code=exc.code, message=exc.message, suggestion=exc.suggestion))
        return JSONResponse(status_code=exc.status_code, content=error_response.model_dump(mode="json"))
