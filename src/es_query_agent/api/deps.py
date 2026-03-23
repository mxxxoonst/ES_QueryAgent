"""路由依赖提供器。"""

from es_query_agent.agent.runtime import AgentRuntime
from es_query_agent.core.config import load_settings
from es_query_agent.services.query_service import QueryService


def get_query_service() -> QueryService:
    """通过统一配置加载并构建查询服务。"""
    return QueryService(load_settings())


def get_agent_runtime() -> AgentRuntime:
    """通过统一配置加载并构建 agent runtime。"""
    return AgentRuntime(load_settings())
