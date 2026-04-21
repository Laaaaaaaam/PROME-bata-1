"""
异步任务编排器
实现完整的异步任务调度、执行和监控功能
"""
import asyncio
import threading
import time
from typing import Dict, List, Optional, Any, Callable, Awaitable, Union
from datetime import datetime
from concurrent.futures import Future
import logging
import traceback

from .async_schemas import (
    AsyncTask, TaskPriority, TaskStatus, TaskType,
    TaskResult, TaskDependency, RetryPolicy,
    SchedulerConfig, TaskSubmission
)
from .task_queue import TaskScheduler
from .resource_pool import ResourcePoolManager, DynamicPool, get_pool_manager
from .performance_monitor import PerformanceMonitor
from .exceptions import PromeException

logger = logging.getLogger(__name__)


class AsyncTaskError(PromeException):
    """异步任务相关异常"""
    pass


class AsyncOrchestrator:
    """
    异步任务编排器
    
    核心功能：
    1. 任务提交与调度
    2. 优先级队列管理
    3. 依赖关系解析
    4. 失败重试机制
    5. 并发控制
    6. 资源池管理
    7. 性能监控
    """
    
    def __init__(self, config: Optional[SchedulerConfig] = None):
        self.config = config or SchedulerConfig()
        
        self._scheduler = TaskScheduler(
            max_queue_size=self.config.thread_pool_config.queue_size,
            enable_priority=self.config.enable_priority_queue,
            enable_dependencies=self.config.enable_dependency_resolution
        )
        
        self._pool_manager = get_pool_manager()
        self._init_pools()
        
        self._monitor = PerformanceMonitor(
            collection_interval=self.config.metrics_collection_interval
        )
        
        self._tasks: Dict[str, AsyncTask] = {}
        self._results: Dict[str, TaskResult] = {}
        self._active_futures: Dict[str, Future] = {}
        
        self._running = False
        self._dispatcher_thread: Optional[threading.Thread] = None
        self._retry_thread: Optional[threading.Thread] = None
        
        self._retry_queue: List[AsyncTask] = []
        self._lock = threading.Lock()
        self._results_lock = threading.Lock()
        
        self._concurrent_tasks = 0
        self._max_concurrent_reached = 0
        
        self._callbacks: Dict[str, List[Callable]] = {
            "on_task_submitted": [],
            "on_task_started": [],
            "on_task_completed": [],
            "on_task_failed": [],
            "on_task_retried": []
        }
        
        logger.info(
            f"异步编排器初始化完成: "
            f"max_concurrent={self.config.max_concurrent_tasks}, "
            f"priority_queue={self.config.enable_priority_queue}, "
            f"dependencies={self.config.enable_dependency_resolution}"
        )
    
    def _init_pools(self) -> None:
        """初始化资源池"""
        if self.config.thread_pool_config.pool_name not in self._pool_manager._pools:
            self._pool_manager.create_pool(self.config.thread_pool_config)
        if self.config.process_pool_config.pool_name not in self._pool_manager._pools:
            self._pool_manager.create_pool(self.config.process_pool_config)
        logger.info("资源池初始化完成")
    
    def start(self) -> None:
        """启动编排器"""
        if self._running:
            logger.warning("编排器已在运行")
            return
        
        self._running = True
        
        self._dispatcher_thread = threading.Thread(
            target=self._dispatch_loop,
            name="AsyncOrchestrator-Dispatcher",
            daemon=True
        )
        self._dispatcher_thread.start()
        
        if self.config.enable_auto_retry:
            self._retry_thread = threading.Thread(
                target=self._retry_loop,
                name="AsyncOrchestrator-Retry",
                daemon=True
            )
            self._retry_thread.start()
        
        self._monitor.start()
        
        logger.info("异步编排器已启动")
    
    def stop(self, wait: bool = True, timeout: float = 30.0) -> None:
        """停止编排器"""
        self._running = False
        
        if self._dispatcher_thread:
            self._dispatcher_thread.join(timeout=timeout)
        
        if self._retry_thread:
            self._retry_thread.join(timeout=timeout)
        
        self._monitor.stop()
        self._pool_manager.shutdown_all(wait=wait)
        
        logger.info("异步编排器已停止")
    
    def submit(
        self,
        func: Callable,
        *args,
        name: Optional[str] = None,
        priority: TaskPriority = TaskPriority.MEDIUM,
        task_type: TaskType = TaskType.COMPUTE,
        dependencies: Optional[List[str]] = None,
        timeout: Optional[float] = None,
        retry_policy: Optional[RetryPolicy] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> str:
        """
        提交任务
        
        Args:
            func: 执行函数
            *args: 位置参数
            name: 任务名称
            priority: 任务优先级
            task_type: 任务类型
            dependencies: 依赖任务ID列表
            timeout: 超时时间
            retry_policy: 重试策略
            tags: 标签
            metadata: 元数据
            **kwargs: 关键字参数
            
        Returns:
            任务ID
        """
        task = AsyncTask(
            name=name or func.__name__,
            task_type=task_type,
            priority=priority,
            func_name=func.__name__,
            args=list(args),
            kwargs=kwargs,
            timeout=timeout or self.config.default_timeout,
            retry_policy=retry_policy or self.config.default_retry_policy,
            tags=tags or [],
            metadata=metadata or {}
        )
        
        if dependencies:
            for dep_id in dependencies:
                task.dependencies.append(
                    TaskDependency(depends_on_task_id=dep_id)
                )
        
        return self._submit_task(task, func)
    
    async def submit_async(
        self,
        coro: Awaitable,
        name: Optional[str] = None,
        priority: TaskPriority = TaskPriority.MEDIUM,
        task_type: TaskType = TaskType.IO_BOUND,
        dependencies: Optional[List[str]] = None,
        timeout: Optional[float] = None,
        retry_policy: Optional[RetryPolicy] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        提交异步任务
        
        Args:
            coro: 协程对象
            name: 任务名称
            priority: 任务优先级
            task_type: 任务类型
            dependencies: 依赖任务ID列表
            timeout: 超时时间
            retry_policy: 重试策略
            tags: 标签
            metadata: 元数据
            
        Returns:
            任务ID
        """
        task = AsyncTask(
            name=name or "async_task",
            task_type=task_type,
            priority=priority,
            timeout=timeout or self.config.default_timeout,
            retry_policy=retry_policy or self.config.default_retry_policy,
            tags=tags or [],
            metadata=metadata or {}
        )
        
        if dependencies:
            for dep_id in dependencies:
                task.dependencies.append(
                    TaskDependency(depends_on_task_id=dep_id)
                )
        
        return self._submit_async_task(task, coro)
    
    def _submit_task(self, task: AsyncTask, func: Callable) -> str:
        """提交同步任务"""
        with self._lock:
            task_id_str = str(task.task_id)
            self._tasks[task_id_str] = task
            
            task.metadata["_func"] = func
            
            success = self._scheduler.submit(task)
            if not success:
                raise AsyncTaskError(f"无法提交任务: {task_id_str}")
        
        self._monitor.record_task_submitted(task)
        self._execute_callbacks("on_task_submitted", task)
        
        logger.info(f"任务已提交: {task_id_str}, 名称: {task.name}")
        return task_id_str
    
    def _submit_async_task(self, task: AsyncTask, coro: Awaitable) -> str:
        """提交异步任务"""
        with self._lock:
            task_id_str = str(task.task_id)
            self._tasks[task_id_str] = task
            
            task.metadata["_coro"] = coro
            
            success = self._scheduler.submit(task)
            if not success:
                raise AsyncTaskError(f"无法提交任务: {task_id_str}")
        
        self._monitor.record_task_submitted(task)
        self._execute_callbacks("on_task_submitted", task)
        
        logger.info(f"异步任务已提交: {task_id_str}, 名称: {task.name}")
        return task_id_str
    
    def _dispatch_loop(self) -> None:
        """任务分发循环"""
        while self._running:
            try:
                if self._concurrent_tasks >= self.config.max_concurrent_tasks:
                    time.sleep(self.config.scheduling_interval)
                    continue
                
                task = self._scheduler.get_next_task(timeout=0.01)
                if task:
                    self._execute_task(task)
                else:
                    time.sleep(self.config.scheduling_interval)
                
            except Exception as e:
                logger.error(f"任务分发异常: {e}")
                time.sleep(0.01)
    
    def _execute_task(self, task: AsyncTask) -> None:
        """执行任务"""
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.utcnow()
        
        with self._lock:
            self._concurrent_tasks += 1
            self._max_concurrent_reached = max(
                self._max_concurrent_reached,
                self._concurrent_tasks
            )
        
        self._monitor.record_task_started(task)
        self._monitor.update_concurrent_tasks(self._concurrent_tasks)
        self._execute_callbacks("on_task_started", task)
        
        pool = self._pool_manager.select_pool_for_task(task)
        
        try:
            if "_coro" in task.metadata:
                coro = task.metadata["_coro"]
                future = pool.submit_async(task, coro)
            else:
                func = task.metadata.get("_func")
                if not func:
                    raise AsyncTaskError(f"任务缺少执行函数: {task.task_id}")
                
                future = pool.submit(
                    task,
                    func,
                    *task.args,
                    **task.kwargs
                )
            
            with self._lock:
                self._active_futures[str(task.task_id)] = future
            
            future.add_done_callback(
                lambda f: self._on_task_complete(task, f)
            )
            
            logger.debug(f"任务开始执行: {task.task_id}")
            
        except Exception as e:
            self._handle_task_error(task, str(e), traceback.format_exc())
    
    def _on_task_complete(self, task: AsyncTask, future: Future) -> None:
        """任务完成回调"""
        task_id_str = str(task.task_id)
        
        with self._lock:
            self._concurrent_tasks -= 1
            if task_id_str in self._active_futures:
                del self._active_futures[task_id_str]
        
        self._monitor.update_concurrent_tasks(self._concurrent_tasks)
        
        try:
            result = future.result(timeout=0.1)
            self._handle_task_success(task, result)
        except Exception as e:
            self._handle_task_error(task, str(e), traceback.format_exc())
    
    def _handle_task_success(self, task: AsyncTask, result: Any) -> None:
        """处理任务成功"""
        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.utcnow()
        task.result = result
        
        task_result = TaskResult(
            task_id=task.task_id,
            success=True,
            result=result,
            execution_time=task.get_execution_time(),
            retry_count=task.retry_count
        )
        
        with self._results_lock:
            self._results[str(task.task_id)] = task_result
        
        self._scheduler.notify_task_completed(str(task.task_id))
        self._monitor.record_task_completed(task)
        self._execute_callbacks("on_task_completed", task)
        
        logger.info(
            f"任务完成: {task.task_id}, "
            f"耗时: {task.get_execution_time():.2f}s"
        )
    
    def _handle_task_error(
        self,
        task: AsyncTask,
        error: str,
        traceback_str: str
    ) -> None:
        """处理任务错误"""
        task.error = f"{error}\n{traceback_str}"
        
        if task.can_retry():
            task.status = TaskStatus.RETRYING
            task.retry_count += 1
            
            with self._lock:
                self._retry_queue.append(task)
            
            self._monitor.record_task_retried(task)
            self._execute_callbacks("on_task_retried", task)
            
            logger.warning(
                f"任务将重试: {task.task_id}, "
                f"重试次数: {task.retry_count}/{task.retry_policy.max_retries}"
            )
        else:
            task.status = TaskStatus.FAILED
            task.completed_at = datetime.utcnow()
            
            task_result = TaskResult(
                task_id=task.task_id,
                success=False,
                error=task.error,
                execution_time=task.get_execution_time(),
                retry_count=task.retry_count
            )
            
            with self._results_lock:
                self._results[str(task.task_id)] = task_result
            
            self._scheduler.notify_task_failed(str(task.task_id))
            self._monitor.record_task_failed(task, error)
            self._execute_callbacks("on_task_failed", task)
            
            logger.error(f"任务失败: {task.task_id}, 错误: {error}")
    
    def _retry_loop(self) -> None:
        """重试循环"""
        while self._running:
            try:
                with self._lock:
                    if not self._retry_queue:
                        time.sleep(1.0)
                        continue
                    
                    task = self._retry_queue.pop(0)
                
                delay = task.get_next_retry_delay()
                logger.info(f"任务 {task.task_id} 将在 {delay:.2f}s 后重试")
                time.sleep(delay)
                
                task.status = TaskStatus.QUEUED
                self._scheduler.submit(task)
                
            except Exception as e:
                logger.error(f"重试循环异常: {e}")
                time.sleep(0.1)
    
    def get_task(self, task_id: str) -> Optional[AsyncTask]:
        """获取任务"""
        with self._lock:
            return self._tasks.get(task_id)
    
    def get_result(self, task_id: str, timeout: Optional[float] = None) -> Optional[TaskResult]:
        """
        获取任务结果
        
        Args:
            task_id: 任务ID
            timeout: 超时时间（秒）
            
        Returns:
            任务结果
        """
        start_time = time.time()
        
        while True:
            with self._results_lock:
                if task_id in self._results:
                    return self._results[task_id]
            
            if timeout is not None:
                elapsed = time.time() - start_time
                if elapsed >= timeout:
                    return None
            
            time.sleep(0.1)
    
    def wait_for_result(
        self,
        task_id: str,
        timeout: float = 300.0
    ) -> TaskResult:
        """
        等待任务结果
        
        Args:
            task_id: 任务ID
            timeout: 超时时间
            
        Returns:
            任务结果
            
        Raises:
            TimeoutError: 超时
            AsyncTaskError: 任务失败
        """
        result = self.get_result(task_id, timeout)
        
        if result is None:
            raise TimeoutError(f"等待任务结果超时: {task_id}")
        
        if not result.success:
            raise AsyncTaskError(f"任务执行失败: {result.error}")
        
        return result
    
    def cancel(self, task_id: str) -> bool:
        """取消任务"""
        task = self._scheduler.cancel_task(task_id)
        
        if task:
            task.status = TaskStatus.CANCELLED
            logger.info(f"任务已取消: {task_id}")
            return True
        
        with self._lock:
            if task_id in self._active_futures:
                future = self._active_futures[task_id]
                cancelled = future.cancel()
                if cancelled:
                    task = self._tasks.get(task_id)
                    if task:
                        task.status = TaskStatus.CANCELLED
                    logger.info(f"运行中任务已取消: {task_id}")
                return cancelled
        
        return False
    
    def get_status(self) -> Dict[str, Any]:
        """获取编排器状态"""
        with self._lock:
            return {
                "running": self._running,
                "total_tasks": len(self._tasks),
                "active_tasks": self._concurrent_tasks,
                "max_concurrent_reached": self._max_concurrent_reached,
                "queue_size": self._scheduler.get_queue_size(),
                "waiting_tasks": self._scheduler.get_waiting_count(),
                "completed_tasks": len(self._results),
                "scheduler_stats": self._scheduler.get_stats(),
                "pool_stats": self._pool_manager.get_all_stats(),
                "monitor_summary": self._monitor.get_summary()
            }
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """获取性能指标"""
        return self._monitor.get_performance_metrics().model_dump()
    
    def on_task_submitted(self, callback: Callable[[AsyncTask], None]) -> None:
        """注册任务提交回调"""
        self._callbacks["on_task_submitted"].append(callback)
    
    def on_task_completed(self, callback: Callable[[AsyncTask], None]) -> None:
        """注册任务完成回调"""
        self._callbacks["on_task_completed"].append(callback)
    
    def on_task_failed(self, callback: Callable[[AsyncTask], None]) -> None:
        """注册任务失败回调"""
        self._callbacks["on_task_failed"].append(callback)
    
    def _execute_callbacks(self, event: str, task: AsyncTask) -> None:
        """执行回调"""
        for callback in self._callbacks.get(event, []):
            try:
                callback(task)
            except Exception as e:
                logger.error(f"回调执行失败: {e}")


_orchestrator_instance: Optional[AsyncOrchestrator] = None
_orchestrator_lock = threading.Lock()


def get_orchestrator(config: Optional[SchedulerConfig] = None) -> AsyncOrchestrator:
    """获取编排器单例"""
    global _orchestrator_instance
    
    if _orchestrator_instance is None:
        with _orchestrator_lock:
            if _orchestrator_instance is None:
                _orchestrator_instance = AsyncOrchestrator(config)
    
    return _orchestrator_instance
