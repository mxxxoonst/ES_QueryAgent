"""Tool registry tests for phase-2 runtime."""

import pytest

from es_query_agent.agent.tool_registry import ToolRegistry


def test_tool_registry_register_and_execute() -> None:
    registry = ToolRegistry()
    registry.register("echo", lambda payload: {"echo": payload["value"]})

    output = registry.execute("echo", {"value": 42})

    assert output["echo"] == 42


def test_tool_registry_raises_for_missing_tool() -> None:
    registry = ToolRegistry()
    with pytest.raises(KeyError):
        registry.execute("missing", {})
