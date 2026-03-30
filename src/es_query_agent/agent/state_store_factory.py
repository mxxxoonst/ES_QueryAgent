"""Factory for selecting runtime state store backend."""

from __future__ import annotations

from es_query_agent.agent.state_store import InMemoryStateStore
from es_query_agent.agent.state_store_base import StateStoreProtocol
from es_query_agent.agent.state_store_redis import RedisStateStore
from es_query_agent.core.config import AppSettings


def build_state_store(settings: AppSettings) -> StateStoreProtocol:
    """Create state store based on runtime settings."""
    backend = settings.agent_state_store_backend.lower()
    if backend == "redis":
        if not settings.redis_url:
            raise ValueError("REDIS_URL is required when AGENT_STATE_STORE_BACKEND=redis")
        return RedisStateStore(redis_url=settings.redis_url, ttl_seconds=settings.agent_session_ttl_seconds)
    return InMemoryStateStore(ttl_seconds=settings.agent_session_ttl_seconds)
