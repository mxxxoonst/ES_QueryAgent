"""Policy retry strategy tests."""

from es_query_agent.agent.policy.retry_strategy import PolicyRetryStrategy


def test_retry_strategy_allows_retry_before_limit() -> None:
    strategy = PolicyRetryStrategy(max_retries=2)
    decision = strategy.decide(0, ValueError("bad format"))
    assert decision.should_retry is True
    assert decision.next_prompt_patch is not None


def test_retry_strategy_stops_at_limit() -> None:
    strategy = PolicyRetryStrategy(max_retries=2)
    decision = strategy.decide(2, ValueError("bad format"))
    assert decision.should_retry is False
