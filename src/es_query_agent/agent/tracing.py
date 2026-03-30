"""In-memory tracer for agent runtime observability."""

from __future__ import annotations

from collections import deque

from es_query_agent.agent.events import TraceEvent


class InMemoryTracer:
    """Simple bounded in-memory tracer for debugging runtime behavior."""

    def __init__(self, max_events: int = 1000) -> None:
        self._events: deque[TraceEvent] = deque(maxlen=max_events)

    def emit(self, event: TraceEvent) -> None:
        self._events.append(event)

    def list_events(self, *, run_id: str | None = None, session_id: str | None = None) -> list[TraceEvent]:
        events = list(self._events)
        if run_id is not None:
            events = [event for event in events if event.run_id == run_id]
        if session_id is not None:
            events = [event for event in events if event.session_id == session_id]
        return events
