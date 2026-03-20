"""自然语言意图抽取与查询规划占位模块。"""

from es_query_agent.models.query import SearchRequest


class QueryPlanner:
    """根据自然语言输入构建内部查询计划。

    后续实现将接入基于大模型的规划能力。
    """

    def plan(self, request: SearchRequest) -> dict:
        """返回可供下游模块消费的占位计划。"""
        return {
            "index": request.index,
            "intent": "search",
            "raw_query_text": request.query_text,
        }
