"""Pluggable LLM policy scaffold with strict parse + retry."""

from __future__ import annotations

from es_query_agent.agent.contracts import ActionType, AgentAction, AgentState
from es_query_agent.agent.policy.prompt_contract import PolicyInput, PolicyOutput
from es_query_agent.agent.policy.providers.base import PolicyProvider, PolicyRawResponse
from es_query_agent.agent.policy.response_parser import PolicyParseError, PolicyResponseParser
from es_query_agent.agent.policy.retry_strategy import PolicyRetryStrategy
from es_query_agent.agent.policy.rule_policy import RuleBasedPolicy


class MockLLMProvider(PolicyProvider):
    """Mock provider that deterministically mirrors rule policy behavior."""

    def __init__(self) -> None:
        self._fallback = RuleBasedPolicy()

    def generate(self, payload: PolicyInput) -> PolicyRawResponse:
        state = AgentState(
            session_id=payload.session_id,
            index=str(payload.artifacts.get("index", "")),
            user_goal=payload.user_goal,
            current_step=max(payload.step_no - 1, 0),
            artifacts=payload.artifacts,
        )
        action = self._fallback.decide(state)
        output = PolicyOutput(
            action_type=action.action_type,
            tool_name=action.tool_name,
            tool_input=action.tool_input,
            message=action.message,
            reason=action.reason,
            confidence=0.5,
        )
        return PolicyRawResponse(text=output.model_dump_json(), provider="mock", token_usage=0)


class LLMPolicy:
    """Convert raw provider output into runtime action contract."""

    def __init__(
        self,
        provider: PolicyProvider,
        allowed_tools: set[str],
        *,
        parser: PolicyResponseParser | None = None,
        retry_strategy: PolicyRetryStrategy | None = None,
    ) -> None:
        self._provider = provider
        self._allowed_tools = allowed_tools
        self._parser = parser or PolicyResponseParser()
        self._retry_strategy = retry_strategy or PolicyRetryStrategy(max_retries=2)

        self._last_token_usage: int | None = None
        self._llm_calls = 0

    @property
    def last_token_usage(self) -> int | None:
        return self._last_token_usage

    @property
    def llm_calls(self) -> int:
        return self._llm_calls

    def decide(self, state: AgentState) -> AgentAction:
        payload = PolicyInput(
            session_id=state.session_id,
            step_no=state.current_step + 1,
            user_goal=state.user_goal,
            allowed_tools=sorted(self._allowed_tools),
            artifacts={**state.artifacts, "index": state.index},
        )

        parsed = self._generate_with_retry(payload)

        action_type = ActionType(parsed.action_type)
        return AgentAction(
            step_no=state.current_step + 1,
            action_type=action_type,
            tool_name=parsed.tool_name,
            tool_input=parsed.tool_input,
            message=parsed.message,
            reason=parsed.reason,
        )

    def _generate_with_retry(self, payload: PolicyInput) -> PolicyOutput:
        current_payload = payload.model_copy(deep=True)

        for attempt in range(0, 3):
            try:
                raw = self._provider.generate(current_payload)
                self._llm_calls += 1
                self._last_token_usage = raw.token_usage
                return self._parser.parse(raw.text)
            except (PolicyParseError, ValueError) as exc:
                decision = self._retry_strategy.decide(attempt, exc)
                if not decision.should_retry:
                    raise
                if decision.next_prompt_patch:
                    current_payload.user_goal = f"{payload.user_goal}\n\n[FORMAT_RULE]{decision.next_prompt_patch}"

        raise PolicyParseError("policy generation exhausted retries")
