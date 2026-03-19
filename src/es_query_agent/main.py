"""Application entrypoint for the FastAPI service."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from es_query_agent.api.routes import router
from es_query_agent.models.contract import ErrorCode, ErrorDetail, ErrorResponse


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title="ES Query Agent",
        version="0.1.0",
        description="Skeleton service for a lightweight Elasticsearch query agent.",
    )
    app.include_router(router)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_, exc: RequestValidationError) -> JSONResponse:
        first_error = exc.errors()[0] if exc.errors() else {"msg": "Invalid request payload."}
        detail = ErrorDetail(
            code=ErrorCode.INVALID_REQUEST,
            message=f"Invalid request: {first_error.get('msg', 'validation failed')}",
            suggestion="Check required fields and options range constraints.",
        )
        payload = ErrorResponse(error=detail).model_dump(mode="json")
        return JSONResponse(status_code=422, content=payload)

    return app


app = create_app()
