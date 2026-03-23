"""Phase-1 agent contract model tests."""

import pytest
from pydantic import ValidationError

from es_query_agent.agent.contracts import (
    ActionType,
    AgentAction,
    AgentState,
    AgentStatus,
    ObservationError,
    ToolObservation,
)


def test_agent_action_tool_call_requires_tool_name() -> None:
    """tool_call action should enforce tool_name."""
    with pytest.raises(ValidationError):
        AgentAction(step_no=1, action_type=ActionType.TOOL_CALL)


def test_agent_action_clarification_requires_message() -> None:
    """ask_clarification action should enforce message."""
    with pytest.raises(ValidationError):
        AgentAction(step_no=1, action_type=ActionType.ASK_CLARIFICATION)


def test_tool_observation_error_consistency() -> None:
    """Observation ok/error relation should be validated."""
    with pytest.raises(ValidationError):
        ToolObservation(action_id="a1", step_no=1, ok=False)

    observation = ToolObservation(
        action_id="a1",
        step_no=1,
        ok=False,
        error=ObservationError(code="UNKNOWN_FIELD", message="unknown field"),
    )
    assert observation.error is not None


def test_agent_state_can_continue() -> None:
    """State continuation should respect status and max steps."""
    state = AgentState(session_id="s1", index="user", user_goal="find active users", current_step=0, max_steps=2)
    assert state.can_continue() is True

    state.current_step = 2
    assert state.can_continue() is False

    state.status = AgentStatus.COMPLETED
    assert state.can_continue() is False
