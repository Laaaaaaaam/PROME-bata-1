"""
状态追踪器

实时追踪任务执行状态
"""

import time
from collections import deque
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
from uuid import UUID
import logging
import threading

from ..core.types import TaskStatus, ExecutionState, ProgressInfo

logger = logging.getLogger(__name__)


class StatusTracker:
    """状态追踪器"""
    
    def __init__(self, history_size: int = 100):
        self.history_size = history_size
        self._state_history: Dict[str, deque] = {}
        self._current_states: Dict[str, ExecutionState] = {}
        self._listeners: List[Callable] = []
        self._lock = threading.RLock()
    
    def register_listener(self, listener: Callable) -> None:
        with self._lock:
            self._listeners.append(listener)
    
    def unregister_listener(self, listener: Callable) -> None:
        with self._lock:
            if listener in self._listeners:
                self._listeners.remove(listener)
    
    def _notify_listeners(self, event: str, data: Dict[str, Any]) -> None:
        with self._lock:
            listeners = list(self._listeners)
        for listener in listeners:
            try:
                listener(event, data)
            except Exception as e:
                logger.warning(f"监听器回调失败: {e}")
    
    def update_state(self, state: ExecutionState) -> None:
        task_id = str(state.task_id)
        
        with self._lock:
            self._current_states[task_id] = state
            
            if task_id not in self._state_history:
                self._state_history[task_id] = deque(maxlen=self.history_size)
            
            self._state_history[task_id].append({
                "timestamp": datetime.utcnow().isoformat(),
                "status": state.status.value,
                "step": state.current_step,
                "progress": state.progress_percent,
            })
        
        self._notify_listeners("state_updated", {
            "task_id": task_id,
            "state": state.to_dict(),
        })
    
    def get_state(self, task_id: UUID) -> Optional[ExecutionState]:
        with self._lock:
            return self._current_states.get(str(task_id))
    
    def get_history(
        self,
        task_id: UUID,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            history = self._state_history.get(str(task_id), deque())
            return list(history)[-limit:]
    
    def get_all_active_tasks(self) -> List[Dict[str, Any]]:
        active = []
        
        with self._lock:
            for task_id, state in self._current_states.items():
                if state.status in [TaskStatus.PENDING, TaskStatus.RUNNING, TaskStatus.PAUSED]:
                    active.append({
                        "task_id": task_id,
                        "status": state.status.value,
                        "progress": state.progress_percent,
                        "current_step": state.current_step,
                        "total_steps": state.total_steps,
                    })
        
        return active
    
    def get_statistics(self) -> Dict[str, Any]:
        stats = {
            "total_tasks": len(self._current_states),
            "by_status": {},
            "average_progress": 0.0,
        }
        
        with self._lock:
            for state in self._current_states.values():
                status = state.status.value
                stats["by_status"][status] = stats["by_status"].get(status, 0) + 1
            
            if self._current_states:
                total_progress = sum(s.progress_percent for s in self._current_states.values())
                stats["average_progress"] = total_progress / len(self._current_states)
        
        return stats
    
    def clear_task(self, task_id: UUID) -> None:
        task_id_str = str(task_id)
        
        with self._lock:
            if task_id_str in self._current_states:
                del self._current_states[task_id_str]
            
            if task_id_str in self._state_history:
                del self._state_history[task_id_str]
        
        self._notify_listeners("task_cleared", {"task_id": task_id_str})
    
    def clear_all(self) -> None:
        with self._lock:
            self._current_states.clear()
            self._state_history.clear()
        
        self._notify_listeners("all_cleared", {})
    
    def get_progress_info(self, task_id: UUID) -> Optional[ProgressInfo]:
        state = self.get_state(task_id)
        
        if state is None:
            return None
        
        return ProgressInfo(
            current=state.current_step,
            total=state.total_steps,
            percent=state.progress_percent,
            stage=state.status.value,
            message=state.last_error or "",
        )
    
    def estimate_remaining_time(
        self,
        task_id: UUID,
        avg_step_time: float = 2.0,
    ) -> Optional[float]:
        state = self.get_state(task_id)
        
        if state is None or state.total_steps == 0:
            return None
        
        remaining_steps = state.total_steps - state.current_step
        
        history = self.get_history(task_id, limit=10)
        
        if len(history) >= 2:
            times = []
            for i in range(1, len(history)):
                t1 = datetime.fromisoformat(history[i-1]["timestamp"])
                t2 = datetime.fromisoformat(history[i]["timestamp"])
                times.append((t2 - t1).total_seconds())
            
            if times:
                avg_step_time = sum(times) / len(times)
        
        return remaining_steps * avg_step_time
