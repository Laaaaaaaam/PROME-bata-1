"""
资源池管理模块
实现线程池、进程池的动态管理和资源分配
"""
import asyncio
import threading
import multiprocessing
import time
from typing import Dict, List, Optional, Any, Callable
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, Future
from datetime import datetime
from dataclasses import dataclass, field
import logging
import psutil

from .async_schemas import PoolConfig, AsyncTask, TaskType

logger = logging.getLogger(__name__)


@dataclass
class WorkerStats:
    """工作线程/进程统计"""
    worker_id: str
    tasks_completed: int = 0
    tasks_failed: int = 0
    total_time: float = 0.0
    is_busy: bool = False
    current_task_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


class DynamicPool:
    """
    动态资源池
    支持自动扩缩容的线程池/进程池
    """
    
    def __init__(self, config: PoolConfig):
        self.config = config
        self.pool_type = config.pool_type
        
        self._executor: Optional[Any] = None
        self._workers: Dict[str, WorkerStats] = {}
        self._lock = threading.Lock()
        
        self._task_queue: List[AsyncTask] = []
        self._active_tasks: Dict[str, Future] = {}
        
        self._running = False
        self._scale_thread: Optional[threading.Thread] = None
        
        self._stats = {
            "total_tasks_executed": 0,
            "total_tasks_succeeded": 0,
            "total_tasks_failed": 0,
            "current_workers": 0,
            "max_workers_reached": 0,
            "scale_up_events": 0,
            "scale_down_events": 0
        }
        
        self._init_pool()
    
    def _init_pool(self) -> None:
        """初始化资源池"""
        if self.pool_type == "thread":
            self._executor = ThreadPoolExecutor(
                max_workers=self.config.max_workers,
                thread_name_prefix=f"{self.config.pool_name}_worker"
            )
        elif self.pool_type == "process":
            self._executor = ProcessPoolExecutor(
                max_workers=self.config.max_workers
            )
        
        for i in range(self.config.min_workers):
            worker_id = f"{self.config.pool_name}_worker_{i}"
            self._workers[worker_id] = WorkerStats(worker_id=worker_id)
        
        self._stats["current_workers"] = len(self._workers)
        self._stats["max_workers_reached"] = len(self._workers)
        
        if self.config.auto_scale:
            self._start_auto_scaling()
        
        self._running = True
        logger.info(
            f"资源池初始化完成: {self.config.pool_name}, "
            f"类型: {self.pool_type}, "
            f"初始工作数: {len(self._workers)}"
        )
    
    def submit(
        self,
        task: AsyncTask,
        func: Callable,
        *args,
        **kwargs
    ) -> Future:
        """
        提交任务到资源池
        
        Args:
            task: 任务对象
            func: 执行函数
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            Future对象
        """
        future = self._executor.submit(func, *args, **kwargs)
        
        with self._lock:
            self._active_tasks[str(task.task_id)] = future
            self._stats["total_tasks_executed"] += 1
        
        logger.debug(f"任务提交到资源池: {task.task_id}")
        return future
    
    def submit_async(
        self,
        task: AsyncTask,
        coro: Callable
    ) -> Future:
        """
        提交异步任务
        
        Args:
            task: 任务对象
            coro: 协程函数
            
        Returns:
            Future对象
        """
        def run_async():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                return loop.run_until_complete(coro)
            finally:
                loop.close()
        
        return self.submit(task, run_async)
    
    def get_active_count(self) -> int:
        """获取活跃任务数"""
        with self._lock:
            return len([f for f in self._active_tasks.values() if not f.done()])
    
    def get_utilization(self) -> float:
        """获取资源利用率"""
        with self._lock:
            if not self._workers:
                return 0.0
            active_count = self.get_active_count()
            return active_count / len(self._workers)
    
    def _start_auto_scaling(self) -> None:
        """启动自动扩缩容"""
        self._scale_thread = threading.Thread(
            target=self._auto_scale_loop,
            daemon=True
        )
        self._scale_thread.start()
        logger.info("自动扩缩容线程已启动")
    
    def _auto_scale_loop(self) -> None:
        """自动扩缩容循环"""
        while self._running:
            time.sleep(10)
            
            if not self._running:
                break
            
            utilization = self.get_utilization()
            current_workers = len(self._workers)
            
            if utilization > self.config.scale_up_threshold:
                if current_workers < self.config.max_workers:
                    self._scale_up()
            
            elif utilization < self.config.scale_down_threshold:
                if current_workers > self.config.min_workers:
                    self._scale_down()
    
    def _scale_up(self) -> None:
        """扩容"""
        with self._lock:
            current = len(self._workers)
            if current >= self.config.max_workers:
                return
            
            new_count = min(
                current + 2,
                self.config.max_workers
            )
            
            for i in range(current, new_count):
                worker_id = f"{self.config.pool_name}_worker_{i}"
                self._workers[worker_id] = WorkerStats(worker_id=worker_id)
            
            self._stats["current_workers"] = len(self._workers)
            self._stats["max_workers_reached"] = max(
                self._stats["max_workers_reached"],
                len(self._workers)
            )
            self._stats["scale_up_events"] += 1
            
            logger.info(
                f"资源池扩容: {self.config.pool_name}, "
                f"从 {current} 扩展到 {len(self._workers)}"
            )
    
    def _scale_down(self) -> None:
        """缩容"""
        with self._lock:
            current = len(self._workers)
            if current <= self.config.min_workers:
                return
            
            idle_workers = [
                wid for wid, w in self._workers.items()
                if not w.is_busy
            ]
            
            if not idle_workers:
                return
            
            to_remove = min(
                len(idle_workers),
                current - self.config.min_workers
            )
            
            for i in range(to_remove):
                worker_id = idle_workers[i]
                del self._workers[worker_id]
            
            self._stats["current_workers"] = len(self._workers)
            self._stats["scale_down_events"] += 1
            
            logger.info(
                f"资源池缩容: {self.config.pool_name}, "
                f"从 {current} 缩减到 {len(self._workers)}"
            )
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self._lock:
            return {
                **self._stats,
                "pool_type": self.pool_type,
                "active_tasks": self.get_active_count(),
                "utilization": self.get_utilization(),
                "config": self.config.model_dump()
            }
    
    def shutdown(self, wait: bool = True) -> None:
        """关闭资源池"""
        self._running = False
        
        if self._executor:
            self._executor.shutdown(wait=wait)
        
        logger.info(f"资源池已关闭: {self.config.pool_name}")


class ResourcePoolManager:
    """
    资源池管理器
    管理多个资源池，实现智能任务分配
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if hasattr(self, '_initialized'):
            return
        
        self._pools: Dict[str, DynamicPool] = {}
        self._default_configs = {
            "thread": PoolConfig(
                pool_name="default_thread",
                pool_type="thread",
                min_workers=4,
                max_workers=20
            ),
            "process": PoolConfig(
                pool_name="default_process",
                pool_type="process",
                min_workers=2,
                max_workers=8
            ),
            "io": PoolConfig(
                pool_name="io_pool",
                pool_type="thread",
                min_workers=8,
                max_workers=32
            ),
            "compute": PoolConfig(
                pool_name="compute_pool",
                pool_type="process",
                min_workers=2,
                max_workers=multiprocessing.cpu_count()
            )
        }
        
        self._initialized = True
        logger.info("资源池管理器初始化完成")
    
    def create_pool(self, config: PoolConfig) -> DynamicPool:
        """创建资源池"""
        if config.pool_name in self._pools:
            logger.warning(f"资源池已存在: {config.pool_name}")
            return self._pools[config.pool_name]
        
        pool = DynamicPool(config)
        self._pools[config.pool_name] = pool
        logger.info(f"创建资源池: {config.pool_name}")
        return pool
    
    def get_pool(self, pool_name: str) -> Optional[DynamicPool]:
        """获取资源池"""
        return self._pools.get(pool_name)
    
    def get_or_create_pool(
        self,
        pool_type: str = "thread",
        pool_name: Optional[str] = None
    ) -> DynamicPool:
        """获取或创建资源池"""
        if pool_type in self._default_configs:
            config = self._default_configs[pool_type]
            target_pool_name = pool_name if pool_name else config.pool_name
            
            if target_pool_name in self._pools:
                return self._pools[target_pool_name]
            
            if pool_name:
                config = PoolConfig(
                    pool_name=pool_name,
                    **{k: v for k, v in config.model_dump().items() if k != "pool_name"}
                )
            return self.create_pool(config)
        
        if "thread" in self._pools:
            return self._pools["thread"]
        
        config = self._default_configs["thread"]
        return self.create_pool(config)
    
    def select_pool_for_task(self, task: AsyncTask) -> DynamicPool:
        """根据任务类型选择合适的资源池"""
        task_type = task.task_type
        
        if task_type == TaskType.IO_BOUND:
            return self.get_or_create_pool("io")
        elif task_type == TaskType.COMPUTE:
            return self.get_or_create_pool("thread")
        elif task_type == TaskType.LLM_CALL:
            return self.get_or_create_pool("io")
        elif task_type == TaskType.MEMORY_OPERATION:
            return self.get_or_create_pool("thread")
        else:
            return self.get_or_create_pool("thread")
    
    def get_all_stats(self) -> Dict[str, Any]:
        """获取所有资源池统计信息"""
        return {
            name: pool.get_stats()
            for name, pool in self._pools.items()
        }
    
    def shutdown_all(self, wait: bool = True) -> None:
        """关闭所有资源池"""
        for pool in self._pools.values():
            pool.shutdown(wait=wait)
        
        self._pools.clear()
        logger.info("所有资源池已关闭")


class ResourceMonitor:
    """
    资源监控器
    实时监控系统资源使用情况
    """
    
    def __init__(self, collection_interval: float = 5.0):
        self.collection_interval = collection_interval
        self._running = False
        self._monitor_thread: Optional[threading.Thread] = None
        
        self._metrics_history: List[Dict[str, Any]] = []
        self._max_history = 1000
        
        self._lock = threading.Lock()
    
    def start(self) -> None:
        """启动监控"""
        self._running = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True
        )
        self._monitor_thread.start()
        logger.info("资源监控器已启动")
    
    def _monitor_loop(self) -> None:
        """监控循环"""
        while self._running:
            metrics = self._collect_metrics()
            
            with self._lock:
                self._metrics_history.append(metrics)
                if len(self._metrics_history) > self._max_history:
                    self._metrics_history.pop(0)
            
            time.sleep(self.collection_interval)
    
    def _collect_metrics(self) -> Dict[str, Any]:
        """采集系统指标"""
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_used_mb": memory.used / (1024 * 1024),
            "memory_available_mb": memory.available / (1024 * 1024),
            "process_count": len(psutil.pids())
        }
    
    def get_current_metrics(self) -> Dict[str, Any]:
        """获取当前指标"""
        return self._collect_metrics()
    
    def get_metrics_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取历史指标"""
        with self._lock:
            return self._metrics_history[-limit:]
    
    def stop(self) -> None:
        """停止监控"""
        self._running = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)
        logger.info("资源监控器已停止")


def get_pool_manager() -> ResourcePoolManager:
    """获取资源池管理器单例"""
    return ResourcePoolManager()
