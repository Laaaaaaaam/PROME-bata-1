import pytest
import pytest_asyncio
from prome.world_state import (
    GraphManager,
    Element,
    ElementType,
    compute_state_id,
    hamming_distance,
)


@pytest_asyncio.fixture
async def manager(tmp_path):
    db_path = str(tmp_path / "test_graph.db")
    m = GraphManager(db_path)
    await m.init()
    yield m
    await m.close()


@pytest.mark.asyncio
async def test_add_state_returns_consistent_id(manager):
    elements = [
        Element(type=ElementType.BUTTON, name="OK", position=(0, 0, 100, 100)),
        Element(type=ElementType.TEXT, name="Title", position=(10, 10, 200, 50)),
    ]
    env = ["digital", "windows"]

    state = await manager.add_state(elements, env)
    expected_id = compute_state_id(elements, env)
    assert state.state_id == expected_id


@pytest.mark.asyncio
async def test_add_same_state_deduplicates(manager):
    elements = [
        Element(type=ElementType.BUTTON, name="OK", position=(0, 0, 100, 100)),
    ]
    env = ["digital"]

    state1 = await manager.add_state(elements, env)
    state2 = await manager.add_state(elements, env, source_log="log_001")
    assert state1.state_id == state2.state_id
    assert "log_001" in state2.source_logs


@pytest.mark.asyncio
async def test_add_edge_and_query(manager):
    elems_a = [Element(type=ElementType.BUTTON, name="Start", position=(0, 0, 100, 100))]
    elems_b = [Element(type=ElementType.BUTTON, name="Stop", position=(0, 0, 100, 100))]
    env = ["digital"]

    state_a = await manager.add_state(elems_a, env)
    state_b = await manager.add_state(elems_b, env)

    edge = await manager.add_edge(
        from_state_id=state_a.state_id,
        to_state_id=state_b.state_id,
        action={"type": "click", "x": 50, "y": 50},
        info_gain=0.8,
        execution_time=1.0,
        risk_score=0.1,
    )

    assert edge.from_state_id == state_a.state_id
    assert edge.to_state_id == state_b.state_id
    assert edge.aqs > 0

    best = await manager.get_best_edge(state_a.state_id)
    assert best is not None
    assert best.edge_id == edge.edge_id


@pytest.mark.asyncio
async def test_get_neighbors(manager):
    elems_a = [Element(type=ElementType.BUTTON, name="A", position=(0, 0, 100, 100))]
    elems_b = [Element(type=ElementType.BUTTON, name="B", position=(0, 0, 100, 100))]
    elems_c = [Element(type=ElementType.BUTTON, name="C", position=(0, 0, 100, 100))]
    env = ["digital"]

    sa = await manager.add_state(elems_a, env)
    sb = await manager.add_state(elems_b, env)
    sc = await manager.add_state(elems_c, env)

    await manager.add_edge(sa.state_id, sb.state_id, {"type": "click"}, 0.5, 1.0, 0.1)
    await manager.add_edge(sc.state_id, sa.state_id, {"type": "click"}, 0.5, 1.0, 0.1)

    neighbors = await manager.get_neighbors(sa.state_id)
    neighbor_ids = {n.state_id for n in neighbors}
    assert sb.state_id in neighbor_ids
    assert sc.state_id in neighbor_ids


@pytest.mark.asyncio
async def test_update_explored_ratio(manager):
    elements = [Element(type=ElementType.BUTTON, name="Explore", position=(0, 0, 100, 100))]
    state = await manager.add_state(elements, ["digital"])
    assert state.explored_ratio == 0.0

    await manager.update_explored_ratio(state.state_id, 0.5)
    updated = await manager.get_state(state.state_id)
    assert updated.explored_ratio == pytest.approx(0.5)


@pytest.mark.asyncio
async def test_simhash_stability_via_manager(manager):
    elems_a = [
        Element(type=ElementType.BUTTON, name="OK", position=(0, 0, 100, 100)),
        Element(type=ElementType.BUTTON, name="Cancel", position=(0, 0, 100, 100)),
    ]
    elems_b = [
        Element(type=ElementType.BUTTON, name="Cancel", position=(50, 50, 150, 150)),
        Element(type=ElementType.BUTTON, name="OK", position=(0, 0, 100, 100)),
    ]
    env = ["digital", "windows"]

    state_a = await manager.add_state(elems_a, env)
    state_b = await manager.add_state(elems_b, env)
    assert state_a.state_id == state_b.state_id


@pytest.mark.asyncio
async def test_get_or_create_state(manager):
    elements = [Element(type=ElementType.BUTTON, name="Test", position=(0, 0, 100, 100))]
    env = ["digital"]

    state1, is_new1 = await manager.get_or_create_state(elements, env)
    assert is_new1 is True

    state2, is_new2 = await manager.get_or_create_state(elements, env)
    assert is_new2 is False
    assert state1.state_id == state2.state_id


@pytest.mark.asyncio
async def test_find_similar_state(manager):
    elements_a = [Element(type=ElementType.BUTTON, name="OK", position=(0, 0, 100, 100))]
    elements_b = [Element(type=ElementType.BUTTON, name="OK", position=(10, 10, 110, 110))]
    sid_a = compute_state_id(elements_a, ["digital"])
    sid_b = compute_state_id(elements_b, ["digital"])

    await manager.add_state(elements_a, ["digital"])

    similar = await manager.find_similar_state(sid_b)
    assert similar is not None
    assert similar.state_id == sid_a


@pytest.mark.asyncio
async def test_edge_with_null_to_state(manager):
    elems = [Element(type=ElementType.BUTTON, name="Start", position=(0, 0, 100, 100))]
    state = await manager.add_state(elems, ["digital"])

    edge = await manager.add_edge(
        from_state_id=state.state_id,
        to_state_id=None,
        action={"type": "explore"},
    )
    assert edge.to_state_id is None
    assert edge.is_unexplored is True
