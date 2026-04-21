"""
任务管理器

提供多任务队列管理、任务优先级设置、任务历史记录等功能
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
import json
import uuid
import logging
from pathlib import Path
from enum import Enum

logger = logging.getLogger(__name__)


class TaskPriority(Enum):
    """任务优先级"""
    LOW = 0
    NORMAL = 1
    HIGH = 2
    URGENT = 3


class TaskStatus(Enum):
    """任务状态"""
    QUEUED = "queued"
    READY = "ready"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    STOPPED = "stopped"


@dataclass
class TaskRecord:
    """任务记录"""
    task_id: str
    title: str
    status: TaskStatus
    created_at: datetime
    priority: TaskPriority = TaskPriority.NORMAL
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'task_id': self.task_id,
            'title': self.title,
            'status': self.status.value,
            'priority': self.priority.value,
            'created_at': self.created_at.isoformat(),
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'error_message': self.error_message,
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TaskRecord':
        return cls(
            task_id=data['task_id'],
            title=data['title'],
            status=TaskStatus(data['status']),
            created_at=datetime.fromisoformat(data['created_at']),
            priority=TaskPriority(data.get('priority', 1)),
            started_at=datetime.fromisoformat(data['started_at']) if data.get('started_at') else None,
            completed_at=datetime.fromisoformat(data['completed_at']) if data.get('completed_at') else None,
            error_message=data.get('error_message'),
            metadata=data.get('metadata', {})
        )


class TaskManager:
    """
    任务管理器
    
    功能：
    - 多任务队列管理
    - 任务优先级设置
    - 任务历史记录查看
    - 任务持久化
    - 批量操作支持
    """
    
    def __init__(self, storage_path: Optional[str] = None, max_history: int = 100):
        """
        初始化任务管理器
        
        Args:
            storage_path: 历史任务存储路径
            max_history: 最大历史记录数
        """
        self._tasks: Dict[str, TaskRecord] = {}
        self._queue: List[str] = []  # 任务ID队列
        self._history: List[str] = []  # 已完成任务ID
        self._current_task_id: Optional[str] = None
        self._storage_path = Path(storage_path) if storage_path else None
        self._max_history = max_history
        
        # 加载历史
        if self._storage_path:
            self._load_history()
    
    def submit_task(
        self,
        title: str,
        priority: TaskPriority = TaskPriority.NORMAL,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        提交任务到队列
        
        Args:
            title: 任务标题
            priority: 任务优先级
            metadata: 任务元数据
            
        Returns:
            str: 任务ID
        """
        task_id = str(uuid.uuid4())[:8]
        
        record = TaskRecord(
            task_id=task_id,
            title=title,
            status=TaskStatus.QUEUED,
            created_at=datetime.now(),
            priority=priority,
            metadata=metadata or {}
        )
        
        self._tasks[task_id] = record
        
        # 按优先级插入队列
        self._insert_by_priority(task_id)
        
        logger.info(f"任务已提交: {task_id} - {title}")
        return task_id
    
    def _insert_by_priority(self, task_id: str):
        """按优先级插入队列"""
        task = self._tasks[task_id]
        
        # 找到合适的位置插入
        insert_pos = len(self._queue)
        for i, existing_id in enumerate(self._queue):
            existing_task = self._tasks.get(existing_id)
            if existing_task and task.priority.value > existing_task.priority.value:
                insert_pos = i
                break
        
        self._queue.insert(insert_pos, task_id)
    
    def get_next_task(self) -> Optional[str]:
        """
        获取下一个待执行任务
        
        Returns:
            Optional[str]: 任务ID，如果队列为空则返回None
        """
        if self._queue:
            task_id = self._queue.pop(0)
            task = self._tasks[task_id]
            task.status = TaskStatus.READY
            self._current_task_id = task_id
            return task_id
        return None
    
    def start_task(self, task_id: str):
        """标记任务开始执行"""
        if task_id in self._tasks:
            self._tasks[task_id].status = TaskStatus.RUNNING
            self._tasks[task_id].started_at = datetime.now()
            self._current_task_id = task_id
    
    def complete_task(self, task_id: str, error_message: Optional[str] = None):
        """标记任务完成"""
        if task_id in self._tasks:
            task = self._tasks[task_id]
            task.status = TaskStatus.FAILED if error_message else TaskStatus.COMPLETED
            task.completed_at = datetime.now()
            task.error_message = error_message
            
            self._history.append(task_id)
            self._current_task_id = None
            
            # 限制历史记录长度
            if len(self._history) > self._max_history:
                old_ids = self._history[:-self._max_history]
                self._history = self._history[-self._max_history:]
                
                # 清理旧任务记录
                for old_id in old_ids:
                    self._tasks.pop(old_id, None)
            
            # 保存历史
            self._save_history()
    
    def pause_task(self, task_id: str):
        """暂停任务"""
        if task_id in self._tasks:
            self._tasks[task_id].status = TaskStatus.PAUSED
    
    def resume_task(self, task_id: str):
        """恢复任务"""
        if task_id in self._tasks:
            self._tasks[task_id].status = TaskStatus.RUNNING
    
    def stop_task(self, task_id: str):
        """停止任务"""
        if task_id in self._tasks:
            self._tasks[task_id].status = TaskStatus.STOPPED
            self._tasks[task_id].completed_at = datetime.now()
            self._history.append(task_id)
            self._current_task_id = None
    
    def get_task(self, task_id: str) -> Optional[TaskRecord]:
        """获取任务记录"""
        return self._tasks.get(task_id)
    
    def get_current_task(self) -> Optional[TaskRecord]:
        """获取当前任务"""
        if self._current_task_id:
            return self._tasks.get(self._current_task_id)
        return None
    
    def get_queue_status(self) -> Dict[str, Any]:
        """获取队列状态"""
        status_counts = {s.value: 0 for s in TaskStatus}
        
        for task in self._tasks.values():
            status_counts[task.status.value] += 1
        
        return {
            'total': len(self._tasks),
            'queued': len(self._queue),
            'current': self._current_task_id,
            'history': len(self._history),
            'by_status': status_counts
        }
    
    def get_queue_tasks(self) -> List[TaskRecord]:
        """获取队列中的任务（按优先级排序）"""
        return [self._tasks[tid] for tid in self._queue if tid in self._tasks]
    
    def get_history_tasks(self, limit: int = 20) -> List[TaskRecord]:
        """获取历史任务"""
        result = []
        for tid in reversed(self._history):
            if tid in self._tasks:
                result.append(self._tasks[tid])
            if len(result) >= limit:
                break
        return result
    
    def remove_task(self, task_id: str) -> bool:
        """
        从队列中移除任务
        
        Args:
            task_id: 任务ID
            
        Returns:
            bool: 是否成功移除
        """
        if task_id in self._queue:
            self._queue.remove(task_id)
            self._tasks.pop(task_id, None)
            return True
        return False
    
    def clear_queue(self):
        """清空队列"""
        self._queue.clear()
    
    def clear_history(self):
        """清空历史"""
        self._history.clear()
        self._save_history()
    
    def _load_history(self):
        """从文件加载历史任务"""
        try:
            if self._storage_path and self._storage_path.exists():
                with open(self._storage_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                for task_data in data.get('tasks', []):
                    task = TaskRecord.from_dict(task_data)
                    self._tasks[task.task_id] = task
                    if task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.STOPPED]:
                        self._history.append(task.task_id)
                
                logger.info(f"已加载{len(self._tasks)}个历史任务")
        except Exception as e:
            logger.error(f"加载历史任务失败: {e}")
    
    def _save_history(self):
        """保存历史任务到文件"""
        if not self._storage_path:
            return
        
        try:
            tasks_to_save = [
                self._tasks[tid].to_dict()
                for tid in self._history
                if tid in self._tasks
            ]
            
            self._storage_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self._storage_path, 'w', encoding='utf-8') as f:
                json.dump({'tasks': tasks_to_save}, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存历史任务失败: {e}")
    
    @property
    def current_task_id(self) -> Optional[str]:
        """获取当前任务ID"""
        return self._current_task_id
