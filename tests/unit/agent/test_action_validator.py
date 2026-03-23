"""Action validator tests for phase-2 runtime."""

import pytest

from es_query_agent.agent.action_validator import ActionValidationError, ActionValidator
from es_query_agent.agent.contracts import ActionType, AgentAction, AgentState


def test_action_validator_rejects_step_mismatch() -> None:
    validator = ActionValidator({"compile_query_ir"})
    state = AgentState(session_id="s1", index="user", user_goal="goal", current_step=1)
    action = AgentAction(step_no=1, action_type=ActionType.TOOL_CALL, tool_name="compile_query_ir")

    with pytest.raises(ActionValidationError):
        validator.validate(action, state)


def test_action_validator_rejects_unallowed_tool() -> None:
    validator = ActionValidator({"compile_query_ir"})
    state = AgentState(session_id="s1", index="user", user_goal="goal", current_step=0)
    action = AgentAction(step_no=1, action_type=ActionType.TOOL_CALL, tool_name="execute_search")

    with pytest.raises(ActionValidationError):
        validator.validate(action, state)
