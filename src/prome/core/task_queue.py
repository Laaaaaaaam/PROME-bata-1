"""
任务队列管理模块
实现优先级队列、依赖关系管理和任务调度
"""
import asyncio
import heapq
import threading
from typing import Dict, List, Optional, Set, Tuple, Any
from datetime import datetime
from collections import defaultdict
import logging

from .async_schemas import (
    AsyncTask, TaskPriority, TaskStatus, TaskDependency
)

logger = logging.getLogger(__name__)


class PriorityTaskQueue:
    """
    优先级任务队列
    使用堆结构实现高效的优先级排序
    """
    
    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self._heap: List[Tuple[int, datetime, AsyncTask]] = []
        self._task_map: Dict[str, AsyncTask] = {}
        self._lock = threading.Lock()
        self._not_empty = threading.Condition(self._lock)
        
        self._counter = 0
        self._stats = {
            "total_enqueued": 0,
            "total_dequeued": 0,
            "current_size": 0,
            "max_size_reached": 0
        }
    
    def enqueue(self, task: AsyncTask) -> bool:
        """
        将任务加入队列
        
        Args:
            task: 异步任务
            
        Returns:
            是否成功加入
        """
        with self._lock:
            if len(self._heap) >= self.max_size:
                logger.warning(f"任务队列已满，无法加入任务: {task.task_id}")
                return False
            
            priority_value = task.priority.value
            self._counter += 1
            
            heapq.heappush(
                self._heap,
                (priority_value, task.created_at, self._counter, task)
            )
            
            self._task_map[str(task.task_id)] = task
            self._stats["total_enqueued"] += 1
            self._stats["current_size"] = len(self._heap)
            self._stats["max_size_reached"] = max(
                self._stats["max_size_reached"],
                len(self._heap)
            )
            
            self._not_empty.notify()
            
            logger.debug(f"任务入队: {task.task_id}, 优先级: {task.priority.name}")
            return True
    
    def dequeue(self, timeout: float = 1.0) -> Optional[AsyncTask]:
        """
        从队列取出最高优先级任务
        
        Args:
            timeout: 超时时间
            
        Returns:
            任务或None
        """
        with self._not_empty:
            if not self._heap:
                self._not_empty.wait(timeout)
            
            if not self._heap:
                return None
            
            _, _, _, task = heapq.heappop(self._heap)
            del self._task_map[str(task.task_id)]
            
            self._stats["total_dequeued"] += 1
            self._stats["current_size"] = len(self._heap)
            
            logger.debug(f"任务出队: {task.task_id}")
            return task
    
    def peek(self) -> Optional[AsyncTask]:
        """查看队列头部任务但不移除"""
        with self._lock:
            if self._heap:
                return self._heap[0][3]
            return None
    
    def remove(self, task_id: str) -> Optional[AsyncTask]:
        """移除指定任务"""
        with self._lock:
            if task_id in self._task_map:
                task = self._task_map[task_id]
                self._heap = [
                    item for item in self._heap
                    if str(item[3].task_id) != task_id
                ]
                heapq.heapify(self._heap)
                del self._task_map[task_id]
                self._stats["current_size"] = len(self._heap)
                return task
            return None
    
    def get_task(self, task_id: str) -> Optional[AsyncTask]:
        """获取指定任务"""
        with self._lock:
            return self._task_map.get(task_id)
    
    def size(self) -> int:
        """获取队列大小"""
        with self._lock:
            return len(self._heap)
    
    def is_empty(self) -> bool:
        """队列是否为空"""
        with self._lock:
            return len(self._heap) == 0
    
    def clear(self) -> None:
        """清空队列"""
        with self._lock:
            self._heap.clear()
            self._task_map.clear()
            self._stats["current_size"] = 0
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self._lock:
            return {
                **self._stats,
                "max_size": self.max_size
            }


class DependencyResolver:
    """
    任务依赖解析器
    管理任务之间的依赖关系，确保正确的执行顺序
    """
    
    def __init__(self):
        self._dependency_graph: Dict[str, Set[str]] = defaultdict(set)
        self._reverse_graph: Dict[str, Set[str]] = defaultdict(set)
        self._completed_tasks: Set[str] = set()
        self._failed_tasks: Set[str] = set()
        self._lock = threading.Lock()
        
        self._stats = {
            "total_dependencies": 0,
            "resolved_dependencies": 0,
            "blocked_tasks": 0
        }
    
    def add_task(self, task: AsyncTask) -> None:
        """添加任务及其依赖关系"""
        with self._lock:
            task_id_str = str(task.task_id)
            
            for dep in task.dependencies:
                dep_id_str = str(dep.depends_on_task_id)
                self._dependency_graph[task_id_str].add(dep_id_str)
                self._reverse_graph[dep_id_str].add(task_id_str)
                self._stats["total_dependencies"] += 1
    
    def mark_completed(self, task_id: str) -> List[str]:
        """
        标记任务完成，返回可以被解除阻塞的任务列表
        
        Args:
            task_id: 完成的任务ID
            
        Returns:
            被解除阻塞的任务ID列表
        """
        with self._lock:
            self._completed_tasks.add(task_id)
            
            unblocked = []
            for dependent_task_id in self._reverse_graph.get(task_id, set()):
                if self._can_execute(dependent_task_id):
                    unblocked.append(dependent_task_id)
                    self._stats["resolved_dependencies"] += len(
                        self._dependency_graph.get(dependent_task_id, set())
                    )
            
            return unblocked
    
    def mark_failed(self, task_id: str) -> List[str]:
        """
        标记任务失败，返回需要被取消的依赖任务列表
        
        Args:
            task_id: 失败的任务ID
            
        Returns:
            需要取消的任务ID列表
        """
        with self._lock:
            self._failed_tasks.add(task_id)
            
            to_cancel = []
            for dependent_task_id in self._reverse_graph.get(task_id, set()):
                if self._has_required_dependency_failed(dependent_task_id):
                    to_cancel.append(dependent_task_id)
            
            return to_cancel
    
    def _can_execute(self, task_id: str) -> bool:
        """检查任务是否可以执行"""
        for dep_id in self._dependency_graph.get(task_id, set()):
            if dep_id not in self._completed_tasks:
                return False
        return True
    
    def _has_required_dependency_failed(self, task_id: str) -> bool:
        """检查是否有必需的依赖已失败"""
        for dep_id in self._dependency_graph.get(task_id, set()):
            if dep_id in self._failed_tasks:
                return True
        return False
    
    def is_ready(self, task: AsyncTask) -> bool:
        """检查任务是否准备好执行"""
        with self._lock:
            task_id_str = str(task.task_id)
            return self._can_execute(task_id_str)
    
    def get_blocked_tasks(self) -> List[str]:
        """获取所有被阻塞的任务"""
        with self._lock:
            blocked = []
            for task_id in self._dependency_graph:
                if task_id not in self._completed_tasks and not self._can_execute(task_id):
                    blocked.append(task_id)
            return blocked
    
    def get_dependents(self, task_id: str) -> Set[str]:
        """获取依赖于指定任务的所有任务"""
        with self._lock:
            return self._reverse_graph.get(task_id, set()).copy()
    
    def get_dependencies(self, task_id: str) -> Set[str]:
        """获取指定任务的所有依赖"""
        with self._lock:
            return self._dependency_graph.get(task_id, set()).copy()
    
    def clear(self) -> None:
        """清空所有依赖关系"""
        with self._lock:
            self._dependency_graph.clear()
            self._reverse_graph.clear()
            self._completed_tasks.clear()
            self._failed_tasks.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self._lock:
            return {
                **self._stats,
                "completed_tasks": len(self._completed_tasks),
                "failed_tasks": len(self._failed_tasks),
                "pending_tasks": len(self._dependency_graph) - len(self._completed_tasks)
            }


class TaskScheduler:
    """
    任务调度器
    协调优先级队列和依赖解析，实现智能任务调度
    """
    
    def __init__(
        self,
        max_queue_size: int = 10000,
        enable_priority: bool = True,
        enable_dependencies: bool = True
    ):
        self.enable_priority = enable_priority
        self.enable_dependencies = enable_dependencies
        
        self.priority_queue = PriorityTaskQueue(max_size=max_queue_size)
        self.dependency_resolver = DependencyResolver() if enable_dependencies else None
        
        self._waiting_tasks: Dict[str, AsyncTask] = {}
        self._lock = threading.Lock()
        
        self._stats = {
            "scheduled_tasks": 0,
            "ready_tasks": 0,
            "waiting_tasks": 0
        }
    
    def submit(self, task: AsyncTask) -> bool:
        """
        提交任务到调度器
        
        Args:
            task: 异步任务
            
        Returns:
            是否成功提交
        """
        with self._lock:
            if self.enable_dependencies and task.dependencies:
                self.dependency_resolver.add_task(task)
                
                if not self.dependency_resolver.is_ready(task):
                    task.status = TaskStatus.WAITING_DEPENDENCIES
                    self._waiting_tasks[str(task.task_id)] = task
                    self._stats["waiting_tasks"] += 1
                    logger.info(f"任务等待依赖: {task.task_id}")
                    return True
            
            task.status = TaskStatus.QUEUED
            success = self.priority_queue.enqueue(task)
            
            if success:
                self._stats["scheduled_tasks"] += 1
                self._stats["ready_tasks"] = self.priority_queue.size()
            
            return success
    
    def get_next_task(self, timeout: float = 1.0) -> Optional[AsyncTask]:
        """
        获取下一个可执行的任务
        
        Args:
            timeout: 超时时间
            
        Returns:
            任务或None
        """
        return self.priority_queue.dequeue(timeout)
    
    def notify_task_completed(self, task_id: str) -> List[AsyncTask]:
        """
        通知任务完成，处理依赖关系
        
        Args:
            task_id: 完成的任务ID
            
        Returns:
            被解除阻塞的任务列表
        """
        unblocked_tasks = []
        
        if self.enable_dependencies and self.dependency_resolver:
            unblocked_ids = self.dependency_resolver.mark_completed(task_id)
            
            with self._lock:
                for tid in unblocked_ids:
                    if tid in self._waiting_tasks:
                        task = self._waiting_tasks.pop(tid)
                        task.status = TaskStatus.QUEUED
                        self.priority_queue.enqueue(task)
                        unblocked_tasks.append(task)
                        self._stats["waiting_tasks"] -= 1
                        self._stats["scheduled_tasks"] += 1
        
        return unblocked_tasks
    
    def notify_task_failed(self, task_id: str) -> List[AsyncTask]:
        """
        通知任务失败，处理依赖关系
        
        Args:
            task_id: 失败的任务ID
            
        Returns:
            需要取消的任务列表
        """
        cancelled_tasks = []
        
        if self.enable_dependencies and self.dependency_resolver:
            cancelled_ids = self.dependency_resolver.mark_failed(task_id)
            
            with self._lock:
                for tid in cancelled_ids:
                    if tid in self._waiting_tasks:
                        task = self._waiting_tasks.pop(tid)
                        task.status = TaskStatus.CANCELLED
                        task.error = "依赖任务失败"
                        cancelled_tasks.append(task)
                        self._stats["waiting_tasks"] -= 1
        
        return cancelled_tasks
    
    def cancel_task(self, task_id: str) -> Optional[AsyncTask]:
        """取消任务"""
        with self._lock:
            task = self.priority_queue.remove(task_id)
            if task:
                task.status = TaskStatus.CANCELLED
                return task
            
            if task_id in self._waiting_tasks:
                task = self._waiting_tasks.pop(task_id)
                task.status = TaskStatus.CANCELLED
                self._stats["waiting_tasks"] -= 1
                return task
            
            return None
    
    def get_queue_size(self) -> int:
        """获取队列大小"""
        return self.priority_queue.size()
    
    def get_waiting_count(self) -> int:
        """获取等待任务数量"""
        with self._lock:
            return len(self._waiting_tasks)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = {
            **self._stats,
            "queue_size": self.priority_queue.size(),
            "waiting_tasks": len(self._waiting_tasks)
        }
        
        if self.dependency_resolver:
            stats["dependency_stats"] = self.dependency_resolver.get_stats()
        
        return stats
    
    def clear(self) -> None:
        """清空调度器"""
        with self._lock:
            self.priority_queue.clear()
            self._waiting_tasks.clear()
            if self.dependency_resolver:
                self.dependency_resolver.clear()
