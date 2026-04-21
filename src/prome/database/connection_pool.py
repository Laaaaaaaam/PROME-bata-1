"""
数据库连接池实现
支持Neo4j和ChromaDB的连接池管理
"""
import threading
import time
import logging
from typing import Dict, List, Optional, Any, Callable, Generic, TypeVar
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import traceback

from ..core.exceptions import PromeException

logger = logging.getLogger(__name__)

T = TypeVar('T')


class ConnectionPoolError(PromeException):
    """连接池相关异常"""
    pass


class ConnectionStatus(Enum):
    """连接状态枚举"""
    IDLE = "idle"
    IN_USE = "in_use"
    UNHEALTHY = "unhealthy"
    CLOSED = "closed"


@dataclass
class ConnectionPoolConfig:
    """连接池配置"""
    pool_name: str = "default_pool"
    max_connections: int = 50
    min_connections: int = 5
    connection_timeout: float = 30.0
    idle_timeout: float = 1800.0
    max_age: float = 7200.0
    health_check_interval: float = 60.0
    auto_reconnect: bool = True
    max_reconnect_attempts: int = 3
    reconnect_delay: float = 1.0
    
    def __post_init__(self):
        if self.max_connections < self.min_connections:
            raise ValueError("max_connections必须大于等于min_connections")
        if self.connection_timeout <= 0:
            raise ValueError("connection_timeout必须大于0")
        if self.idle_timeout <= 0:
            raise ValueError("idle_timeout必须大于0")


@dataclass
class PooledConnection(Generic[T]):
    """池化连接"""
    connection_id: str
    connection: T
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_used: datetime = field(default_factory=datetime.utcnow)
    status: ConnectionStatus = ConnectionStatus.IDLE
    use_count: int = 0
    error_count: int = 0
    last_error: Optional[str] = None
    
    def is_expired(self, max_age: float) -> bool:
        """检查连接是否过期"""
        age = (datetime.utcnow() - self.created_at).total_seconds()
        return age > max_age
    
    def is_idle_timeout(self, idle_timeout: float) -> bool:
        """检查连接是否空闲超时"""
        idle_time = (datetime.utcnow() - self.last_used).total_seconds()
        return idle_time > idle_timeout
    
    def mark_used(self) -> None:
        """标记连接为使用中"""
        self.last_used = datetime.utcnow()
        self.use_count += 1
        self.status = ConnectionStatus.IN_USE
    
    def mark_idle(self) -> None:
        """标记连接为空闲"""
        self.status = ConnectionStatus.IDLE
    
    def mark_unhealthy(self, error: Optional[str] = None) -> None:
        """标记连接为不健康"""
        self.status = ConnectionStatus.UNHEALTHY
        self.error_count += 1
        self.last_error = error
    
    def mark_closed(self) -> None:
        """标记连接为已关闭"""
        self.status = ConnectionStatus.CLOSED


class ConnectionPool(Generic[T]):
    """
    通用连接池
    支持连接复用、健康检查、自动重连
    """
    
    def __init__(
        self,
        config: ConnectionPoolConfig,
        create_connection: Callable[[], T],
        validate_connection: Callable[[T], bool],
        close_connection: Callable[[T], None]
    ):
        """
        初始化连接池
        
        Args:
            config: 连接池配置
            create_connection: 创建连接的函数
            validate_connection: 验证连接的函数
            close_connection: 关闭连接的函数
        """
        self.config = config
        self._create_connection = create_connection
        self._validate_connection = validate_connection
        self._close_connection = close_connection
        
        self._connections: Dict[str, PooledConnection[T]] = {}
        self._lock = threading.Lock()
        self._condition = threading.Condition(self._lock)
        
        self._connection_counter = 0
        self._running = False
        self._health_check_thread: Optional[threading.Thread] = None
        
        self._stats = {
            "total_connections_created": 0,
            "total_connections_closed": 0,
            "total_acquisitions": 0,
            "total_releases": 0,
            "total_health_checks": 0,
            "total_reconnects": 0,
            "current_active": 0,
            "current_idle": 0,
            "current_unhealthy": 0,
            "peak_connections": 0
        }
        
        self._init_pool()
    
    def _init_pool(self) -> None:
        """初始化连接池"""
        for _ in range(self.config.min_connections):
            try:
                conn = self._create_new_connection()
                if conn:
                    self._connections[conn.connection_id] = conn
            except Exception as e:
                logger.warning(f"初始化连接失败: {e}")
        
        self._update_stats()
        self._running = True
        self._start_health_check()
        
        logger.info(
            f"连接池初始化完成: {self.config.pool_name}, "
            f"初始连接数: {len(self._connections)}"
        )
    
    def _create_new_connection(self) -> Optional[PooledConnection[T]]:
        """创建新连接"""
        try:
            connection = self._create_connection()
            self._connection_counter += 1
            conn_id = f"{self.config.pool_name}_conn_{self._connection_counter}"
            
            pooled_conn = PooledConnection(
                connection_id=conn_id,
                connection=connection
            )
            
            self._stats["total_connections_created"] += 1
            
            logger.debug(f"创建新连接: {conn_id}")
            return pooled_conn
            
        except Exception as e:
            logger.error(f"创建连接失败: {e}")
            return None
    
    def _start_health_check(self) -> None:
        """启动健康检查线程"""
        self._health_check_thread = threading.Thread(
            target=self._health_check_loop,
            name=f"{self.config.pool_name}-HealthCheck",
            daemon=True
        )
        self._health_check_thread.start()
        logger.info(f"健康检查线程已启动: {self.config.pool_name}")
    
    def _health_check_loop(self) -> None:
        """健康检查循环"""
        while self._running:
            try:
                time.sleep(self.config.health_check_interval)
                
                if not self._running:
                    break
                
                self._perform_health_check()
                
            except Exception as e:
                logger.error(f"健康检查异常: {e}")
    
    def _perform_health_check(self) -> None:
        """执行健康检查"""
        with self._lock:
            unhealthy_conns = []
            
            for conn_id, pooled_conn in self._connections.items():
                if pooled_conn.status == ConnectionStatus.UNHEALTHY:
                    unhealthy_conns.append(conn_id)
                    continue
                
                if pooled_conn.status == ConnectionStatus.IDLE:
                    try:
                        is_valid = self._validate_connection(pooled_conn.connection)
                        if not is_valid:
                            pooled_conn.mark_unhealthy("健康检查失败")
                            unhealthy_conns.append(conn_id)
                    except Exception as e:
                        pooled_conn.mark_unhealthy(str(e))
                        unhealthy_conns.append(conn_id)
            
            for conn_id in unhealthy_conns:
                self._remove_connection(conn_id)
            
            self._cleanup_expired_connections()
            self._maintain_min_connections()
            self._update_stats()
            
            self._stats["total_health_checks"] += 1
    
    def _remove_connection(self, conn_id: str) -> None:
        """移除连接"""
        if conn_id in self._connections:
            pooled_conn = self._connections[conn_id]
            try:
                self._close_connection(pooled_conn.connection)
            except Exception as e:
                logger.warning(f"关闭连接失败: {e}")
            
            pooled_conn.mark_closed()
            del self._connections[conn_id]
            self._stats["total_connections_closed"] += 1
            
            logger.debug(f"移除连接: {conn_id}")
    
    def _cleanup_expired_connections(self) -> None:
        """清理过期连接"""
        expired_conns = []
        
        for conn_id, pooled_conn in self._connections.items():
            if pooled_conn.status == ConnectionStatus.IDLE:
                if pooled_conn.is_expired(self.config.max_age):
                    expired_conns.append(conn_id)
                elif pooled_conn.is_idle_timeout(self.config.idle_timeout):
                    if len(self._connections) > self.config.min_connections:
                        expired_conns.append(conn_id)
        
        for conn_id in expired_conns:
            self._remove_connection(conn_id)
    
    def _maintain_min_connections(self) -> None:
        """维持最小连接数"""
        current_count = len(self._connections)
        if current_count < self.config.min_connections:
            needed = self.config.min_connections - current_count
            for _ in range(needed):
                conn = self._create_new_connection()
                if conn:
                    self._connections[conn.connection_id] = conn
    
    def _update_stats(self) -> None:
        """更新统计信息"""
        active = sum(1 for c in self._connections.values() if c.status == ConnectionStatus.IN_USE)
        idle = sum(1 for c in self._connections.values() if c.status == ConnectionStatus.IDLE)
        unhealthy = sum(1 for c in self._connections.values() if c.status == ConnectionStatus.UNHEALTHY)
        
        self._stats["current_active"] = active
        self._stats["current_idle"] = idle
        self._stats["current_unhealthy"] = unhealthy
        self._stats["peak_connections"] = max(
            self._stats["peak_connections"],
            len(self._connections)
        )
    
    def acquire(self, timeout: Optional[float] = None) -> PooledConnection[T]:
        """
        获取连接
        
        Args:
            timeout: 超时时间（秒）
            
        Returns:
            池化连接
            
        Raises:
            ConnectionPoolError: 获取连接失败
        """
        timeout = timeout or self.config.connection_timeout
        start_time = time.time()
        
        with self._condition:
            while True:
                pooled_conn = self._find_available_connection()
                
                if pooled_conn:
                    pooled_conn.mark_used()
                    self._update_stats()
                    self._stats["total_acquisitions"] += 1
                    return pooled_conn
                
                if len(self._connections) < self.config.max_connections:
                    new_conn = self._create_new_connection()
                    if new_conn:
                        self._connections[new_conn.connection_id] = new_conn
                        new_conn.mark_used()
                        self._update_stats()
                        self._stats["total_acquisitions"] += 1
                        return new_conn
                
                elapsed = time.time() - start_time
                if elapsed >= timeout:
                    raise ConnectionPoolError(
                        f"获取连接超时: {timeout}秒"
                    )
                
                self._condition.wait(timeout=1.0)
    
    def _find_available_connection(self) -> Optional[PooledConnection[T]]:
        """查找可用连接"""
        for pooled_conn in self._connections.values():
            if pooled_conn.status == ConnectionStatus.IDLE:
                try:
                    is_valid = self._validate_connection(pooled_conn.connection)
                    if is_valid:
                        return pooled_conn
                    else:
                        pooled_conn.mark_unhealthy("连接验证失败")
                except Exception as e:
                    pooled_conn.mark_unhealthy(str(e))
        
        return None
    
    def release(self, pooled_conn: PooledConnection[T]) -> None:
        """
        释放连接
        
        Args:
            pooled_conn: 池化连接
        """
        with self._condition:
            if pooled_conn.connection_id not in self._connections:
                logger.warning(f"释放未知连接: {pooled_conn.connection_id}")
                return
            
            if pooled_conn.status == ConnectionStatus.UNHEALTHY:
                self._remove_connection(pooled_conn.connection_id)
            else:
                pooled_conn.mark_idle()
            
            self._update_stats()
            self._stats["total_releases"] += 1
            self._condition.notify_all()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self._lock:
            return {
                **self._stats,
                "pool_name": self.config.pool_name,
                "config": self.config.__dict__,
                "total_connections": len(self._connections)
            }
    
    def shutdown(self, wait: bool = True) -> None:
        """关闭连接池"""
        self._running = False
        
        with self._condition:
            self._condition.notify_all()
        
        if self._health_check_thread:
            self._health_check_thread.join(timeout=5)
        
        with self._lock:
            for conn_id in list(self._connections.keys()):
                self._remove_connection(conn_id)
        
        logger.info(f"连接池已关闭: {self.config.pool_name}")


class ConnectionPoolManager:
    """
    连接池管理器
    管理多个数据库连接池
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
        
        self._pools: Dict[str, ConnectionPool] = {}
        self._initialized = True
        
        logger.info("连接池管理器初始化完成")
    
    def create_pool(
        self,
        config: ConnectionPoolConfig,
        create_connection: Callable,
        validate_connection: Callable,
        close_connection: Callable
    ) -> ConnectionPool:
        """
        创建连接池
        
        Args:
            config: 连接池配置
            create_connection: 创建连接函数
            validate_connection: 验证连接函数
            close_connection: 关闭连接函数
            
        Returns:
            连接池实例
        """
        if config.pool_name in self._pools:
            logger.warning(f"连接池已存在: {config.pool_name}")
            return self._pools[config.pool_name]
        
        pool = ConnectionPool(
            config=config,
            create_connection=create_connection,
            validate_connection=validate_connection,
            close_connection=close_connection
        )
        
        self._pools[config.pool_name] = pool
        logger.info(f"创建连接池: {config.pool_name}")
        return pool
    
    def get_pool(self, pool_name: str) -> Optional[ConnectionPool]:
        """获取连接池"""
        return self._pools.get(pool_name)
    
    def get_all_stats(self) -> Dict[str, Any]:
        """获取所有连接池统计信息"""
        return {
            name: pool.get_stats()
            for name, pool in self._pools.items()
        }
    
    def shutdown_all(self, wait: bool = True) -> None:
        """关闭所有连接池"""
        for pool in self._pools.values():
            pool.shutdown(wait=wait)
        
        self._pools.clear()
        logger.info("所有连接池已关闭")


def get_pool_manager() -> ConnectionPoolManager:
    """获取连接池管理器单例"""
    return ConnectionPoolManager()
