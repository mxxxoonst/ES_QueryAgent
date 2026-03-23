"""Agent runtime loop tests."""

from es_query_agent.agent.runtime import AgentRuntime
from es_query_agent.core.config import AppSettings
from es_query_agent.models.contract import SearchRequest


def test_runtime_happy_path_returns_ok() -> None:
    runtime = AgentRuntime(AppSettings(use_mock_mapping=True, es_execution_mode="mock"))
    request = SearchRequest(index="user", query_text="status=active")

    result = runtime.run(request)

    assert result.status == "ok"
    assert result.response is not None
    assert "query" in result.response.dsl
    assert len(result.trace) >= 2


def test_runtime_returns_clarification_required_for_ambiguous_query() -> None:
    runtime = AgentRuntime(AppSettings(use_mock_mapping=True, es_execution_mode="mock"))
    request = SearchRequest(index="user", query_text="帮我查一下")

    result = runtime.run(request)

    assert result.status == "clarification_required"
    assert result.clarification_question is not None
    assert result.response is None
