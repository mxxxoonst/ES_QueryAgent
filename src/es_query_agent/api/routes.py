"""健康检查与查询流程路由。"""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends
from fastapi.responses import JSONResponse

from es_query_agent.agent.api_models import AgentContinueRequest
from es_query_agent.agent.contracts import AgentRunResult
from es_query_agent.agent.runtime import AgentRuntime
from es_query_agent.api.deps import get_agent_runtime, get_query_service
from es_query_agent.core.config import load_settings
from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode, ErrorDetail, ErrorResponse, SearchRequest, SearchResponse
from es_query_agent.services.query_service import QueryService

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    """返回最小健康检查响应。"""
    return {"status": "ok"}


@router.get("/_search", response_model=SearchResponse)
def search(
    service: QueryService = Depends(get_query_service),
    request: SearchRequest = Body(...),
 
) -> SearchResponse | JSONResponse:
    """执行 parser-first 查询流程。"""
    try:
        return service.search(request)
    except QueryAgentError as exc:
        error_response = ErrorResponse(error=ErrorDetail(code=exc.code, message=exc.message, suggestion=exc.suggestion))
        return JSONResponse(status_code=exc.status_code, content=error_response.model_dump(mode="json"))


def _ensure_agent_runtime_enabled() -> ErrorResponse | None:
    settings = load_settings()
    if settings.enable_agent_runtime:
        return None
    return ErrorResponse(
        error=ErrorDetail(
            code=ErrorCode.UNSUPPORTED_OPERATION,
            message="Agent runtime endpoint is disabled.",
            suggestion="Set ENABLE_AGENT_RUNTIME=true to enable /agent endpoints.",
        )
    )


@router.post("/agent/_search", response_model=AgentRunResult)
def agent_search(
    request: SearchRequest = Body(...),
    runtime: AgentRuntime = Depends(get_agent_runtime),
) -> AgentRunResult | JSONResponse:
    """执行 phase-2/3 agent runtime 查询流程（feature flag 控制）。"""
    disabled = _ensure_agent_runtime_enabled()
    if disabled is not None:
        return JSONResponse(status_code=404, content=disabled.model_dump(mode="json"))

    try:
        return runtime.run(request)
    except QueryAgentError as exc:
        error_response = ErrorResponse(error=ErrorDetail(code=exc.code, message=exc.message, suggestion=exc.suggestion))
        return JSONResponse(status_code=exc.status_code, content=error_response.model_dump(mode="json"))


@router.post("/agent/_continue", response_model=AgentRunResult)
def agent_continue(
    request: AgentContinueRequest = Body(...),
    runtime: AgentRuntime = Depends(get_agent_runtime),
) -> AgentRunResult | JSONResponse:
    """继续 clarification 暂停的 agent 会话。"""
    disabled = _ensure_agent_runtime_enabled()
    if disabled is not None:
        return JSONResponse(status_code=404, content=disabled.model_dump(mode="json"))

    try:
        return runtime.continue_run(session_id=request.session_id, user_answer=request.user_answer)
    except QueryAgentError as exc:
        error_response = ErrorResponse(error=ErrorDetail(code=exc.code, message=exc.message, suggestion=exc.suggestion))
        return JSONResponse(status_code=exc.status_code, content=error_response.model_dump(mode="json"))
