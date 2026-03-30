"""Abstract state store protocol for runtime session persistence."""

from __future__ import annotations

from typing import Protocol

from es_query_agent.agent.contracts import AgentState


class StateStoreProtocol(Protocol):
    """Persistence interface for runtime session state."""

    def save(self, state: AgentState) -> None:
        ...

    def load(self, session_id: str) -> AgentState | None:
        ...

    def delete(self, session_id: str) -> None:
        ...
