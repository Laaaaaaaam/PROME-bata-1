from __future__ import annotations
import asyncio
import logging
import os
import threading
from typing import Any, Callable, Dict, List, Optional
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

_singleton_lock = threading.Lock()


class EventType(str, Enum):
    STATE_EXPLORED_ROOM = "state.explored_room"
    STATE_EXPLORED_100 = "state.explored_100"
    GAME_SESSION_END = "game.session_end"
    SKILL_LEARNED = "skill.learned"
    HYPOTHESIS_GENERATED = "hypothesis.generated"
    HYPOTHESIS_VALIDATED = "hypothesis.validated"
    LOOP_CYCLE_COMPLETED = "loop.cycle_completed"
    ERROR_OCCURRED = "error.occurred"
    TASK_STARTED = "workflow.task_started"
    TASK_COMPLETED = "workflow.task_completed"
    TASK_FAILED = "workflow.task_failed"
    TASK_PAUSED = "workflow.task_paused"
    TASK_RESUMED = "workflow.task_resumed"
    TASK_CANCELLED = "workflow.task_cancelled"
    STEP_STARTED = "workflow.step_started"
    STEP_COMPLETED = "workflow.step_completed"
    STEP_FAILED = "workflow.step_failed"
    STEP_RETRY = "workflow.step_retry"
    PROGRESS_UPDATED = "workflow.progress_updated"
    CHECKPOINT_SAVED = "workflow.checkpoint_saved"
    ITERATION_STARTED = "workflow.iteration_started"
    INQUIRY_DETECTED = "inquiry.detected"
    INQUIRY_PRIORITIZED = "inquiry.prioritized"
    INQUIRY_PRESENTED = "inquiry.presented"
    INQUIRY_ANSWERED = "inquiry.answered"
    INQUIRY_EVALUATED = "inquiry.evaluated"
    INQUIRY_INTEGRATED = "inquiry.integrated"
    BANDIT_SKILL_SELECTED = "bandit.skill_selected"
    BANDIT_REWARD_UPDATED = "bandit.reward_updated"
    BANDIT_EPSILON_EXPLORATION = "bandit.epsilon_exploration"
    BANDIT_UPDATE_SKIPPED = "bandit.update_skipped"
    BANDIT_SHADOW_EVALUATION = "bandit.shadow_evaluation"


_SENSITIVE_EVENTS = {EventType.ERROR_OCCURRED, EventType.INQUIRY_ANSWERED}

# 白名单字段：这些字段在敏感事件中不会被脱敏
_PUBLIC_FIELDS = {
    "msg", "message", "test", "success", "data", "result",
    "user_answer", "timestamp", "event_type", "source",
    "doubt_type", "confidence", "uncertainty", "task_context"
}


@dataclass
class Event:
    event_type: str
    data: Dict[str, Any]
    source: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)


class UnifiedEventBus:
    _instance: Optional[UnifiedEventBus] = None
    _pending_tasks: set

    def __new__(cls) -> UnifiedEventBus:
        with _singleton_lock:
            if cls._instance is None:
                inst = super().__new__(cls)
                inst._subscribers: Dict[str, list] = {}
                inst._history: List[Event] = []
                inst._max_history: int = 1000
                inst._pending_tasks = set()
                inst._data_lock = threading.RLock()
                cls._instance = inst
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        if os.environ.get("PROME_ENV") == "production":
            raise RuntimeError("禁止在生产环境重置EventBus")
        with _singleton_lock:
            cls._instance = None

    async def subscribe(
        self, evt: str, handler: Callable, priority: int = 0
    ) -> None:
        with self._data_lock:
            if not self._is_duplicate(evt, handler):
                self._subscribers.setdefault(evt, []).append((priority, handler))
                self._subscribers[evt].sort(key=lambda x: x[0])

    def subscribe_sync(self, evt: str, handler: Callable) -> None:
        with self._data_lock:
            if not self._is_duplicate(evt, handler):
                self._subscribers.setdefault(evt, []).append((0, handler))
                self._subscribers[evt].sort(key=lambda x: x[0])

    def _is_duplicate(self, evt: str, handler: Callable) -> bool:
        return any(h is handler for _, h in self._subscribers.get(evt, []))

    async def publish(
        self, evt: str, data: Dict[str, Any], source: str = ""
    ) -> None:
        safe_data = self._sanitize(evt, data)
        event = Event(event_type=evt, data=safe_data, source=source)
        with self._data_lock:
            self._history.append(event)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]
            handlers = list(self._subscribers.get(evt, []))
        if not handlers:
            return

        async def _call(h: Callable) -> None:
            try:
                r = h(safe_data)
                if asyncio.iscoroutine(r):
                    await r
            except Exception as e:
                logger.error(f"handler error [{evt}]: {e}", exc_info=True)

        await asyncio.gather(*[_call(h) for _, h in handlers])

    def publish_nowait(self, evt: str, data: Dict[str, Any]) -> None:
        try:
            loop = asyncio.get_running_loop()
            task = loop.create_task(self.publish(evt, data))
            self._pending_tasks.add(task)
            task.add_done_callback(self._pending_tasks.discard)
        except RuntimeError:
            with self._data_lock:
                handlers = list(self._subscribers.get(evt, []))
            for _, h in handlers:
                try:
                    r = h(data)
                    if asyncio.iscoroutine(r):
                        logger.warning(f"async handler skipped(no loop):{h.__name__}")
                        r.close()
                except Exception as e:
                    logger.error(f"sync handler error: {e}")

    def _sanitize(self, evt: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        脱敏敏感事件中的数据
        
        使用白名单机制：只有白名单中的字段才保留原值，其他字段全部脱敏为***
        这符合"安全默认"原则，新增字段默认脱敏
        
        Args:
            evt: 事件类型
            data: 事件数据
        
        Returns:
            脱敏后的数据
        """
        if evt in _SENSITIVE_EVENTS:
            return {
                k: v if k.lower() in _PUBLIC_FIELDS else "***"
                for k, v in data.items()
            }
        return data

    def get_history(
        self, evt: Optional[str] = None, limit: int = 100
    ) -> List[Event]:
        with self._data_lock:
            src = [e for e in self._history if e.event_type == evt] if evt else list(self._history)
            return src[-limit:]

    def clear_history(self) -> None:
        with self._data_lock:
            self._history.clear()

    def clear_all_subscribers(self) -> None:
        with self._data_lock:
            self._subscribers.clear()


def get_bus() -> UnifiedEventBus:
    return UnifiedEventBus()


get_event_bus = get_bus
reset_event_bus = UnifiedEventBus.reset
