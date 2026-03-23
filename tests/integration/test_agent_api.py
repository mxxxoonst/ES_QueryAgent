"""Agent runtime API integration tests."""

from fastapi.testclient import TestClient

from es_query_agent.main import app


client = TestClient(app)


def test_agent_search_disabled_by_default() -> None:
    response = client.post(
        "/agent/_search",
        json={
            "index": "user",
            "query_text": "status=active",
        },
    )

    payload = response.json()
    assert response.status_code == 404
    assert payload["status"] == "error"
    assert payload["error"]["code"] == "UNSUPPORTED_OPERATION"


def test_agent_search_enabled_returns_ok(monkeypatch) -> None:
    monkeypatch.setenv("ENABLE_AGENT_RUNTIME", "true")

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
    assert "trace" in payload
