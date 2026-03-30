"""Runtime limit guards for agent loop execution."""

from __future__ import annotations

from time import perf_counter

from pydantic import BaseModel, Field


class RuntimeLimits(BaseModel):
    """Hard execution limits for one runtime run."""

    max_steps: int = Field(default=6, ge=1, le=50)
    max_tool_calls: int = Field(default=10, ge=1, le=200)
    max_runtime_ms: int = Field(default=20000, ge=100, le=600000)


class RuntimeLimitError(RuntimeError):
    """Raised when runtime execution exceeds hard limits."""


class RuntimeLimiter:
    """Track runtime elapsed time and tool call count against limits."""

    def __init__(self, limits: RuntimeLimits) -> None:
        self._limits = limits
        self._start = perf_counter()
        self._tool_calls = 0

    @property
    def tool_calls(self) -> int:
        return self._tool_calls

    def register_tool_call(self) -> None:
        self._tool_calls += 1
        if self._tool_calls > self._limits.max_tool_calls:
            raise RuntimeLimitError(f"tool calls exceeded max_tool_calls={self._limits.max_tool_calls}")

    def assert_runtime_budget(self) -> None:
        if self.elapsed_ms() > self._limits.max_runtime_ms:
            raise RuntimeLimitError(f"runtime exceeded max_runtime_ms={self._limits.max_runtime_ms}")

    def elapsed_ms(self) -> int:
        return int((perf_counter() - self._start) * 1000)
