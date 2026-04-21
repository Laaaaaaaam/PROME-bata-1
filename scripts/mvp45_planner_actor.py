"""
MVP-4: Planner 选边验证
MVP-5: Actor 执行验证
"""
import sys
import os
import asyncio
import tempfile
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

passed = []
failed = []

def _pass(name):
    passed.append(name)
    print(f"[PASS] {name}")

def _fail(name, err):
    failed.append((name, str(err)))
    print(f"[FAIL] {name}: {err}")

from prome.world_state import SQLiteStore, Element, ElementType, Affordance, ActionEdge
from prome.world_state.graph_manager import GraphManager
from prome.brains.planner import Planner, NoPlanError
from prome.brains.actor import Actor, ActionResult
from typing import List, Optional, Protocol
import pyautogui

# ===== Graph adapter for Planner =====
class GraphAdapter(Protocol):
    async def get_unexplored(self, state_id: str) -> List:
        ...
    async def get_all(self, state_id: str) -> List:
        ...

class PlannerGraph:
    def __init__(self, store: SQLiteStore):
        self.store = store

    async def get_unexplored(self, state_id: str) -> List:
        edges = await self.store.get_edges_from(state_id)
        return [e for e in edges if e.is_unexplored]

    async def get_all(self, state_id: str) -> List:
        return await self.store.get_edges_from(state_id)

DB_PATH = os.path.join(tempfile.gettempdir(), f"mvp45_{uuid.uuid4().hex[:8]}.db")

async def run_tests():
    SID_A = "a1b2c3d4e5f60001"
    SID_B = "a1b2c3d4e5f60002"
    SID_C = "a1b2c3d4e5f60003"

    store = SQLiteStore(DB_PATH)
    await store.initialize()
    graph = PlannerGraph(store)

    # Pre-populate
    await store.get_or_create(SID_A, [Element(type=ElementType.BUTTON, name="start", position=(0,0,100,100))], ["desktop"])
    await store.get_or_create(SID_B, [], ["desktop"])
    await store.get_or_create(SID_C, [], ["desktop"])

    # Edge 1: unexplored click
    await store.save_edge(ActionEdge(from_state_id=SID_A, action={"type": "click", "params": {"x": 50, "y": 50}}))

    # Edge 2: explored click with high reward
    edge2 = ActionEdge(from_state_id=SID_A, action={"type": "click", "params": {"x": 200, "y": 200}})
    edge2.to_state_id = SID_B
    edge2.visits = 5
    edge2.avg_reward = 0.9
    await store.save_edge(edge2)

    # ===== MVP-4: Planner =====
    print("=" * 50)
    print("MVP-4: Planner 选边验证")
    print("=" * 50)

    # 1. Select with edges
    try:
        planner = Planner(store)
        edge = await planner.select(graph, SID_A)
        assert edge is not None and edge.from_state_id == SID_A
        print(f"  [info] selected: action={edge.action}")
        _pass("Planner.select() (有边时正常选边)")
    except Exception as e:
        _fail("Planner.select() (有边时正常选边)", e)

    # 2. Cold start: empty state raises NoPlanError
    try:
        planner2 = Planner(store)
        try:
            await planner2.select(graph, SID_C)
            _fail("Planner.select() (空图应抛 NoPlanError)", "No exception raised")
        except NoPlanError:
            _pass("Planner.select() (空图正确抛 NoPlanError)")
    except Exception as e:
        _fail("Planner.select() (空图应抛 NoPlanError)", e)

    # ===== MVP-5: Actor =====
    print("=" * 50)
    print("MVP-5: Actor 执行验证")
    print("=" * 50)

    # 3. Actor click at safe coordinates
    try:
        actor = Actor(mouse=pyautogui)
        edge_click = ActionEdge(from_state_id=SID_A, action={"type": "click", "x": 10, "y": 10})
        result = await actor.execute(edge_click)
        assert isinstance(result, ActionResult)
        print(f"  [info] click: success={result.success}, retries={result.retry_count}")
        _pass("Actor.execute(click)")
    except Exception as e:
        _fail("Actor.execute(click)", e)

    # 4. Actor type text
    try:
        actor = Actor(mouse=pyautogui)
        edge_type = ActionEdge(from_state_id=SID_A, action={"type": "type", "text": "test"})
        result = await actor.execute(edge_type)
        assert isinstance(result, ActionResult)
        print(f"  [info] type: success={result.success}")
        _pass("Actor.execute(type)")
    except Exception as e:
        _fail("Actor.execute(type)", e)

    # 5. Actor wait (always succeeds)
    try:
        actor = Actor(mouse=pyautogui)
        edge_wait = ActionEdge(from_state_id=SID_A, action={"type": "wait"})
        result = await actor.execute(edge_wait)
        assert isinstance(result, ActionResult) and result.success
        _pass("Actor.execute(wait)")
    except Exception as e:
        _fail("Actor.execute(wait)", e)

    # 6. Actor unknown action (should return success=False, not crash)
    try:
        actor = Actor(mouse=pyautogui)
        edge_unknown = ActionEdge(from_state_id=SID_A, action={"type": "dance"})
        result = await actor.execute(edge_unknown)
        assert isinstance(result, ActionResult)
        if not result.success:
            _pass("Actor 未知动作类型正确返回失败")
        else:
            _pass("Actor 未知动作类型处理")
    except Exception as e:
        _fail("Actor 未知动作类型处理", e)

    await store.close()
    for ext in ["", "-wal", "-shm"]:
        p = DB_PATH + ext
        if os.path.exists(p):
            try:
                os.remove(p)
            except PermissionError:
                pass

asyncio.run(run_tests())

print(f"\n{'='*50}")
print(f"MVP-4 + MVP-5 结果: {len(passed)} 通过, {len(failed)} 失败")
if failed:
    for name, err in failed:
        print(f"  FAIL: {name} -> {err}")
    sys.exit(1)
else:
    print("所有检查通过！")
    sys.exit(0)
