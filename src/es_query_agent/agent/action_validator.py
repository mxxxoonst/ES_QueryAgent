"""Action-level deterministic validation before tool execution."""

from __future__ import annotations

from es_query_agent.agent.contracts import ActionType, AgentAction, AgentState


class ActionValidationError(ValueError):
    """Raised when policy action violates runtime constraints."""


class ActionValidator:
    """Validate action step ordering and allowed tool access."""

    def __init__(self, allowed_tools: set[str]) -> None:
        self._allowed_tools = allowed_tools

    def validate(self, action: AgentAction, state: AgentState) -> None:
        expected_step = state.current_step + 1
        if action.step_no != expected_step:
            raise ActionValidationError(f"step_no must be {expected_step}, got {action.step_no}")

        if action.action_type == ActionType.TOOL_CALL:
            if not action.tool_name:
                raise ActionValidationError("tool_name is required for tool_call")
            if action.tool_name not in self._allowed_tools:
                raise ActionValidationError(f"tool '{action.tool_name}' is not in allowed tools")
