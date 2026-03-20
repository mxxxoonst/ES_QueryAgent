"""检索适配器执行模式单元测试。"""

from es_query_agent.core.config import AppSettings
from es_query_agent.services.es_adapter import ElasticsearchAdapter


def test_es_adapter_returns_mock_payload_in_mock_mode() -> None:
    """执行模式为 mock 时适配器不应访问网络。"""
    adapter = ElasticsearchAdapter(AppSettings(es_execution_mode="mock"))

    payload = adapter.execute(
        index="user",
        dsl={"query": {"match_all": {}}},
        allow_scroll=True,
        scroll_ttl="1m",
    )

    assert payload["mode"] == "mock"
    assert payload["index"] == "user"
    assert payload["hits"] == []
    assert payload["scroll_id"] == "mock-scroll-id"
