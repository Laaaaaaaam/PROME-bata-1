import pytest
import pytest_asyncio
import asyncio
import sqlite3
from datetime import datetime

from prome.world_state import (
    SQLiteStore,
    StateNode,
    Element,
    ElementType,
    ActionEdge,
    compute_state_id,
)


@pytest.mark.asyncio
async def test_save_and_get_state(store):
    elements = [
        Element(type=ElementType.BUTTON, name="OK", position=(0, 0, 100, 100)),
        Element(type=ElementType.TEXT, name="Hello", position=(10, 10, 200, 50)),
    ]
    state_id = compute_state_id(elements, ["digital"])
    now = datetime.utcnow()
    state = StateNode(
        state_id=state_id,
        elements=elements,
        env=["digital"],
        first_seen=now,
        last_seen=now,
    )
    await store.save_state(state)

    loaded = await store.get_state(state_id)
    assert loaded is not None
    assert loaded.state_id == state_id
    assert loaded.env == ["digital"]
    assert len(loaded.elements) == 2
    assert loaded.elements[0].type == ElementType.BUTTON
    assert loaded.elements[0].name == "ok"


@pytest.mark.asyncio
async def test_save_and_get_edge(store):
    elements_a = [Element(type=ElementType.BUTTON, name="Start", position=(0, 0, 100, 100))]
    elements_b = [Element(type=ElementType.BUTTON, name="Stop", position=(0, 0, 100, 100))]
    sid_a = compute_state_id(elements_a, ["digital"])
    sid_b = compute_state_id(elements_b, ["digital"])
    now = datetime.utcnow()

    await store.save_state(StateNode(state_id=sid_a, elements=elements_a, env=["digital"], first_seen=now, last_seen=now))
    await store.save_state(StateNode(state_id=sid_b, elements=elements_b, env=["digital"], first_seen=now, last_seen=now))

    edge = ActionEdge(
        from_state_id=sid_a,
        to_state_id=sid_b,
        action={"type": "click", "x": 50, "y": 50},
        aqs=0.5,
        risk_score=0.1,
        info_gain=0.8,
        execution_time=1.0,
    )
    await store.save_edge(edge)

    loaded = await store.get_edge(edge.edge_id)
    assert loaded is not None
    assert loaded.from_state_id == sid_a
    assert loaded.to_state_id == sid_b
    assert loaded.action == {"type": "click", "x": 50, "y": 50}
    assert loaded.aqs == pytest.approx(0.5)


@pytest.mark.asyncio
async def test_get_unexplored_edges(store):
    elements_a = [Element(type=ElementType.BUTTON, name="Start", position=(0, 0, 100, 100))]
    elements_b = [Element(type=ElementType.BUTTON, name="Stop", position=(0, 0, 100, 100))]
    sid_a = compute_state_id(elements_a, ["digital"])
    sid_b = compute_state_id(elements_b, ["digital"])
    now = datetime.utcnow()

    state_a = StateNode(state_id=sid_a, elements=elements_a, env=["digital"], explored_ratio=0.5, first_seen=now, last_seen=now)
    state_b = StateNode(state_id=sid_b, elements=elements_b, env=["digital"], explored_ratio=0.3, first_seen=now, last_seen=now)
    await store.save_state(state_a)
    await store.save_state(state_b)

    edge = ActionEdge(
        from_state_id=sid_a,
        to_state_id=sid_b,
        action={"type": "click", "x": 50, "y": 50},
        aqs=0.5,
        risk_score=0.1,
        info_gain=0.8,
        execution_time=1.0,
    )
    await store.save_edge(edge)

    unexplored = await store.get_unexplored_edges(threshold=1.0)
    assert len(unexplored) == 1
    assert unexplored[0].to_state_id == sid_b

    fully_explored = await store.get_unexplored_edges(threshold=0.2)
    assert len(fully_explored) == 0


@pytest.mark.asyncio
async def test_persistence_across_reopens(tmp_path):
    db_path = str(tmp_path / "persist.db")
    elements = [Element(type=ElementType.BUTTON, name="Persist", position=(0, 0, 100, 100))]
    state_id = compute_state_id(elements, ["digital"])
    now = datetime.utcnow()
    state = StateNode(
        state_id=state_id,
        elements=elements,
        env=["digital"],
        first_seen=now,
        last_seen=now,
    )

    store1 = SQLiteStore(db_path)
    await store1.initialize()
    await store1.save_state(state)
    await store1.close()

    store2 = SQLiteStore(db_path)
    await store2.initialize()
    loaded = await store2.get_state(state_id)
    await store2.close()

    assert loaded is not None
    assert loaded.state_id == state_id
    assert loaded.elements[0].name == "persist"


@pytest.mark.asyncio
async def test_get_nonexistent_state(store):
    result = await store.get_state("deadbeefdeadbeef")
    assert result is None


@pytest.mark.asyncio
async def test_get_or_create_new_state(store, btn):
    elements = [btn]
    env = ["digital"]
    state_id = compute_state_id(elements, env)

    state, is_new = await store.get_or_create(state_id, elements, env)
    assert is_new is True
    assert state.state_id == state_id
    assert len(state.elements) == 1


@pytest.mark.asyncio
async def test_get_or_create_existing_state(store, btn):
    elements = [btn]
    env = ["digital"]
    state_id = compute_state_id(elements, env)

    state1, is_new1 = await store.get_or_create(state_id, elements, env)
    assert is_new1 is True

    state2, is_new2 = await store.get_or_create(state_id, elements, env)
    assert is_new2 is False
    assert state2.state_id == state_id


@pytest.mark.asyncio
async def test_find_similar_state(store):
    elements_a = [Element(type=ElementType.BUTTON, name="OK", position=(0, 0, 100, 100))]
    elements_b = [Element(type=ElementType.BUTTON, name="OK", position=(10, 10, 110, 110))]
    sid_a = compute_state_id(elements_a, ["digital"])
    sid_b = compute_state_id(elements_b, ["digital"])
    now = datetime.utcnow()

    await store.save_state(StateNode(state_id=sid_a, elements=elements_a, env=["digital"], first_seen=now, last_seen=now))

    similar = await store.find_similar(sid_b, threshold=3)
    assert similar is not None
    assert similar.state_id == sid_a


@pytest.mark.asyncio
async def test_concurrent_10_writes_only_1_is_new(store, btn):
    elements = [btn]
    env = ["digital"]
    state_id = compute_state_id(elements, env)

    async def write_and_check():
        state, is_new = await store.get_or_create(state_id, elements, env)
        return is_new

    results = await asyncio.gather(*[write_and_check() for _ in range(10)])
    new_count = sum(1 for r in results if r is True)
    assert new_count == 1, f"Expected 1 is_new=True, got {new_count}"


@pytest.mark.asyncio
async def test_wal_enabled(store):
    conn = sqlite3.connect(store.path)
    result = conn.execute("PRAGMA journal_mode").fetchone()
    conn.close()
    assert result[0].lower() == "wal"


@pytest.mark.asyncio
async def test_edge_is_unexplored_property(store):
    elements = [Element(type=ElementType.BUTTON, name="Test", position=(0, 0, 100, 100))]
    sid = compute_state_id(elements, ["digital"])
    now = datetime.utcnow()
    await store.save_state(StateNode(state_id=sid, elements=elements, env=["digital"], first_seen=now, last_seen=now))

    edge_unexplored = ActionEdge(
        from_state_id=sid,
        to_state_id=None,
        action={"type": "click"},
        visits=0,
    )
    assert edge_unexplored.is_unexplored is True

    edge_explored = ActionEdge(
        from_state_id=sid,
        to_state_id=sid,
        action={"type": "click"},
        visits=5,
    )
    assert edge_explored.is_unexplored is False


@pytest.mark.asyncio
async def test_cascade_delete(tmp_path):
    db_path = str(tmp_path / "cascade.db")
    elements = [Element(type=ElementType.BUTTON, name="Test", position=(0, 0, 100, 100))]
    sid = compute_state_id(elements, ["digital"])
    now = datetime.utcnow()

    store = SQLiteStore(db_path)
    await store.initialize()
    await store.save_state(StateNode(state_id=sid, elements=elements, env=["digital"], first_seen=now, last_seen=now))

    edge = ActionEdge(from_state_id=sid, to_state_id=None, action={"type": "click"})
    await store.save_edge(edge)
    await store.close()

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("DELETE FROM states WHERE state_id = ?", (sid,))
    conn.commit()
    cursor = conn.execute("SELECT COUNT(*) FROM edges WHERE from_state_id = ?", (sid,))
    count = cursor.fetchone()[0]
    conn.close()

    assert count == 0, "CASCADE DELETE should remove edges when state is deleted"
