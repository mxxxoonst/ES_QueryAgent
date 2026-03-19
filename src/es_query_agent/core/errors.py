"""Application-level exception and error-code definitions."""

from es_query_agent.models.contract import ErrorCode


class QueryAgentError(Exception):
    """Domain error mapped to API error contract."""

    def __init__(
        self,
        *,
        code: ErrorCode,
        message: str,
        suggestion: str | None = None,
        status_code: int = 400,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.suggestion = suggestion
        self.status_code = status_code
