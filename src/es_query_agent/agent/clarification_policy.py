"""Clarification turn budget policy."""

from __future__ import annotations


class ClarificationLimitError(RuntimeError):
    """Raised when clarification turn budget is exceeded."""


class ClarificationPolicy:
    """Manage clarification turn budget for one session."""

    def __init__(self, max_turns: int = 2) -> None:
        self._max_turns = max_turns

    def consume_turn(self, current_turns: int) -> int:
        next_turns = current_turns + 1
        if next_turns > self._max_turns:
            raise ClarificationLimitError(f"clarification turns exceeded max_turns={self._max_turns}")
        return next_turns
