"""Redis-backed state store (optional, feature-switched)."""

from __future__ import annotations

import json
from datetime import timedelta

from es_query_agent.agent.contracts import AgentState


class RedisStateStoreError(RuntimeError):
    """Raised when Redis state store operations fail."""


class RedisStateStore:
    """Minimal Redis implementation for AgentState persistence."""

    def __init__(self, *, redis_url: str, ttl_seconds: int = 1800) -> None:
        try:
            import redis
        except ImportError as exc:  # pragma: no cover
            raise RedisStateStoreError("redis package is required for RedisStateStore") from exc

        self._client = redis.Redis.from_url(redis_url)
        self._ttl_seconds = ttl_seconds

    def save(self, state: AgentState) -> None:
        key = self._key(state.session_id)
        value = state.model_dump_json()
        self._client.setex(key, timedelta(seconds=self._ttl_seconds), value)

    def load(self, session_id: str) -> AgentState | None:
        key = self._key(session_id)
        raw = self._client.get(key)
        if raw is None:
            return None
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        return AgentState.model_validate(json.loads(raw))

    def delete(self, session_id: str) -> None:
        self._client.delete(self._key(session_id))

    def _key(self, session_id: str) -> str:
        return f"es_query_agent:session:{session_id}"
