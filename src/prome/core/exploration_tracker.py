from __future__ import annotations
import asyncio
import logging
from typing import List, Set

from .event_bus import UnifiedEventBus, EventType

logger = logging.getLogger(__name__)


class ExplorationTracker:
    def __init__(self, count_threshold: int = 100):
        self._published: Set[str] = set()
        self._lock = asyncio.Lock()
        self._count_threshold = count_threshold
        self._explored_count: int = 0
        self._last_published_count: int = 0

    async def check_and_publish(
        self,
        bus: UnifiedEventBus,
        state_id: str,
        explored_ratio: float,
        env: List[str],
        app_name: str
    ) -> bool:
        if explored_ratio < 1.0 or state_id in self._published:
            return False
        async with self._lock:
            if state_id in self._published:
                return False
            self._published.add(state_id)
        await bus.publish(
            EventType.STATE_EXPLORED_ROOM,
            {"state_id": state_id, "env": env, "app_name": app_name},
            source="ExplorationTracker"
        )
        logger.info(f"published STATE_EXPLORED_ROOM: {state_id[:8]}")
        return True

    async def increment_and_check(
        self,
        bus: UnifiedEventBus,
        state_id: str,
        env: List[str],
        app_name: str
    ) -> bool:
        async with self._lock:
            self._explored_count += 1
            current_threshold = (self._explored_count // self._count_threshold) * self._count_threshold
            
            if current_threshold > self._last_published_count and current_threshold > 0:
                self._last_published_count = current_threshold
                count_to_publish = current_threshold
            else:
                return False
        
        await bus.publish(
            EventType.STATE_EXPLORED_100,
            {
                "state_id": state_id,
                "env": env,
                "app_name": app_name,
                "explored_count": count_to_publish
            },
            source="ExplorationTracker"
        )
        logger.info(f"published STATE_EXPLORED_100 at count {count_to_publish}")
        return True

    def reset(self) -> None:
        self._published.clear()
        self._explored_count = 0
        self._last_published_count = 0

    @property
    def published_count(self) -> int:
        return len(self._published)

    @property
    def explored_count(self) -> int:
        return self._explored_count
