"""Agent runtime loop for phase-2 Elasticsearch query workflow."""

from __future__ import annotations

from time import perf_counter
from uuid import uuid4

from es_query_agent.agent.action_validator import ActionValidationError, ActionValidator
from es_query_agent.agent.contracts import (
    ActionType,
    AgentRunResult,
    AgentState,
    AgentStatus,
    AgentStepTrace,
    ObservationError,
    ToolObservation,
)
from es_query_agent.agent.policy.interface import AgentPolicy
from es_query_agent.agent.policy.rule_policy import RuleBasedPolicy
from es_query_agent.agent.tool_registry import ToolRegistry
from es_query_agent.agent.tools.m0_tools import M0Tools
from es_query_agent.core.config import AppSettings
from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode, ErrorDetail, MemoryState, SearchData, SearchRequest, SearchResponse


class AgentRuntime:
    """Execute policy-action-tool loop with deterministic validation and guardrails."""

    def __init__(self, settings: AppSettings, policy: AgentPolicy | None = None) -> None:
        self._settings = settings
        self._policy = policy or RuleBasedPolicy()

        self._tools = M0Tools(settings)
        self._registry = ToolRegistry()
        self._registry.register("compile_query_ir", self._tools.compile_query_ir)
        self._registry.register("load_schema", self._tools.load_schema)
        self._registry.register("validate_query_ir", self._tools.validate_query_ir)
        self._registry.register("generate_dsl", self._tools.generate_dsl)
        self._registry.register("execute_search", self._tools.execute_search)

        self._action_validator = ActionValidator(self._registry.tool_names())

    def run(self, request: SearchRequest) -> AgentRunResult:
        """Run agent loop for one request and return structured runtime result."""
        state = AgentState(
            session_id=request.session_id or str(uuid4()),
            index=request.index,
            user_goal=request.query_text,
            max_steps=6,
            depends_on_step_ids=list(request.context.depends_on),
            artifacts={"request": request, "warnings": []},
        )

        trace: list[AgentStepTrace] = []

        while state.can_continue():
            action = self._policy.decide(state)
            try:
                self._action_validator.validate(action, state)
            except ActionValidationError as exc:
                state.status = AgentStatus.FAILED
                state.final_error = ErrorDetail(
                    code=ErrorCode.INVALID_REQUEST,
                    message=f"Invalid agent action: {exc}",
                    suggestion="Check policy action schema and allowed tools.",
                )
                trace.append(
                    AgentStepTrace(
                        step_no=action.step_no,
                        action_type=action.action_type,
                        tool_name=action.tool_name,
                        ok=False,
                        detail=str(exc),
                    )
                )
                break

            if action.action_type == ActionType.ASK_CLARIFICATION:
                state.status = AgentStatus.WAITING_CLARIFICATION
                state.clarification_question = action.message
                trace.append(
                    AgentStepTrace(
                        step_no=action.step_no,
                        action_type=action.action_type,
                        ok=True,
                        detail=action.message,
                    )
                )
                break

            if action.action_type == ActionType.FINISH:
                state.status = AgentStatus.COMPLETED
                trace.append(
                    AgentStepTrace(
                        step_no=action.step_no,
                        action_type=action.action_type,
                        ok=True,
                        detail=action.message,
                    )
                )
                break

            start = perf_counter()
            observation = self._execute_tool_action(action, state)
            state.history.append(observation)
            state.current_step += 1
            elapsed_ms = int((perf_counter() - start) * 1000)
            observation.latency_ms = elapsed_ms

            trace.append(
                AgentStepTrace(
                    step_no=action.step_no,
                    action_type=action.action_type,
                    tool_name=action.tool_name,
                    ok=observation.ok,
                    detail=None if observation.ok else observation.error.message,
                )
            )

            if not observation.ok:
                state.status = AgentStatus.FAILED
                state.final_error = ErrorDetail(
                    code=ErrorCode.INVALID_REQUEST,
                    message=observation.error.message,
                    suggestion="Review tool input and schema constraints.",
                )
                break

            self._merge_artifacts(state, observation)

        return self._build_result(state, request, trace)

    def _execute_tool_action(self, action, state: AgentState) -> ToolObservation:
        """Execute one tool action and convert failures into observations."""
        payload = dict(action.tool_input)
        payload.setdefault("request", state.artifacts["request"])
        payload.setdefault("intent", state.artifacts.get("intent"))
        payload.setdefault("schema", state.artifacts.get("schema"))
        payload.setdefault("dsl", state.artifacts.get("dsl"))

        try:
            output = self._registry.execute(action.tool_name or "", payload)
            return ToolObservation(
                action_id=action.action_id,
                step_no=action.step_no,
                tool_name=action.tool_name,
                ok=True,
                output=output,
                warnings=[],
            )
        except QueryAgentError as exc:
            return ToolObservation(
                action_id=action.action_id,
                step_no=action.step_no,
                tool_name=action.tool_name,
                ok=False,
                error=ObservationError(code=exc.code, message=exc.message, retryable=False),
            )
        except Exception as exc:  # noqa: BLE001
            return ToolObservation(
                action_id=action.action_id,
                step_no=action.step_no,
                tool_name=action.tool_name,
                ok=False,
                error=ObservationError(code="TOOL_EXECUTION_ERROR", message=str(exc), retryable=False),
            )

    def _merge_artifacts(self, state: AgentState, observation: ToolObservation) -> None:
        output = observation.output or {}
        for key, value in output.items():
            state.artifacts[key] = value

        if observation.tool_name == "validate_query_ir":
            state.artifacts["validated"] = True

        warnings = state.artifacts.setdefault("warnings", [])
        warnings.extend(output.get("parser_warnings", []))
        warnings.extend(output.get("validator_warnings", []))
        warnings.extend(output.get("guardrail_warnings", []))

    def _build_result(self, state: AgentState, request: SearchRequest, trace: list[AgentStepTrace]) -> AgentRunResult:
        if state.status == AgentStatus.WAITING_CLARIFICATION:
            return AgentRunResult(
                status="clarification_required",
                clarification_question=state.clarification_question,
                trace=trace,
            )

        if state.status == AgentStatus.FAILED:
            return AgentRunResult(status="error", error=state.final_error, trace=trace)

        query_ir = state.artifacts.get("query_ir")
        dsl = state.artifacts.get("dsl")
        execution_result = state.artifacts.get("execution_result", {})
        warnings = state.artifacts.get("warnings", [])

        if query_ir is None or dsl is None:
            return AgentRunResult(
                status="error",
                error=ErrorDetail(
                    code=ErrorCode.INVALID_REQUEST,
                    message="Agent runtime finished without required artifacts.",
                    suggestion="Check runtime policy transitions and tool outputs.",
                ),
                trace=trace,
            )

        intent_summary = {
            "index": request.index,
            "language": query_ir.language,
            "query_types": query_ir.metadata.get("query_types", []),
        }

        explanation = (
            f"Agent runtime generated query for index {request.index}; "
            f"must={len(query_ir.must)}, should={len(query_ir.should)}, sorts={len(query_ir.sorts)}."
        )

        response = SearchResponse(
            intent=intent_summary,
            dsl=dsl,
            explanation=explanation,
            warnings=self._dedupe_keep_order([str(w) for w in warnings]),
            data=SearchData(
                hits=execution_result.get("hits", []),
                aggregations=execution_result.get("aggregations"),
                scroll_id=execution_result.get("scroll_id"),
            ),
            memory=MemoryState(
                session_id=request.session_id,
                step_id=request.context.step_id,
                stored=bool(request.session_id or request.context.step_id),
                store="memory" if (request.session_id or request.context.step_id) else "none",
            ),
        )
        return AgentRunResult(status="ok", response=response, trace=trace)

    def _dedupe_keep_order(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        output: list[str] = []
        for value in values:
            if value not in seen:
                seen.add(value)
                output.append(value)
        return output
