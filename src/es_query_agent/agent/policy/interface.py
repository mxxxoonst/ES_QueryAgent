"""Policy interface for agent runtime action decision."""

from __future__ import annotations

from typing import Protocol

from es_query_agent.agent.contracts import AgentAction, AgentState


class AgentPolicy(Protocol):
    """Decide next action based on current runtime state."""

    def decide(self, state: AgentState) -> AgentAction:
        """Return the next action for the runtime to validate and execute."""
