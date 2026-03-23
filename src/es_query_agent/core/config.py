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
    )
