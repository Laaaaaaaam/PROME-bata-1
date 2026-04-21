# Prompt: EventBus 单例重构

## Role
你是一位资深Python后端工程师，擅长单例模式重构和依赖注入实现。

## Context
PROME项目 `core/event_bus.py` 中的 `UnifiedEventBus` 使用全局单例模式，导致：
- 全局状态污染，难以测试
- 隐式耦合，追踪困难
- 无法创建独立实例用于隔离测试

**当前问题代码：**
```python
class UnifiedEventBus:
    _instance: Optional[UnifiedEventBus] = None  # 全局单例

    def __new__(cls) -> UnifiedEventBus:
        with _singleton_lock:
            if cls._instance is None:
                inst = super().__new__(cls)
                inst._subscribers: Dict[str, list] = {}
                inst._history: List[Event] = []
                cls._instance = inst
            return inst
```

## Objective
将全局单例重构为依赖注入模式，同时保持向后兼容（通过全局工厂函数）。

## Constraints
- 保持向后兼容：get_event_bus() 返回全局单例
- 支持依赖注入：可创建独立 EventBus 实例
- 线程安全：所有操作必须线程安全
- 事件历史限制：最多保留1000条记录

## Output Format

### 重构代码：core/event_bus.py

```python
"""
事件总线模块
支持依赖注入的发布-订阅模式
"""
from __future__ import annotations
import asyncio
import logging
import threading
from typing import Any, Callable, Dict, List, Optional
from datetime import datetime
from enum import Enum
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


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


_SENSITIVE_EVENTS = {EventType.ERROR_OCCURRED}


@dataclass
class Event:
    event_type: str
    data: Dict[str, Any]
    source: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)


class EventBus:
    """
    事件总线 - 支持依赖注入

    用法：
    1. 全局使用（向后兼容）：
       bus = get_event_bus()
       bus.publish("event.name", data)

    2. 依赖注入（推荐，用于测试隔离）：
       bus = EventBus()
       orchestrator = Orchestrator(event_bus=bus)

    3. 测试隔离：
       bus = EventBus()  # 独立实例，不影响全局状态
    """

    def __init__(self):
        self._subscribers: Dict[str, List[tuple]] = {}
        self._history: List[Event] = []
        self._max_history: int = 1000
        self._lock = threading.Lock()
        self._pending_tasks: set = set()

    def subscribe(
        self, evt: str, handler: Callable, priority: int = 0
    ) -> None:
        """订阅事件"""
        with self._lock:
            if not self._is_duplicate(evt, handler):
                self._subscribers.setdefault(evt, []).append((priority, handler))
                self._subscribers[evt].sort(key=lambda x: x[0], reverse=True)

    async def subscribe_async(
        self, evt: str, handler: Callable, priority: int = 0
    ) -> None:
        """异步订阅事件"""
        self.subscribe(evt, handler, priority)

    def subscribe_sync(self, evt: str, handler: Callable) -> None:
        """同步订阅事件（优先级为0）"""
        self.subscribe(evt, handler, 0)

    def _is_duplicate(self, evt: str, handler: Callable) -> bool:
        return any(h is handler for _, h in self._subscribers.get(evt, []))

    async def publish(
        self, evt: str, data: Dict[str, Any], source: str = ""
    ) -> None:
        """发布事件"""
        safe_data = self._sanitize(evt, data)
        event = Event(event_type=evt, data=safe_data, source=source)

        with self._lock:
            self._history.append(event)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]

        handlers = list(self._subscribers.get(evt, []))
        if not handlers:
            return

        async def _call(handler: Callable) -> None:
            try:
                r = handler(safe_data)
                if asyncio.iscoroutine(r):
                    await r
            except Exception as e:
                logger.error(f"handler error [{evt}]: {e}", exc_info=True)

        await asyncio.gather(*[_call(h) for _, h in handlers])

    def publish_nowait(self, evt: str, data: Dict[str, Any]) -> None:
        """发布事件（不等待处理）"""
        try:
            loop = asyncio.get_running_loop()
            task = loop.create_task(self.publish(evt, data))
            self._pending_tasks.add(task)
            task.add_done_callback(self._pending_tasks.discard)
        except RuntimeError:
            for handler in self._subscribers.get(evt, []):
                try:
                    _, h = handler
                    r = h(data)
                    if asyncio.iscoroutine(r):
                        logger.warning(f"async handler skipped (no loop): {h.__name__}")
                        r.close()
                except Exception as e:
                    logger.error(f"sync handler error: {e}")

    def _sanitize(self, evt: str, data: Dict[str, Any]) -> Dict[str, Any]:
        if evt in _SENSITIVE_EVENTS:
            return {k: ("***" if "key" in k.lower() else v) for k, v in data.items()}
        return data

    def get_history(
        self, evt: Optional[str] = None, limit: int = 100
    ) -> List[Event]:
        """获取事件历史"""
        with self._lock:
            if evt:
                src = [e for e in self._history if e.event_type == evt]
            else:
                src = list(self._history)
            return src[-limit:]

    def clear_history(self) -> None:
        """清空事件历史"""
        with self._lock:
            self._history.clear()

    def clear_all_subscribers(self) -> None:
        """清空所有订阅"""
        with self._lock:
            self._subscribers.clear()


# ===== 全局默认实例（向后兼容）=====

_global_bus: Optional[EventBus] = None
_global_lock = threading.Lock()


def get_event_bus() -> EventBus:
    """
    获取全局事件总线实例（向后兼容）

    Returns:
        全局唯一的EventBus单例

    Note:
        在测试环境中使用 reset_event_bus() 重置
    """
    global _global_bus
    with _global_lock:
        if _global_bus is None:
            _global_bus = EventBus()
        return _global_bus


def reset_event_bus() -> None:
    """
    重置全局事件总线（仅用于测试）

    Warning:
        不要在生产环境调用此函数
    """
    import os
    if os.environ.get("PROME_ENV") == "production":
        raise RuntimeError("禁止在生产环境重置EventBus")

    global _global_bus
    with _global_lock:
        _global_bus = None


def create_event_bus() -> EventBus:
    """创建新的EventBus实例（推荐用于测试隔离）"""
    return EventBus()
```

### 使用示例

#### 1. 全局使用（向后兼容）

```python
from prome.core.event_bus import get_event_bus

bus = get_event_bus()
await bus.publish("skill.learned", {"skill": "test"})
```

#### 2. 依赖注入（推荐）

```python
from prome.core.event_bus import EventBus

# 创建独立实例
bus = EventBus()

# 注入到Orchestrator
orchestrator = ThreeLoopOrchestrator(
    event_bus=bus,  # 注入独立实例
    ...
)
```

#### 3. 测试隔离

```python
import pytest
from prome.core.event_bus import EventBus

@pytest.fixture
def isolated_bus():
    """每个测试使用独立的EventBus"""
    return EventBus()

def test_skill_learned(isolated_bus):
    events = []
    async def handler(data):
        events.append(data)

    await isolated_bus.subscribe("skill.learned", handler)
    await isolated_bus.publish("skill.learned", {"skill": "test"})

    assert len(events) == 1
    assert events[0]["skill"] == "test"
```

### 验证测试

```python
# 测试1: 全局单例向后兼容
from prome.core.event_bus import get_event_bus
bus1 = get_event_bus()
bus2 = get_event_bus()
assert bus1 is bus2, "全局单例必须返回同一实例"

# 测试2: 可创建独立实例
from prome.core.event_bus import create_event_bus
new_bus = create_event_bus()
assert new_bus is not bus1, "独立实例必须不同于全局单例"

# 测试3: 重置功能
from prome.core.event_bus import reset_event_bus
reset_event_bus()
bus3 = get_event_bus()
assert bus3 is not bus1, "重置后应返回新实例"

# 测试4: 事件发布-订阅
events = []
async def handler(data):
    events.append(data)

new_bus.subscribe("test.event", handler)
await new_bus.publish("test.event", {"value": 123})
assert len(events) == 1
assert events[0]["value"] == 123
```

## 影响分析

需要更新的文件：
- `core/event_bus.py`（重构）
- `loops/orchestrator.py`（可选：支持event_bus参数注入）
- `meta/controller.py`（可选：支持独立EventBus）

## Reasoning Steps

1. 分析当前单例实现的问题
2. 设计 EventBus 普通类替代单例类
3. 保留全局工厂函数 get_event_bus() 保持兼容
4. 添加 create_event_bus() 支持独立实例
5. 实现线程安全的发布-订阅机制
6. 验证向后兼容性和测试隔离能力
