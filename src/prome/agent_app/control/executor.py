"""
执行控制器

管理任务执行的控制流程
"""

from typing import Any, Callable, Dict, Optional
from uuid import UUID
import logging
import threading
import time

from ..core.types import ControlCommand, TaskStatus, ExecutionState
from ..core.state_manager import StateManager

logger = logging.getLogger(__name__)


class ExecutionController:
    """执行控制器"""
    
    def __init__(self, state_manager: StateManager):
        self.state_manager = state_manager
        
        self._running = False
        self._paused = False
        self._current_task_id: Optional[UUID] = None
        
        self._lock = threading.RLock()
        self._pause_event = threading.Event()
        self._stop_event = threading.Event()
        
        self._on_state_change: Optional[Callable] = None
    
    def set_state_change_callback(self, callback: Callable) -> None:
        self._on_state_change = callback
    
    def start(self, task_id: UUID) -> bool:
        with self._lock:
            if self._running:
                logger.warning("已有任务在执行")
                return False
            
            self._running = True
            self._paused = False
            self._current_task_id = task_id
            self._pause_event.set()
            self._stop_event.clear()
            
            self.state_manager.update_state(task_id, status=TaskStatus.RUNNING)
            
            self._notify_state_change("started", task_id)
            
            return True
    
    def pause(self) -> bool:
        with self._lock:
            if not self._running or self._paused:
                return False
            
            self._paused = True
            self._pause_event.clear()
            
            if self._current_task_id:
                self.state_manager.update_state(
                    self._current_task_id,
                    status=TaskStatus.PAUSED,
                )
                self._notify_state_change("paused", self._current_task_id)
            
            return True
    
    def resume(self) -> bool:
        with self._lock:
            if not self._running or not self._paused:
                return False
            
            self._paused = False
            self._pause_event.set()
            
            if self._current_task_id:
                self.state_manager.update_state(
                    self._current_task_id,
                    status=TaskStatus.RUNNING,
                )
                self._notify_state_change("resumed", self._current_task_id)
            
            return True
    
    def stop(self) -> bool:
        with self._lock:
            if not self._running:
                return False
            
            self._running = False
            self._paused = False
            self._stop_event.set()
            self._pause_event.set()
            
            if self._current_task_id:
                self.state_manager.update_state(
                    self._current_task_id,
                    status=TaskStatus.CANCELLED,
                )
                self._notify_state_change("stopped", self._current_task_id)
                self._current_task_id = None
            
            return True
    
    def complete(self, task_id: UUID, success: bool) -> None:
        with self._lock:
            self._running = False
            self._paused = False
            
            status = TaskStatus.COMPLETED if success else TaskStatus.FAILED
            self.state_manager.update_state(task_id, status=status)
            
            self._notify_state_change("completed" if success else "failed", task_id)
            
            self._current_task_id = None
    
    def wait_if_paused(self, timeout: float = 0.1) -> bool:
        return self._pause_event.wait(timeout)
    
    def is_running(self) -> bool:
        return self._running
    
    def is_paused(self) -> bool:
        return self._paused
    
    def should_stop(self) -> bool:
        return self._stop_event.is_set()
    
    def get_current_task_id(self) -> Optional[UUID]:
        return self._current_task_id
    
    def send_command(self, command: ControlCommand) -> bool:
        if command == ControlCommand.START:
            return False
        elif command == ControlCommand.PAUSE:
            return self.pause()
        elif command == ControlCommand.RESUME:
            return self.resume()
        elif command in [ControlCommand.STOP, ControlCommand.CANCEL]:
            return self.stop()
        
        return False
    
    def _notify_state_change(self, event: str, task_id: UUID) -> None:
        if self._on_state_change:
            try:
                self._on_state_change(event, task_id)
            except Exception as e:
                logger.warning(f"状态变更回调失败: {e}")
