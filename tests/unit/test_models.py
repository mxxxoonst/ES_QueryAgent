"""请求/响应契约模型单元测试。"""

from es_query_agent.models.contract import SearchRequest


def test_search_request_defaults() -> None:
    """查询请求模型应应用嵌套配置项的默认值。"""
    model = SearchRequest(index="user", query_text="status=active")

    assert model.session_id is None
    assert model.options.size == 20
    assert model.options.timeout_ms == 5000
    assert model.options.allow_scroll is False
    assert model.options.scroll_ttl is None
    assert model.context.step_id is None
    assert model.context.depends_on == []
