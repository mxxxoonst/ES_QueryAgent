"""In-memory tool registry for agent runtime dispatch."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

ToolFunc = Callable[[dict[str, Any]], dict[str, Any]]


class ToolRegistry:
    """Register and execute named tools with deterministic dispatch."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolFunc] = {}

    def register(self, name: str, func: ToolFunc) -> None:
        self._tools[name] = func

    def has_tool(self, name: str) -> bool:
        return name in self._tools

    def tool_names(self) -> set[str]:
        return set(self._tools.keys())

    def execute(self, name: str, payload: dict[str, Any]) -> dict[str, Any]:
        if name not in self._tools:
            raise KeyError(f"tool not registered: {name}")
        return self._tools[name](payload)
