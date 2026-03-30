"""State store and session manager tests."""

from time import sleep

from es_query_agent.agent.contracts import AgentState, AgentStatus
from es_query_agent.agent.session_manager import SessionManager
from es_query_agent.agent.state_store import InMemoryStateStore


def test_state_store_save_load_and_delete() -> None:
    store = InMemoryStateStore(ttl_seconds=60)
    state = AgentState(session_id="s1", index="user", user_goal="goal")

    store.save(state)
    loaded = store.load("s1")
    assert loaded is not None
    assert loaded.session_id == "s1"

    store.delete("s1")
    assert store.load("s1") is None


def test_state_store_ttl_expire() -> None:
    store = InMemoryStateStore(ttl_seconds=0)
    state = AgentState(session_id="s1", index="user", user_goal="goal")

    store.save(state)
    sleep(0.01)
    assert store.load("s1") is None


def test_session_manager_load_for_continue() -> None:
    store = InMemoryStateStore(ttl_seconds=60)
    manager = SessionManager(store)

    running = AgentState(session_id="s-running", index="user", user_goal="goal", status=AgentStatus.RUNNING)
    waiting = AgentState(
        session_id="s-wait",
        index="user",
        user_goal="goal",
        status=AgentStatus.WAITING_CLARIFICATION,
    )
    manager.save(running)
    manager.save(waiting)

    assert manager.load_for_continue("s-running") is None
    assert manager.load_for_continue("s-wait") is not None
