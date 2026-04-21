"""
LLM环境池管理器
实现环境实例的创建、复用与销毁自动化管理
"""
import time
import threading
from typing import Dict, Any, Optional, List
from queue import Queue, Empty
from contextlib import contextmanager
import logging
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class EnvironmentInstance:
    """环境实例数据类"""
    instance_id: str
    provider_type: str
    created_at: datetime
    last_used: datetime
    use_count: int
    is_busy: bool
    
    def update_usage(self):
        """更新使用信息"""
        self.last_used = datetime.now()
        self.use_count += 1
    
    def get_idle_time(self) -> float:
        """获取空闲时间（秒）"""
        return (datetime.now() - self.last_used).total_seconds()


class EnvironmentPool:
    """
    环境池管理器
    管理LLM运行环境的创建、复用和销毁
    """
    
    def __init__(self, max_size: int = 10, idle_timeout: int = 1800,
                 max_instance_age: int = 7200):
        """
        初始化环境池
        
        Args:
            max_size: 最大实例数量
            idle_timeout: 空闲超时时间（秒）
            max_instance_age: 实例最大存活时间（秒）
        """
        self.max_size = max_size
        self.idle_timeout = idle_timeout
        self.max_instance_age = max_instance_age
        
        self.available_pool: Queue = Queue()
        self.all_instances: Dict[str, EnvironmentInstance] = {}
        self.instance_counter = 0
        
        self.lock = threading.Lock()
        self.cleanup_thread = None
        self.running = False
        
        self.stats = {
            "created": 0,
            "reused": 0,
            "destroyed": 0,
            "timeout_destroyed": 0
        }
        
        self._start_cleanup_thread()
        
        logger.info(f"环境池初始化完成: max_size={max_size}, "
                   f"idle_timeout={idle_timeout}s, max_age={max_instance_age}s")
    
    def _create_instance(self, provider_type: str) -> Any:
        """
        创建新的环境实例
        
        Args:
            provider_type: 提供商类型
            
        Returns:
            环境实例
        """
        with self.lock:
            self.instance_counter += 1
            instance_id = f"{provider_type}_{self.instance_counter}"
            
            from ..llm.provider_optimized import get_llm_provider
            instance = get_llm_provider()
            
            env_instance = EnvironmentInstance(
                instance_id=instance_id,
                provider_type=provider_type,
                created_at=datetime.now(),
                last_used=datetime.now(),
                use_count=0,
                is_busy=False
            )
            
            self.all_instances[instance_id] = env_instance
            self.stats["created"] += 1
            
            logger.info(f"创建新环境实例: {instance_id}")
            return instance
    
    def acquire(self, provider_type: str = "default", timeout: float = 5.0) -> Any:
        """
        获取环境实例
        
        Args:
            provider_type: 提供商类型
            timeout: 获取超时时间（秒）
            
        Returns:
            环境实例
        """
        try:
            instance, env_instance = self.available_pool.get(block=True, timeout=timeout)
            
            with self.lock:
                env_instance.is_busy = True
                env_instance.update_usage()
                self.stats["reused"] += 1
            
            logger.debug(f"复用环境实例: {env_instance.instance_id}")
            return instance
            
        except Empty:
            with self.lock:
                if len(self.all_instances) < self.max_size:
                    instance = self._create_instance(provider_type)
                    env_instance = self.all_instances[list(self.all_instances.keys())[-1]]
                    env_instance.is_busy = True
                    return instance
                else:
                    raise RuntimeError("环境池已满，无法创建新实例")
    
    def release(self, instance: Any) -> None:
        """
        释放环境实例回池中
        
        Args:
            instance: 环境实例
        """
        instance_id = None
        for iid, env_inst in self.all_instances.items():
            if env_inst.is_busy:
                instance_id = iid
                break
        
        if instance_id:
            with self.lock:
                env_instance = self.all_instances[instance_id]
                env_instance.is_busy = False
                env_instance.last_used = datetime.now()
            
            self.available_pool.put((instance, env_instance))
            logger.debug(f"释放环境实例: {instance_id}")
    
    @contextmanager
    def get_instance(self, provider_type: str = "default"):
        """
        上下文管理器：自动获取和释放实例
        
        Args:
            provider_type: 提供商类型
            
        Yields:
            环境实例
        """
        instance = None
        try:
            instance = self.acquire(provider_type)
            yield instance
        finally:
            if instance:
                self.release(instance)
    
    def _destroy_instance(self, instance_id: str) -> None:
        """
        销毁环境实例
        
        Args:
            instance_id: 实例ID
        """
        with self.lock:
            if instance_id in self.all_instances:
                del self.all_instances[instance_id]
                self.stats["destroyed"] += 1
                logger.info(f"销毁环境实例: {instance_id}")
    
    def _cleanup_idle_instances(self) -> None:
        """清理空闲超时的实例"""
        current_time = datetime.now()
        instances_to_destroy = []
        
        with self.lock:
            for instance_id, env_instance in self.all_instances.items():
                if not env_instance.is_busy:
                    idle_time = env_instance.get_idle_time()
                    instance_age = (current_time - env_instance.created_at).total_seconds()
                    
                    if idle_time > self.idle_timeout or instance_age > self.max_instance_age:
                        instances_to_destroy.append(instance_id)
        
        for instance_id in instances_to_destroy:
            self._destroy_instance(instance_id)
            self.stats["timeout_destroyed"] += 1
        
        if instances_to_destroy:
            logger.info(f"清理了 {len(instances_to_destroy)} 个空闲实例")
    
    def _start_cleanup_thread(self) -> None:
        """启动清理线程"""
        self.running = True
        self.cleanup_thread = threading.Thread(target=self._cleanup_loop, daemon=True)
        self.cleanup_thread.start()
        logger.info("清理线程已启动")
    
    def _cleanup_loop(self) -> None:
        """清理循环"""
        while self.running:
            time.sleep(60)
            self._cleanup_idle_instances()
    
    def stop_cleanup(self) -> None:
        """停止清理线程"""
        self.running = False
        if self.cleanup_thread:
            self.cleanup_thread.join(timeout=5)
        logger.info("清理线程已停止")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取环境池统计信息
        
        Returns:
            统计信息字典
        """
        with self.lock:
            busy_count = sum(1 for inst in self.all_instances.values() if inst.is_busy)
            idle_count = len(self.all_instances) - busy_count
            
            return {
                "total_instances": len(self.all_instances),
                "busy_instances": busy_count,
                "idle_instances": idle_count,
                "available_in_pool": self.available_pool.qsize(),
                "max_size": self.max_size,
                "stats": self.stats.copy()
            }
    
    def clear(self) -> None:
        """清空环境池"""
        with self.lock:
            self.all_instances.clear()
            while not self.available_pool.empty():
                self.available_pool.get()
            
            logger.info("环境池已清空")
    
    def __del__(self):
        """析构函数"""
        self.running = False


class EnvironmentPoolManager:
    """
    环境池管理器
    管理多个不同类型的环境池
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """初始化管理器"""
        if hasattr(self, '_initialized'):
            return
        
        self.pools: Dict[str, EnvironmentPool] = {}
        self._initialized = True
        
        logger.info("环境池管理器初始化完成")
    
    def get_pool(self, pool_name: str = "default", 
                 max_size: int = 10, **kwargs) -> EnvironmentPool:
        """
        获取或创建环境池
        
        Args:
            pool_name: 池名称
            max_size: 最大实例数
            **kwargs: 其他参数
            
        Returns:
            环境池实例
        """
        if pool_name not in self.pools:
            self.pools[pool_name] = EnvironmentPool(max_size=max_size, **kwargs)
            logger.info(f"创建环境池: {pool_name}")
        
        return self.pools[pool_name]
    
    def get_all_stats(self) -> Dict[str, Any]:
        """
        获取所有池的统计信息
        
        Returns:
            统计信息字典
        """
        return {
            pool_name: pool.get_stats()
            for pool_name, pool in self.pools.items()
        }
    
    def clear_all(self) -> None:
        """清空所有池"""
        for pool in self.pools.values():
            pool.clear()
        
        logger.info("所有环境池已清空")
    
    def stop_all_cleanup(self) -> None:
        """停止所有清理线程"""
        for pool in self.pools.values():
            pool.stop_cleanup()
        
        logger.info("所有清理线程已停止")


def get_pool_manager() -> EnvironmentPoolManager:
    """
    获取环境池管理器单例
    
    Returns:
        EnvironmentPoolManager实例
    """
    return EnvironmentPoolManager()
