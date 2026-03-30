"""Agent continuation API integration tests."""

from fastapi.testclient import TestClient

from es_query_agent.main import app


client = TestClient(app)


def test_agent_continue_clarification_flow(monkeypatch) -> None:
    monkeypatch.setenv("ENABLE_AGENT_RUNTIME", "true")

    first = client.post(
        "/agent/_search",
        json={
            "index": "user",
            "query_text": "帮我查一下",
        },
    )
    first_payload = first.json()
    assert first.status_code == 200
    assert first_payload["status"] == "clarification_required"
    session_id = first_payload["session_id"]

    second = client.post(
        "/agent/_continue",
        json={
            "session_id": session_id,
            "user_answer": "status=active and age>=18 sort by created_at desc",
        },
    )
    second_payload = second.json()
    assert second.status_code == 200
    assert second_payload["status"] == "ok"
    assert second_payload["response"]["status"] == "ok"


def test_agent_continue_invalid_session(monkeypatch) -> None:
    monkeypatch.setenv("ENABLE_AGENT_RUNTIME", "true")

    response = client.post(
        "/agent/_continue",
        json={
            "session_id": "missing-session",
            "user_answer": "status=active",
        },
    )
    payload = response.json()
    assert response.status_code == 200
    assert payload["status"] == "error"
