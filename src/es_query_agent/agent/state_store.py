"""Session state store for agent runtime multi-turn flow."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from pydantic import BaseModel

from es_query_agent.agent.contracts import AgentState


class SessionRecord(BaseModel):
    """Stored state envelope with expiry metadata."""

    session_id: str
    state: AgentState
    expires_at: datetime


class InMemoryStateStore:
    """TTL-based in-memory state store for agent sessions."""

    def __init__(self, ttl_seconds: int = 1800) -> None:
        self._ttl_seconds = ttl_seconds
        self._records: dict[str, SessionRecord] = {}

    def save(self, state: AgentState) -> None:
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=self._ttl_seconds)
        self._records[state.session_id] = SessionRecord(
            session_id=state.session_id,
            state=state.model_copy(deep=True),
            expires_at=expires_at,
        )

    def load(self, session_id: str) -> AgentState | None:
        self._purge_expired()
        record = self._records.get(session_id)
        if record is None:
            return None
        return record.state.model_copy(deep=True)

    def delete(self, session_id: str) -> None:
        self._records.pop(session_id, None)

    def _purge_expired(self) -> None:
        now = datetime.now(timezone.utc)
        expired = [session_id for session_id, record in self._records.items() if record.expires_at <= now]
        for session_id in expired:
            self._records.pop(session_id, None)
