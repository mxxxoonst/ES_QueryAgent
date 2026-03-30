"""Session lifecycle helper around state store."""

from __future__ import annotations

from es_query_agent.agent.contracts import AgentState, AgentStatus
from es_query_agent.agent.state_store_base import StateStoreProtocol


class SessionManager:
    """Load/save runtime state and validate continuation preconditions."""

    def __init__(self, store: StateStoreProtocol) -> None:
        self._store = store

    def save(self, state: AgentState) -> None:
        self._store.save(state)

    def load_for_continue(self, session_id: str) -> AgentState | None:
        state = self._store.load(session_id)
        if state is None:
            return None
        if state.status != AgentStatus.WAITING_CLARIFICATION:
            return None
        return state
