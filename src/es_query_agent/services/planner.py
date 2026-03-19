"""Placeholder for natural language intent extraction and query planning."""

from es_query_agent.models.query import SearchRequest


class QueryPlanner:
    """Build an internal query plan from natural language input.

    Future implementation will orchestrate LLM-based planning.
    """

    def plan(self, request: SearchRequest) -> dict:
        """Return a stub plan that can be consumed by downstream modules."""
        return {
            "index": request.index,
            "intent": "search",
            "raw_query_text": request.query_text,
        }
