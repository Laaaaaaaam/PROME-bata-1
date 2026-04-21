"""
状态管理器

管理任务执行状态、断点续接和状态持久化
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID
import logging
import threading

from .types import (
    ExecutionState,
    TaskStatus,
    TaskDescription,
    OperationPlan,
    ScreenInfo,
    LogEntry,
    ProgressInfo,
)

logger = logging.getLogger(__name__)


class StateManager:
    """状态管理器"""
    
    VALID_TRANSITIONS: Dict[TaskStatus, set] = {
        TaskStatus.PENDING: {TaskStatus.RUNNING, TaskStatus.CANCELLED},
        TaskStatus.RUNNING: {TaskStatus.PAUSED, TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED},
        TaskStatus.PAUSED: {TaskStatus.RUNNING, TaskStatus.CANCELLED},
        TaskStatus.COMPLETED: set(),
        TaskStatus.FAILED: {TaskStatus.PENDING, TaskStatus.RUNNING},
        TaskStatus.CANCELLED: set(),
    }
    
    def __init__(self, checkpoint_dir: str = "data/checkpoints"):
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        
        self._states: Dict[str, ExecutionState] = {}
        self._tasks: Dict[str, TaskDescription] = {}
        self._plans: Dict[str, OperationPlan] = {}
        self._snapshots: Dict[str, List[ScreenInfo]] = {}
        self._logs: Dict[str, List[LogEntry]] = {}
        
        self._lock = threading.RLock()
        
        self._listeners: List[callable] = []
    
    def register_listener(self, listener: callable) -> None:
        self._listeners.append(listener)
    
    def unregister_listener(self, listener: callable) -> None:
        if listener in self._listeners:
            self._listeners.remove(listener)
    
    def _notify_listeners(self, event_type: str, data: Dict[str, Any]) -> None:
        for listener in self._listeners:
            try:
                listener(event_type, data)
            except Exception as e:
                logger.warning(f"监听器回调失败: {e}")
    
    def create_state(self, task: TaskDescription) -> ExecutionState:
        with self._lock:
            state = ExecutionState(
                task_id=task.task_id,
                status=TaskStatus.PENDING,
                current_step=0,
                total_steps=0,
            )
            
            self._states[str(task.task_id)] = state
            self._tasks[str(task.task_id)] = task
            self._logs[str(task.task_id)] = []
            self._snapshots[str(task.task_id)] = []
            
            self._notify_listeners("state_created", {
                "task_id": str(task.task_id),
                "state": state.to_dict(),
            })
            
            logger.info(f"创建任务状态: {task.task_id}")
            return state
    
    def get_state(self, task_id: UUID) -> Optional[ExecutionState]:
        with self._lock:
            return self._states.get(str(task_id))
    
    def update_state(
        self,
        task_id: UUID,
        status: Optional[TaskStatus] = None,
        current_step: Optional[int] = None,
        total_steps: Optional[int] = None,
        progress_percent: Optional[float] = None,
        error: Optional[str] = None,
        checkpoint_data: Optional[Dict[str, Any]] = None,
    ) -> Optional[ExecutionState]:
        with self._lock:
            state = self._states.get(str(task_id))
            if state is None:
                return None
            
            if status is not None:
                valid_targets = self.VALID_TRANSITIONS.get(state.status, set())
                if status not in valid_targets and status != state.status:
                    logger.warning(
                        f"非法状态转换: {state.status.value} -> {status.value} "
                        f"(task_id={task_id})"
                    )
                    return state
                state.status = status
            
            if current_step is not None:
                state.current_step = current_step
            
            if total_steps is not None:
                state.total_steps = total_steps
            
            if progress_percent is not None:
                state.progress_percent = progress_percent
            elif state.total_steps > 0:
                state.progress_percent = (state.current_step / state.total_steps) * 100
            
            if error is not None:
                state.error_count += 1
                state.last_error = error
            
            if checkpoint_data is not None:
                state.checkpoint_data.update(checkpoint_data)
            
            state.updated_at = datetime.utcnow()
            
            if status == TaskStatus.COMPLETED:
                state.completed_at = datetime.utcnow()
            
            self._notify_listeners("state_updated", {
                "task_id": str(task_id),
                "state": state.to_dict(),
            })
            
            return state
    
    def get_task(self, task_id: UUID) -> Optional[TaskDescription]:
        with self._lock:
            return self._tasks.get(str(task_id))
    
    def set_plan(self, task_id: UUID, plan: OperationPlan) -> None:
        with self._lock:
            self._plans[str(task_id)] = plan
            
            state = self._states.get(str(task_id))
            if state:
                state.total_steps = len(plan.steps)
            
            self._notify_listeners("plan_set", {
                "task_id": str(task_id),
                "plan": plan.to_dict(),
            })
    
    def get_plan(self, task_id: UUID) -> Optional[OperationPlan]:
        with self._lock:
            return self._plans.get(str(task_id))
    
    def add_snapshot(self, task_id: UUID, snapshot: ScreenInfo) -> None:
        with self._lock:
            if str(task_id) not in self._snapshots:
                self._snapshots[str(task_id)] = []
            self._snapshots[str(task_id)].append(snapshot)
            
            self._notify_listeners("snapshot_added", {
                "task_id": str(task_id),
                "snapshot": snapshot.to_dict(),
            })
    
    def get_snapshots(self, task_id: UUID) -> List[ScreenInfo]:
        with self._lock:
            return self._snapshots.get(str(task_id), [])
    
    def add_log(self, task_id: UUID, entry: LogEntry) -> None:
        with self._lock:
            if str(task_id) not in self._logs:
                self._logs[str(task_id)] = []
            self._logs[str(task_id)].append(entry)
            
            self._notify_listeners("log_added", {
                "task_id": str(task_id),
                "entry": entry.to_dict(),
            })
    
    def get_logs(self, task_id: UUID, limit: int = 100) -> List[LogEntry]:
        with self._lock:
            logs = self._logs.get(str(task_id), [])
            return logs[-limit:]
    
    def get_progress(self, task_id: UUID) -> Optional[ProgressInfo]:
        with self._lock:
            state = self._states.get(str(task_id))
            if state is None:
                return None
            
            return ProgressInfo(
                current=state.current_step,
                total=state.total_steps,
                percent=state.progress_percent,
                stage=state.status.value,
                message=state.last_error or "",
            )
    
    def save_checkpoint(self, task_id: UUID) -> str:
        with self._lock:
            state = self._states.get(str(task_id))
            task = self._tasks.get(str(task_id))
            plan = self._plans.get(str(task_id))
            
            if state is None or task is None:
                raise ValueError(f"任务不存在: {task_id}")
            
            checkpoint = {
                "task": task.to_dict(),
                "state": state.to_dict(),
                "plan": plan.to_dict() if plan else None,
                "snapshots": [s.to_dict() for s in self._snapshots.get(str(task_id), [])],
                "logs": [l.to_dict() for l in self._logs.get(str(task_id), [])],
                "saved_at": datetime.utcnow().isoformat(),
            }
            
            checkpoint_file = self.checkpoint_dir / f"{task_id}.json"
            with open(checkpoint_file, 'w', encoding='utf-8') as f:
                json.dump(checkpoint, f, indent=2, ensure_ascii=False)
            
            logger.info(f"检查点已保存: {checkpoint_file}")
            return str(checkpoint_file)
    
    def load_checkpoint(self, task_id: UUID) -> bool:
        checkpoint_file = self.checkpoint_dir / f"{task_id}.json"
        
        if not checkpoint_file.exists():
            logger.warning(f"检查点文件不存在: {checkpoint_file}")
            return False
        
        with self._lock:
            with open(checkpoint_file, 'r', encoding='utf-8') as f:
                checkpoint = json.load(f)
            
            task = TaskDescription.from_dict(checkpoint["task"])
            state_dict = checkpoint["state"]
            
            state = ExecutionState(
                task_id=UUID(state_dict["task_id"]),
                status=TaskStatus(state_dict["status"]),
                current_step=state_dict["current_step"],
                total_steps=state_dict["total_steps"],
                progress_percent=state_dict["progress_percent"],
                error_count=state_dict["error_count"],
                last_error=state_dict.get("last_error"),
                checkpoint_data=state_dict.get("checkpoint_data", {}),
            )
            
            self._tasks[str(task_id)] = task
            self._states[str(task_id)] = state
            
            if checkpoint.get("plan"):
                self._plans[str(task_id)] = OperationPlan.from_dict(checkpoint["plan"])
            
            self._snapshots[str(task_id)] = [
                ScreenInfo(**s) for s in checkpoint.get("snapshots", [])
            ]
            
            self._logs[str(task_id)] = [
                LogEntry(**l) for l in checkpoint.get("logs", [])
            ]
            
            logger.info(f"检查点已加载: {task_id}")
            return True
    
    def list_checkpoints(self) -> List[Dict[str, Any]]:
        checkpoints = []
        
        for checkpoint_file in self.checkpoint_dir.glob("*.json"):
            try:
                with open(checkpoint_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                checkpoints.append({
                    "task_id": checkpoint_file.stem,
                    "saved_at": data.get("saved_at"),
                    "status": data.get("state", {}).get("status"),
                    "progress": data.get("state", {}).get("progress_percent", 0),
                })
            except Exception as e:
                logger.warning(f"读取检查点失败: {checkpoint_file}: {e}")
        
        return checkpoints
    
    def delete_checkpoint(self, task_id: UUID) -> bool:
        checkpoint_file = self.checkpoint_dir / f"{task_id}.json"
        
        if checkpoint_file.exists():
            checkpoint_file.unlink()
            logger.info(f"检查点已删除: {task_id}")
            return True
        
        return False
    
    def get_tracked_task_count(self) -> int:
        """获取跟踪的任务数量，避免访问私有_states"""
        return len(self._states)

    def clear_all(self) -> None:
        with self._lock:
            self._states.clear()
            self._tasks.clear()
            self._plans.clear()
            self._snapshots.clear()
            self._logs.clear()
            
            self._notify_listeners("cleared", {})
