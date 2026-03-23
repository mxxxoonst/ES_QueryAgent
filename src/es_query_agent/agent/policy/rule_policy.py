"""Deterministic baseline policy for phase-2 runtime loop validation."""

from __future__ import annotations

from es_query_agent.agent.contracts import ActionType, AgentAction, AgentState
from es_query_agent.query_ir.models import QueryIR


class RuleBasedPolicy:
    """Simple finite-state policy that exercises the runtime tool loop."""

    def decide(self, state: AgentState) -> AgentAction:
        step_no = state.current_step + 1
        artifacts = state.artifacts

        if "query_ir" not in artifacts:
            return AgentAction(
                step_no=step_no,
                action_type=ActionType.TOOL_CALL,
                tool_name="compile_query_ir",
                reason="compile natural language into constrained query semantics",
            )

        query_ir = artifacts["query_ir"]
        if isinstance(query_ir, QueryIR) and query_ir.needs_clarification:
            return AgentAction(
                step_no=step_no,
                action_type=ActionType.ASK_CLARIFICATION,
                message=query_ir.clarification_question
                or "请补充查询条件，以便安全生成 Elasticsearch DSL。",
                reason="ambiguous query requires clarification",
            )

        if "schema" not in artifacts:
            return AgentAction(
                step_no=step_no,
                action_type=ActionType.TOOL_CALL,
                tool_name="load_schema",
                tool_input={"index": state.index},
                reason="load index schema for deterministic validation",
            )

        if not artifacts.get("validated", False):
            return AgentAction(
                step_no=step_no,
                action_type=ActionType.TOOL_CALL,
                tool_name="validate_query_ir",
                reason="validate parsed semantics against schema and safety rules",
            )

        if "dsl" not in artifacts:
            return AgentAction(
                step_no=step_no,
                action_type=ActionType.TOOL_CALL,
                tool_name="generate_dsl",
                reason="compile validated semantics into deterministic DSL",
            )

        if "execution_result" not in artifacts:
            return AgentAction(
                step_no=step_no,
                action_type=ActionType.TOOL_CALL,
                tool_name="execute_search",
                reason="execute read-only search via adapter",
            )

        return AgentAction(
            step_no=step_no,
            action_type=ActionType.FINISH,
            message="agent loop completed",
            reason="required artifacts are ready",
        )
