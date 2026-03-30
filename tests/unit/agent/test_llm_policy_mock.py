"""LLM policy scaffold tests."""

from es_query_agent.agent.contracts import ActionType, AgentState
from es_query_agent.agent.policy.llm_policy import LLMPolicy, MockLLMProvider
from es_query_agent.query_ir.models import QueryIR


ALLOWED_TOOLS = {"compile_query_ir", "load_schema", "validate_query_ir", "generate_dsl", "execute_search"}


def test_llm_policy_mock_returns_tool_call_action() -> None:
    policy = LLMPolicy(MockLLMProvider(), allowed_tools=ALLOWED_TOOLS)
    state = AgentState(session_id="s1", index="user", user_goal="status=active", artifacts={})

    action = policy.decide(state)

    assert action.action_type == ActionType.TOOL_CALL
    assert action.tool_name == "compile_query_ir"


def test_llm_policy_mock_returns_clarification_action() -> None:
    policy = LLMPolicy(MockLLMProvider(), allowed_tools=ALLOWED_TOOLS)
    state = AgentState(
        session_id="s1",
        index="user",
        user_goal="帮我查一下",
        artifacts={
            "query_ir": QueryIR(
                index="user",
                query_text="帮我查一下",
                needs_clarification=True,
                clarification_question="请补充筛选条件",
            )
        },
    )

    action = policy.decide(state)

    assert action.action_type == ActionType.ASK_CLARIFICATION
    assert action.message == "请补充筛选条件"
