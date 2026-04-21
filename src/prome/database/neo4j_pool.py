"""
Neo4j数据库连接池实现
提供高效的Neo4j连接管理
"""
import logging
from typing import Optional, Dict, Any, List
from contextlib import contextmanager

from .connection_pool import (
    ConnectionPool,
    ConnectionPoolConfig,
    ConnectionPoolManager,
    get_pool_manager
)
from ..core.config import settings
from ..core.exceptions import PromeException

logger = logging.getLogger(__name__)


class Neo4jConnectionError(PromeException):
    """Neo4j连接异常"""
    pass


class Neo4jConnectionPool:
    """
    Neo4j连接池
    管理Neo4j数据库连接的获取、释放和健康检查
    """
    
    def __init__(
        self,
        uri: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        pool_config: Optional[ConnectionPoolConfig] = None
    ):
        """
        初始化Neo4j连接池
        
        Args:
            uri: Neo4j URI
            username: 用户名
            password: 密码
            pool_config: 连接池配置
        """
        self.uri = uri or settings.neo4j_uri
        self.username = username or settings.neo4j_username
        self.password = password or settings.neo4j_password
        
        if not all([self.uri, self.username, self.password]):
            logger.warning("Neo4j配置不完整，连接池将不可用")
            self.enabled = False
            self._pool: Optional[ConnectionPool] = None
            return
        
        self.enabled = True
        self.pool_config = pool_config or ConnectionPoolConfig(
            pool_name="neo4j_pool",
            max_connections=20,
            min_connections=2,
            connection_timeout=30.0,
            idle_timeout=1800.0,
            max_age=7200.0,
            health_check_interval=60.0
        )
        
        self._pool_manager = get_pool_manager()
        self._pool = self._create_pool()
        
        logger.info(f"Neo4j连接池初始化完成: {self.uri}")
    
    def _create_pool(self) -> ConnectionPool:
        """创建Neo4j连接池"""
        return self._pool_manager.create_pool(
            config=self.pool_config,
            create_connection=self._create_neo4j_connection,
            validate_connection=self._validate_neo4j_connection,
            close_connection=self._close_neo4j_connection
        )
    
    def _create_neo4j_connection(self):
        """创建Neo4j连接"""
        try:
            from neo4j import GraphDatabase
            
            driver = GraphDatabase.driver(
                self.uri,
                auth=(self.username, self.password)
            )
            
            return driver
            
        except Exception as e:
            logger.error(f"创建Neo4j连接失败: {e}")
            raise Neo4jConnectionError(f"创建连接失败: {e}")
    
    def _validate_neo4j_connection(self, driver) -> bool:
        """验证Neo4j连接"""
        try:
            with driver.session() as session:
                result = session.run("RETURN 1 as test")
                result.single()
            return True
        except Exception as e:
            logger.warning(f"Neo4j连接验证失败: {e}")
            return False
    
    def _close_neo4j_connection(self, driver) -> None:
        """关闭Neo4j连接"""
        try:
            driver.close()
        except Exception as e:
            logger.warning(f"关闭Neo4j连接失败: {e}")
    
    @contextmanager
    def get_session(self):
        """
        获取Neo4j会话
        
        Yields:
            Neo4j会话对象
            
        Example:
            with neo4j_pool.get_session() as session:
                result = session.run("MATCH (n) RETURN n")
        """
        if not self.enabled:
            raise Neo4jConnectionError("Neo4j连接池未启用")
        
        pooled_conn = self._pool.acquire()
        driver = pooled_conn.connection
        
        try:
            with driver.session() as session:
                yield session
        except Exception as e:
            pooled_conn.mark_unhealthy(str(e))
            raise
        finally:
            self._pool.release(pooled_conn)
    
    def execute_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        执行Cypher查询
        
        Args:
            query: Cypher查询语句
            parameters: 查询参数
            
        Returns:
            查询结果列表
        """
        with self.get_session() as session:
            result = session.run(query, parameters or {})
            return [record.data() for record in result]
    
    def execute_write(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> Any:
        """
        执行写入操作
        
        Args:
            query: Cypher查询语句
            parameters: 查询参数
            
        Returns:
            执行结果
        """
        with self.get_session() as session:
            result = session.run(query, parameters or {})
            return result.single()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取连接池统计信息"""
        if not self.enabled:
            return {"enabled": False}
        
        return {
            "enabled": True,
            "uri": self.uri,
            **self._pool.get_stats()
        }
    
    def close(self) -> None:
        """关闭连接池"""
        if self._pool:
            self._pool.shutdown()
        logger.info("Neo4j连接池已关闭")


_neo4j_pool_instance: Optional[Neo4jConnectionPool] = None
_neo4j_pool_lock = None


def get_neo4j_pool(
    uri: Optional[str] = None,
    username: Optional[str] = None,
    password: Optional[str] = None,
    pool_config: Optional[ConnectionPoolConfig] = None
) -> Neo4jConnectionPool:
    """
    获取Neo4j连接池单例
    
    Args:
        uri: Neo4j URI
        username: 用户名
        password: 密码
        pool_config: 连接池配置
        
    Returns:
        Neo4j连接池实例
    """
    global _neo4j_pool_instance, _neo4j_pool_lock
    
    if _neo4j_pool_lock is None:
        _neo4j_pool_lock = __import__('threading').Lock()
    
    if _neo4j_pool_instance is None:
        with _neo4j_pool_lock:
            if _neo4j_pool_instance is None:
                _neo4j_pool_instance = Neo4jConnectionPool(
                    uri=uri,
                    username=username,
                    password=password,
                    pool_config=pool_config
                )
    
    return _neo4j_pool_instance
