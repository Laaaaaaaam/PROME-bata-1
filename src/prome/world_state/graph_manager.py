from typing import List, Optional, Tuple
from datetime import datetime

from .state_node import StateNode, Element
from .action_edge import ActionEdge
from .simhash_utils import (
    compute_state_id,
    hamming_distance,
    is_same_state,
    calculate_aqs,
    HAMMING_THRESHOLD,
)
from .sqlite_store import SQLiteStore


class GraphManager:
    def __init__(self, db_path: str = "world_state.db"):
        self.store = SQLiteStore(db_path)
        self._cache: dict[str, StateNode] = {}

    async def init(self) -> None:
        await self.store.initialize()

    async def close(self) -> None:
        await self.store.close()

    def compute_state_id(self, elements: List[Element], env: List[str]) -> str:
        return compute_state_id(elements, env)

    async def add_state(
        self,
        elements: List[Element],
        env: List[str],
        source_log: Optional[str] = None,
    ) -> StateNode:
        state_id = compute_state_id(elements, env)
        state, is_new = await self.store.get_or_create(state_id, elements, env)

        if not is_new:
            state.last_seen = datetime.utcnow()
            if source_log and source_log not in state.source_logs:
                state.source_logs.append(source_log)
            await self.store.save_state(state)

        self._cache[state_id] = state
        return state

    async def get_or_create_state(
        self, elements: List[Element], env: List[str]
    ) -> Tuple[StateNode, bool]:
        state_id = compute_state_id(elements, env)
        state, is_new = await self.store.get_or_create(state_id, elements, env)
        self._cache[state_id] = state
        return state, is_new

    async def add_edge(
        self,
        from_state_id: str,
        to_state_id: Optional[str],
        action: dict,
        info_gain: float = 0.0,
        execution_time: float = 1.0,
        risk_score: float = 0.0,
    ) -> ActionEdge:
        aqs = calculate_aqs(info_gain, execution_time, risk_score)
        edge = ActionEdge(
            from_state_id=from_state_id,
            to_state_id=to_state_id,
            action=action,
            aqs=aqs,
            risk_score=risk_score,
            info_gain=info_gain,
            execution_time=execution_time,
        )
        await self.store.save_edge(edge)
        return edge

    async def get_state(self, state_id: str) -> Optional[StateNode]:
        if state_id in self._cache:
            return self._cache[state_id]
        state = await self.store.get_state(state_id)
        if state:
            self._cache[state_id] = state
        return state

    async def get_unexplored_edges(self, threshold: float = 1.0) -> List[ActionEdge]:
        return await self.store.get_unexplored_edges(threshold)

    async def get_unexplored_edges_from(
        self, state_id: str, threshold: float = 1.0
    ) -> List[ActionEdge]:
        return await self.store.get_unexplored_edges_from(state_id, threshold)

    async def get_unexplored(self, state_id: str) -> List[ActionEdge]:
        """Alias for get_unexplored_edges_from to satisfy GraphProtocol."""
        return await self.get_unexplored_edges_from(state_id)

    async def get_all(self, state_id: str) -> List[ActionEdge]:
        return await self.store.get_edges_from(state_id)

    async def get_neighbors(self, state_id: str) -> List[StateNode]:
        out_edges = await self.store.get_edges_from(state_id)
        in_edges = await self.store.get_edges_to(state_id)
        neighbor_ids = set()
        for e in out_edges:
            if e.to_state_id:
                neighbor_ids.add(e.to_state_id)
        for e in in_edges:
            neighbor_ids.add(e.from_state_id)
        neighbors = []
        for nid in neighbor_ids:
            state = await self.get_state(nid)
            if state:
                neighbors.append(state)
        return neighbors

    async def find_similar_state(
        self, state_id: str, threshold: int = HAMMING_THRESHOLD
    ) -> Optional[StateNode]:
        return await self.store.find_similar(state_id, threshold)

    async def get_best_edge(self, state_id: str) -> Optional[ActionEdge]:
        edges = await self.store.get_edges_from(state_id)
        if not edges:
            return None
        return max(edges, key=lambda e: e.aqs)

    async def update_explored_ratio(self, state_id: str, ratio: float) -> None:
        state = await self.get_state(state_id)
        if state:
            state.explored_ratio = ratio
            await self.store.save_state(state)
