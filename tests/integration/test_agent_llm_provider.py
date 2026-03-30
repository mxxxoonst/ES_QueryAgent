"""Agent runtime integration with llm_mock policy provider."""

from fastapi.testclient import TestClient

from es_query_agent.main import app


client = TestClient(app)


def test_agent_search_with_llm_mock_provider(monkeypatch) -> None:
    monkeypatch.setenv("ENABLE_AGENT_RUNTIME", "true")
    monkeypatch.setenv("AGENT_POLICY_PROVIDER", "llm_mock")

    response = client.post(
        "/agent/_search",
        json={
            "index": "user",
            "query_text": "status=active and age>=18 sort by created_at desc",
        },
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["status"] == "ok"
    assert payload["response"]["status"] == "ok"
    assert payload["metrics"]["llm_calls"] >= 1
