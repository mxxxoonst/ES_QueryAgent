"""Dependency providers for FastAPI routes."""

from es_query_agent.core.config import load_settings
from es_query_agent.services.query_service import QueryService


def get_query_service() -> QueryService:
    """Build query service via centralized settings loading."""
    return QueryService(load_settings())
