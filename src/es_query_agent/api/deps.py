"""路由依赖提供器。"""

from __future__ import annotations

from es_query_agent.agent.policy.llm_policy import LLMPolicy, MockLLMProvider
from es_query_agent.agent.policy.providers.openai_client import OpenAIResponsesProvider
from es_query_agent.agent.runtime import AgentRuntime
from es_query_agent.agent.state_store_base import StateStoreProtocol
from es_query_agent.agent.state_store_factory import build_state_store
from es_query_agent.agent.tracing import InMemoryTracer
from es_query_agent.core.config import AppSettings, load_settings
from es_query_agent.services.query_service import QueryService

_ALLOWED_TOOLS = {"compile_query_ir", "load_schema", "validate_query_ir", "generate_dsl", "execute_search"}

_SHARED_TRACER = InMemoryTracer(max_events=5000)
_SHARED_STATE_STORE: StateStoreProtocol | None = None
_SHARED_STATE_STORE_SIG: tuple[str, str | None, int] | None = None


def get_query_service() -> QueryService:
    """通过统一配置加载并构建查询服务。"""
    return QueryService(load_settings())


def _resolve_state_store(settings: AppSettings) -> StateStoreProtocol:
    global _SHARED_STATE_STORE, _SHARED_STATE_STORE_SIG

    sig = (settings.agent_state_store_backend, settings.redis_url, settings.agent_session_ttl_seconds)
    if _SHARED_STATE_STORE is None or _SHARED_STATE_STORE_SIG != sig:
        _SHARED_STATE_STORE = build_state_store(settings)
        _SHARED_STATE_STORE_SIG = sig
    return _SHARED_STATE_STORE


def _resolve_policy(settings: AppSettings):
    provider = settings.agent_policy_provider.lower()
    if provider == "openai":
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when AGENT_POLICY_PROVIDER=openai")
        openai_provider = OpenAIResponsesProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            endpoint=settings.openai_responses_endpoint,
            timeout_s=settings.es_request_timeout_s,
        )
        return LLMPolicy(openai_provider, allowed_tools=_ALLOWED_TOOLS)

    if provider == "llm_mock":
        return LLMPolicy(MockLLMProvider(), allowed_tools=_ALLOWED_TOOLS)

    return None


def get_agent_runtime() -> AgentRuntime:
    """通过统一配置加载并构建 agent runtime。"""
    settings = load_settings()
    policy = _resolve_policy(settings)
    state_store = _resolve_state_store(settings)
    return AgentRuntime(settings, policy=policy, state_store=state_store, tracer=_SHARED_TRACER)
