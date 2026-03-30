"""应用配置模型与环境加载辅助模块。"""

from __future__ import annotations

import os

from pydantic import BaseModel, Field


class AppSettings(BaseModel):
    """默认值、Schema 加载与 ES 执行模式的运行时配置。"""

    default_size: int = Field(default=20, ge=1, le=1000)
    default_timeout_ms: int = Field(default=5000, ge=100, le=60000)
    allow_scroll: bool = False

    use_mock_mapping: bool = True
    mock_mapping_dir: str = "examples/schema"

    es_execution_mode: str = "mock"
    es_base_url: str = "http://localhost:9200"
    es_request_timeout_s: float = 10.0

    enable_agent_runtime: bool = False

    agent_policy_provider: str = "mock"
    openai_api_key: str | None = None
    openai_model: str = "gpt-5-mini"
    openai_responses_endpoint: str = "https://api.openai.com/v1/responses"

    agent_state_store_backend: str = "memory"
    redis_url: str | None = None
    agent_session_ttl_seconds: int = Field(default=1800, ge=60, le=86400)

    agent_max_steps: int = Field(default=6, ge=1, le=50)
    agent_max_tool_calls: int = Field(default=10, ge=1, le=200)
    agent_max_runtime_ms: int = Field(default=20000, ge=100, le=600000)
    agent_max_clarification_turns: int = Field(default=2, ge=1, le=20)

    agent_max_llm_calls: int = Field(default=10, ge=1, le=500)
    agent_max_total_tokens: int = Field(default=50000, ge=1, le=5_000_000)


def _to_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_settings() -> AppSettings:
    """从环境变量加载应用配置。"""
    return AppSettings(
        default_size=int(os.getenv("DEFAULT_SIZE", "20")),
        default_timeout_ms=int(os.getenv("DEFAULT_TIMEOUT_MS", "5000")),
        allow_scroll=_to_bool(os.getenv("ALLOW_SCROLL"), False),
        use_mock_mapping=_to_bool(os.getenv("USE_MOCK_MAPPING"), True),
        mock_mapping_dir=os.getenv("MOCK_MAPPING_DIR", "examples/schema"),
        es_execution_mode=os.getenv("ES_EXECUTION_MODE", "mock"),
        es_base_url=os.getenv("ES_BASE_URL", "http://localhost:9200"),
        es_request_timeout_s=float(os.getenv("ES_REQUEST_TIMEOUT_S", "10.0")),
        enable_agent_runtime=_to_bool(os.getenv("ENABLE_AGENT_RUNTIME"), False),
        agent_policy_provider=os.getenv("AGENT_POLICY_PROVIDER", "mock"),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-5-mini"),
        openai_responses_endpoint=os.getenv("OPENAI_RESPONSES_ENDPOINT", "https://api.openai.com/v1/responses"),
        agent_state_store_backend=os.getenv("AGENT_STATE_STORE_BACKEND", "memory"),
        redis_url=os.getenv("REDIS_URL"),
        agent_session_ttl_seconds=int(os.getenv("AGENT_SESSION_TTL_SECONDS", "1800")),
        agent_max_steps=int(os.getenv("AGENT_MAX_STEPS", "6")),
        agent_max_tool_calls=int(os.getenv("AGENT_MAX_TOOL_CALLS", "10")),
        agent_max_runtime_ms=int(os.getenv("AGENT_MAX_RUNTIME_MS", "20000")),
        agent_max_clarification_turns=int(os.getenv("AGENT_MAX_CLARIFICATION_TURNS", "2")),
        agent_max_llm_calls=int(os.getenv("AGENT_MAX_LLM_CALLS", "10")),
        agent_max_total_tokens=int(os.getenv("AGENT_MAX_TOTAL_TOKENS", "50000")),
    )
