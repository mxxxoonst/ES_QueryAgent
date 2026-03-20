"""应用层异常与错误码定义。"""

from es_query_agent.models.contract import ErrorCode


class QueryAgentError(Exception):
    """映射到 API 错误契约的领域异常。"""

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
