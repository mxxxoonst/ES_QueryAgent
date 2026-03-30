"""Agent runtime loop for Elasticsearch query workflow."""

from __future__ import annotations

from time import perf_counter
from uuid import uuid4

from es_query_agent.agent.action_validator import ActionValidationError, ActionValidator
from es_query_agent.agent.clarification_policy import ClarificationLimitError, ClarificationPolicy
from es_query_agent.agent.contracts import (
    ActionType,
    AgentRunResult,
    AgentState,
    AgentStatus,
    AgentStepTrace,
    ObservationError,
    ToolObservation,
)
from es_query_agent.agent.cost_guardrails import CostBudget, CostLimitError, CostTracker
from es_query_agent.agent.events import EventType, TraceEvent
from es_query_agent.agent.logging import get_agent_logger, log_event
from es_query_agent.agent.metrics import build_run_metrics
from es_query_agent.agent.policy.interface import AgentPolicy
from es_query_agent.agent.policy.rule_policy import RuleBasedPolicy
from es_query_agent.agent.session_manager import SessionManager
from es_query_agent.agent.state_store_base import StateStoreProtocol
from es_query_agent.agent.state_store_factory import build_state_store
from es_query_agent.agent.tool_contract_validator import ToolContractError, ToolContractValidator
from es_query_agent.agent.tool_registry import ToolRegistry
from es_query_agent.agent.tools.m0_tools import M0Tools
from es_query_agent.agent.tracing import InMemoryTracer
from es_query_agent.agent.runtime_limits import RuntimeLimitError, RuntimeLimiter, RuntimeLimits
from es_query_agent.core.config import AppSettings
from es_query_agent.core.errors import QueryAgentError
from es_query_agent.models.contract import ErrorCode, ErrorDetail, MemoryState, SearchData, SearchRequest, SearchResponse


class AgentRuntime:
    """Execute policy-action-tool loop with deterministic validation and guardrails."""

    def __init__(
        self,
        settings: AppSettings,
        policy: AgentPolicy | None = None,
        *,
        state_store: StateStoreProtocol | None = None,
        session_manager: SessionManager | None = None,
        tracer: InMemoryTracer | None = None,
    ) -> None:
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
        self._tool_contract_validator = ToolContractValidator()

        resolved_state_store = state_store or build_state_store(settings)
        self._session_manager = session_manager or SessionManager(resolved_state_store)
        self._tracer = tracer or InMemoryTracer()
        self._logger = get_agent_logger()

        self._runtime_limits = RuntimeLimits(
            max_steps=settings.agent_max_steps,
            max_tool_calls=settings.agent_max_tool_calls,
            max_runtime_ms=settings.agent_max_runtime_ms,
        )
        self._clarification_policy = ClarificationPolicy(max_turns=settings.agent_max_clarification_turns)
        self._cost_budget = CostBudget(
            max_llm_calls=settings.agent_max_llm_calls,
            max_total_tokens=settings.agent_max_total_tokens,
        )

    def run(self, request: SearchRequest) -> AgentRunResult:
        """Run agent loop for one request and return structured runtime result."""
        state = AgentState(
            session_id=request.session_id or str(uuid4()),
            index=request.index,
            user_goal=request.query_text,
            max_steps=self._runtime_limits.max_steps,
            depends_on_step_ids=list(request.context.depends_on),
            artifacts={"request": request, "warnings": []},
        )
        run_id = str(uuid4())
        return self._run_loop(state, run_id)

    def continue_run(self, *, session_id: str, user_answer: str) -> AgentRunResult:
        """Continue a clarification-paused session with user-provided answer."""
        state = self._session_manager.load_for_continue(session_id)
        if state is None:
            return AgentRunResult(
                run_id=str(uuid4()),
                session_id=session_id,
                status="error",
                error=ErrorDetail(
                    code=ErrorCode.INVALID_REQUEST,
                    message=f"Session '{session_id}' is missing or not waiting for clarification.",
                    suggestion="Start a new /agent/_search call or use a valid pending session_id.",
                ),
                trace=[],
                metrics={},
            )

        previous_request = state.artifacts.get("request")
        if not isinstance(previous_request, SearchRequest):
            return AgentRunResult(
                run_id=str(uuid4()),
                session_id=session_id,
                status="error",
                error=ErrorDetail(
                    code=ErrorCode.INVALID_REQUEST,
                    message="Stored session state is missing request context.",
                    suggestion="Restart with a new /agent/_search request.",
                ),
                trace=[],
                metrics={},
            )

        updated_request = previous_request.model_copy(deep=True)
        updated_request.query_text = user_answer

        state.user_goal = user_answer
        state.status = AgentStatus.RUNNING
        state.clarification_question = None
        state.max_steps = self._runtime_limits.max_steps
        state.artifacts["request"] = updated_request
        state.artifacts["warnings"] = []
        for key in ["intent", "query_ir", "schema", "validated", "dsl", "execution_result"]:
            state.artifacts.pop(key, None)

        run_id = str(uuid4())
        return self._run_loop(state, run_id)

    def _run_loop(self, state: AgentState, run_id: str) -> AgentRunResult:
        trace: list[AgentStepTrace] = []
        limiter = RuntimeLimiter(self._runtime_limits)
        cost_tracker = CostTracker(self._cost_budget)

        self._emit(run_id, state, event_type=EventType.RUN_STARTED, message="runtime loop started")
        log_event(self._logger, "run_started", run_id=run_id, session_id=state.session_id)

        while state.can_continue():
            try:
                limiter.assert_runtime_budget()
            except RuntimeLimitError as exc:
                state.status = AgentStatus.FAILED
                state.final_error = ErrorDetail(
                    code=ErrorCode.INVALID_REQUEST,
                    message=str(exc),
                    suggestion="Reduce query complexity or increase runtime limits.",
                )
                break

            try:
                action = self._policy.decide(state)
                token_usage = getattr(self._policy, "last_token_usage", None)
                if token_usage is not None:
                    cost_tracker.record_model_call(token_usage)
            except (ValueError, CostLimitError) as exc:
                state.status = AgentStatus.FAILED
                state.final_error = ErrorDetail(
                    code=ErrorCode.INVALID_REQUEST,
                    message=f"Policy decision failed: {exc}",
                    suggestion="Check policy output format and budget limits.",
                )
                break

            self._emit(
                run_id,
                state,
                event_type=EventType.ACTION_DECIDED,
                step_no=action.step_no,
                action_type=action.action_type,
                tool_name=action.tool_name,
                message=action.reason,
            )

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
                try:
                    state.clarification_turns = self._clarification_policy.consume_turn(state.clarification_turns)
                except ClarificationLimitError as exc:
                    state.status = AgentStatus.FAILED
                    state.final_error = ErrorDetail(
                        code=ErrorCode.INVALID_REQUEST,
                        message=str(exc),
                        suggestion="Provide more specific constraints in the original query.",
                    )
                    break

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
                self._session_manager.save(state)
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
                self._session_manager.save(state)
                break

            start = perf_counter()
            try:
                limiter.register_tool_call()
            except RuntimeLimitError as exc:
                state.status = AgentStatus.FAILED
                state.final_error = ErrorDetail(
                    code=ErrorCode.INVALID_REQUEST,
                    message=str(exc),
                    suggestion="Reduce iteration complexity or increase max tool calls.",
                )
                break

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

            self._emit(
                run_id,
                state,
                event_type=EventType.TOOL_EXECUTED,
                step_no=action.step_no,
                action_type=action.action_type,
                tool_name=action.tool_name,
                ok=observation.ok,
                latency_ms=elapsed_ms,
                error_code=None if observation.ok else observation.error.code,
                message=None if observation.ok else observation.error.message,
            )

            if not observation.ok:
                state.status = AgentStatus.FAILED
                state.final_error = ErrorDetail(
                    code=ErrorCode.INVALID_REQUEST,
                    message=observation.error.message,
                    suggestion="Review tool input and schema constraints.",
                )
                self._session_manager.save(state)
                break

            self._merge_artifacts(state, observation)

        self._session_manager.save(state)

        metrics = build_run_metrics(
            trace=trace,
            status=state.status,
            total_latency_ms=limiter.elapsed_ms(),
            tool_calls=limiter.tool_calls,
            llm_calls=cost_tracker.llm_calls,
            token_usage_total=cost_tracker.total_tokens,
        ).model_dump(mode="json")

        result = self._build_result(state, run_id, trace, metrics)
        log_event(
            self._logger,
            "run_finished",
            run_id=run_id,
            session_id=state.session_id,
            status=result.status,
            tool_calls=metrics.get("tool_calls"),
            llm_calls=metrics.get("llm_calls"),
            token_usage_total=metrics.get("token_usage_total"),
        )
        return result

    def _execute_tool_action(self, action, state: AgentState) -> ToolObservation:
        """Execute one tool action and convert failures into observations."""
        payload = dict(action.tool_input)
        payload.setdefault("request", state.artifacts.get("request"))
        payload.setdefault("intent", state.artifacts.get("intent"))
        payload.setdefault("schema", state.artifacts.get("schema"))
        payload.setdefault("dsl", state.artifacts.get("dsl"))

        try:
            self._tool_contract_validator.validate_input(action.tool_name or "", payload)
            output = self._registry.execute(action.tool_name or "", payload)
            self._tool_contract_validator.validate_output(action.tool_name or "", output)
            return ToolObservation(
                action_id=action.action_id,
                step_no=action.step_no,
                tool_name=action.tool_name,
                ok=True,
                output=output,
                warnings=[],
            )
        except ToolContractError as exc:
            return ToolObservation(
                action_id=action.action_id,
                step_no=action.step_no,
                tool_name=action.tool_name,
                ok=False,
                error=ObservationError(code="TOOL_CONTRACT_ERROR", message=str(exc), retryable=False),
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

    def _build_result(
        self,
        state: AgentState,
        run_id: str,
        trace: list[AgentStepTrace],
        metrics: dict,
    ) -> AgentRunResult:
        request = state.artifacts.get("request")
        session_id = state.session_id

        if state.status == AgentStatus.WAITING_CLARIFICATION:
            return AgentRunResult(
                run_id=run_id,
                session_id=session_id,
                status="clarification_required",
                clarification_question=state.clarification_question,
                trace=trace,
                metrics=metrics,
            )

        if state.status == AgentStatus.FAILED:
            return AgentRunResult(
                run_id=run_id,
                session_id=session_id,
                status="error",
                error=state.final_error,
                trace=trace,
                metrics=metrics,
            )

        query_ir = state.artifacts.get("query_ir")
        dsl = state.artifacts.get("dsl")
        execution_result = state.artifacts.get("execution_result", {})
        warnings = state.artifacts.get("warnings", [])

        if query_ir is None or dsl is None or not isinstance(request, SearchRequest):
            return AgentRunResult(
                run_id=run_id,
                session_id=session_id,
                status="error",
                error=ErrorDetail(
                    code=ErrorCode.INVALID_REQUEST,
                    message="Agent runtime finished without required artifacts.",
                    suggestion="Check runtime policy transitions and tool outputs.",
                ),
                trace=trace,
                metrics=metrics,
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
        return AgentRunResult(
            run_id=run_id,
            session_id=session_id,
            status="ok",
            response=response,
            trace=trace,
            metrics=metrics,
        )

    def _emit(
        self,
        run_id: str,
        state: AgentState,
        *,
        event_type: EventType,
        step_no: int = 0,
        action_type: ActionType | None = None,
        tool_name: str | None = None,
        ok: bool = True,
        latency_ms: int | None = None,
        error_code: str | None = None,
        message: str | None = None,
    ) -> None:
        self._tracer.emit(
            TraceEvent(
                run_id=run_id,
                session_id=state.session_id,
                step_no=step_no,
                event_type=event_type,
                action_type=action_type,
                tool_name=tool_name,
                ok=ok,
                latency_ms=latency_ms,
                error_code=error_code,
                message=message,
            )
        )

    def _dedupe_keep_order(self, values: list[str]) -> list[str]:
        seen: set[str] = set()
        output: list[str] = []
        for value in values:
            if value not in seen:
                seen.add(value)
                output.append(value)
        return output
