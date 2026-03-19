"""Integration tests for /_search contract and validation behavior."""

from fastapi.testclient import TestClient

from es_query_agent.main import app


client = TestClient(app)


def test_search_valid_request() -> None:
    """Should accept valid request and return contract-shaped response."""
    response = client.request(
        "GET",
        "/_search",
        json={
            "session_id": "s-1",
            "index": "user",
            "query_text": "status=active and age>=18 sort by created_at desc",
            "options": {
                "size": 20,
                "timeout_ms": 5000,
                "allow_scroll": False,
                "scroll_ttl": None,
            },
            "context": {
                "step_id": "step-1",
                "depends_on": [],
            },
        },
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["status"] == "ok"
    assert "request_id" in payload
    assert payload["intent"]["index"] == "user"
    assert "dsl" in payload
    assert "explanation" in payload
    assert "warnings" in payload
    assert "hits" in payload["data"]
    assert "aggregations" in payload["data"]
    assert "scroll_id" in payload["data"]
    assert "memory" in payload
    assert payload["error"] is None


def test_search_missing_index() -> None:
    """Should return INVALID_REQUEST when index is missing."""
    response = client.request(
        "GET",
        "/_search",
        json={
            "query_text": "status=active",
            "options": {"size": 20, "timeout_ms": 5000, "allow_scroll": False, "scroll_ttl": None},
            "context": {"step_id": None, "depends_on": []},
        },
    )

    payload = response.json()
    assert response.status_code == 422
    assert payload["status"] == "error"
    assert payload["error"]["code"] == "INVALID_REQUEST"


def test_search_missing_query_text() -> None:
    """Should return INVALID_REQUEST when query_text is missing."""
    response = client.request(
        "GET",
        "/_search",
        json={
            "index": "user",
            "options": {"size": 20, "timeout_ms": 5000, "allow_scroll": False, "scroll_ttl": None},
            "context": {"step_id": None, "depends_on": []},
        },
    )

    payload = response.json()
    assert response.status_code == 422
    assert payload["status"] == "error"
    assert payload["error"]["code"] == "INVALID_REQUEST"


def test_search_invalid_options() -> None:
    """Should return INVALID_REQUEST when options violate constraints."""
    response = client.request(
        "GET",
        "/_search",
        json={
            "index": "user",
            "query_text": "status=active",
            "options": {
                "size": 0,
                "timeout_ms": 10,
                "allow_scroll": True,
                "scroll_ttl": "1m",
            },
            "context": {"step_id": None, "depends_on": []},
        },
    )

    payload = response.json()
    assert response.status_code == 422
    assert payload["status"] == "error"
    assert payload["error"]["code"] == "INVALID_REQUEST"


def test_search_write_operation_rejected_with_contract_error() -> None:
    """Write-operation keyword should be rejected by guardrails."""
    response = client.request(
        "GET",
        "/_search",
        json={
            "index": "user",
            "query_text": "delete documents where status=active",
        },
    )

    payload = response.json()
    assert response.status_code == 400
    assert payload["status"] == "error"
    assert payload["error"]["code"] == "UNSUPPORTED_OPERATION"
    assert "delete" in payload["error"]["message"]


def test_search_defaults_size_timeout_effective() -> None:
    """Default size/timeout should apply when options are omitted."""
    response = client.request(
        "GET",
        "/_search",
        json={
            "index": "user",
            "query_text": "status=active",
        },
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["dsl"]["size"] == 20
    assert payload["dsl"]["timeout"] == "5s"


def test_search_wildcard_heavy_query_marked() -> None:
    """Wildcard-heavy query should be marked by warning list."""
    response = client.request(
        "GET",
        "/_search",
        json={
            "index": "user",
            "query_text": "name=*a*b*",
        },
    )

    payload = response.json()
    assert response.status_code == 200
    assert any("wildcard-heavy" in warning for warning in payload["warnings"])
