# Prompt: MetaController 职责拆分 - Part 4A

## 前置条件

已完成 Part 1、Part 2 和 Part 3：创建所有 Manager 类

## 目标

本Part实现 `meta/controller.py` 的基础辅助类（EngineStateMachine, SessionManager, MouseAutomation）。

## 范围

- 新建：辅助类实现（EngineStateMachine, SessionManager, MouseAutomation）
- 不包含：MetaController主类实现
- 不包含：Manager类的创建

## Role

你是一位资深Python架构师，擅长大型类的单一职责重构和关注点分离。

## Context

前3个Part已创建：

- `core/storage_manager.py` - StorageManager
- `core/execution_manager.py` - ExecutionManager
- `core/learning_manager.py` - LearningManager

本Part实现Controller所需的辅助类。

## Output Format

### 新建文件：meta/controller.py（基础辅助类部分）

```python
import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Optional, Dict
from uuid import uuid4
import time

from ..core.event_bus import UnifiedEventBus, EventType, get_event_bus

logger = logging.getLogger(__name__)


@dataclass
class MetaConfig:
    db_path: str = "data/world_state.db"
    chroma_path: str = "data/chroma_db"
    env: list[str] = field(default_factory=lambda: ["default"])
    max_loop_hz: float = 10.0
    llm_timeout: float = 15.0


class EngineStateMachine:
    """状态机 - 管理Engine生命周期状态"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"

    _VALID_TRANSITIONS = {
        IDLE: {RUNNING},
        RUNNING: {PAUSED, STOPPED, ERROR},
        PAUSED: {RUNNING, STOPPED},
        ERROR: {STOPPED, IDLE},
        STOPPED: {IDLE, STOPPED},
    }

    def __init__(self):
        self._state = self.IDLE
        self._lock = asyncio.Lock()

    @property
    def state(self) -> str:
        return self._state

    def can_transition(self, target: str) -> bool:
        return target in self._VALID_TRANSITIONS.get(self._state, set())

    async def transition(self, target: str) -> None:
        async with self._lock:
            if not self.can_transition(target):
                raise ValueError(f"Invalid transition: {self._state} -> {target}")
            self._state = target
            logger.info(f"Engine state: {self._state}")


class SessionManager:
    """会话管理 - 管理Agent会话生命周期"""
    def __init__(self, event_bus: UnifiedEventBus):
        self._event_bus = event_bus
        self._session_id: Optional[str] = None
        self._start_time: Optional[float] = None
        self._app_name: str = "unknown"
        self._lock = asyncio.Lock()

    @property
    def session_id(self) -> Optional[str]:
        return self._session_id

    @property
    def app_name(self) -> str:
        return self._app_name

    @app_name.setter
    def app_name(self, value: str) -> None:
        self._app_name = value

    @property
    def is_active(self) -> bool:
        return self._session_id is not None

    async def start_session(self, app_name: str = "unknown") -> str:
        async with self._lock:
            self._session_id = uuid4().hex
            self._start_time = time.time()
            self._app_name = app_name
            logger.info(f"Session started: {self._session_id}")
            return self._session_id

    async def end_session(self, app_name: str = "unknown", metadata: Optional[dict] = None) -> None:
        async with self._lock:
            if self._session_id is None:
                return
            duration = time.time() - self._start_time if self._start_time else 0
            payload = {
                "session_id": self._session_id,
                "app_name": app_name,
                "duration": duration,
                "metadata": metadata or {}
            }
            await self._event_bus.publish(EventType.GAME_SESSION_END, payload, source="SessionManager")
            logger.info(f"Session ended: {self._session_id}, duration={duration:.2f}s")
            self._session_id = None
            self._start_time = None


class MouseAutomation:
    """鼠标自动化 - 封装pyautogui操作"""
    def click(self, x: int, y: int) -> bool:
        try:
            import pyautogui
            pyautogui.click(x, y)
            return True
        except Exception as e:
            logger.error(f"Click failed: {e}")
            return False

    def type_text(self, text: str) -> bool:
        try:
            import pyautogui
            pyautogui.typewrite(text)
            return True
        except Exception as e:
            logger.error(f"Type failed: {e}")
            return False

    def scroll(self, clicks: int, x: int = 0, y: int = 0) -> bool:
        try:
            import pyautogui
            pyautogui.scroll(clicks, x, y)
            return True
        except Exception as e:
            logger.error(f"Scroll failed: {e}")
            return False
```

## 验证标准

```bash
# 验证辅助类可正常导入
python -c "
from prome.meta.controller import EngineStateMachine, SessionManager, MouseAutomation, MetaConfig
print('All helper classes imported successfully')
"
```

## 回滚策略

删除 `meta/controller.py` 中的辅助类定义即可回滚。
