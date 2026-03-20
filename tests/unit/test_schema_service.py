"""结构定义加载、提供器抽象与字段能力的单元测试。"""

from es_query_agent.core.config import AppSettings
from es_query_agent.models.schema import IndexSchema
from es_query_agent.services.schema_provider import MappingProvider
from es_query_agent.services.schema_service import SchemaService


class StaticMappingProvider(MappingProvider):
    """用于 SchemaService 测试的内存版 Provider。"""

    def __init__(self, payload: dict) -> None:
        self._payload = payload

    def get_mapping(self, index: str) -> dict:  # noqa: ARG002
        return self._payload


def test_schema_service_loads_mock_mapping() -> None:
    """架构服务应能从本地示例加载并扁平化用户 mapping。"""
    service = SchemaService(AppSettings(use_mock_mapping=True, mock_mapping_dir="examples/schema"))

    schema = service.load_index_schema("user")

    assert schema.has_field("status")
    assert schema.field_type("status") == "keyword"
    assert schema.has_field("name.keyword")
    assert schema.field_type("created_at") == "date"


def test_schema_service_uses_provider_abstraction() -> None:
    """注入 mapping provider 后应可工作且不与 ES 强耦合。"""
    provider_payload = {
        "mappings": {
            "properties": {
                "user_age": {"type": "integer"},
                "name": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
            }
        }
    }
    service = SchemaService(
        AppSettings(use_mock_mapping=True, mock_mapping_dir="examples/schema"),
        provider=StaticMappingProvider(provider_payload),
    )

    schema = service.load_index_schema("user")

    assert schema.field_type("user_age") == "integer"
    assert schema.field_type("name.keyword") == "keyword"


def test_schema_capabilities_and_suggestion() -> None:
    """架构模型应提供简化字段能力判断与拼写建议能力。"""
    schema = IndexSchema(index="user", field_types={"user_age": "integer", "name": "text", "name.keyword": "keyword"})

    assert schema.capabilities("user_age") == {"term": True, "match": False, "range": True, "sort": True}
    assert schema.capabilities("name") == {"term": False, "match": True, "range": False, "sort": False}
    assert schema.suggest_field("user_agee") == "user_age"
