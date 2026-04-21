"""
ChromaDB数据库连接池实现
提供高效的ChromaDB客户端管理
"""
import logging
from typing import Optional, Dict, Any, List
from contextlib import contextmanager
import threading

from .connection_pool import (
    ConnectionPool,
    ConnectionPoolConfig,
    ConnectionPoolManager,
    get_pool_manager
)
from ..core.exceptions import PromeException

logger = logging.getLogger(__name__)


class ChromaDBConnectionError(PromeException):
    """ChromaDB连接异常"""
    pass


class ChromaDBClientWrapper:
    """ChromaDB客户端包装器"""
    
    def __init__(self, client, persist_directory: str):
        self.client = client
        self.persist_directory = persist_directory
        self._lock = threading.Lock()
    
    def is_valid(self) -> bool:
        """检查客户端是否有效"""
        try:
            self.client.heartbeat()
            return True
        except Exception:
            logger.warning("ChromaDB心跳检查失败", exc_info=True)
            return False


class ChromaDBConnectionPool:
    """
    ChromaDB连接池
    管理ChromaDB客户端的获取、释放和健康检查
    """
    
    def __init__(
        self,
        persist_directory: str = "data/chroma_db",
        pool_config: Optional[ConnectionPoolConfig] = None
    ):
        """
        初始化ChromaDB连接池
        
        Args:
            persist_directory: 数据持久化目录
            pool_config: 连接池配置
        """
        self.persist_directory = persist_directory
        
        self.pool_config = pool_config or ConnectionPoolConfig(
            pool_name="chromadb_pool",
            max_connections=10,
            min_connections=2,
            connection_timeout=30.0,
            idle_timeout=1800.0,
            max_age=7200.0,
            health_check_interval=60.0
        )
        
        self._pool_manager = get_pool_manager()
        self._pool = self._create_pool()
        
        logger.info(f"ChromaDB连接池初始化完成: {persist_directory}")
    
    def _create_pool(self) -> ConnectionPool:
        """创建ChromaDB连接池"""
        return self._pool_manager.create_pool(
            config=self.pool_config,
            create_connection=self._create_chromadb_client,
            validate_connection=self._validate_chromadb_client,
            close_connection=self._close_chromadb_client
        )
    
    def _create_chromadb_client(self) -> ChromaDBClientWrapper:
        """创建ChromaDB客户端"""
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings
            
            client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            return ChromaDBClientWrapper(client, self.persist_directory)
            
        except Exception as e:
            logger.error(f"创建ChromaDB客户端失败: {e}")
            raise ChromaDBConnectionError(f"创建客户端失败: {e}")
    
    def _validate_chromadb_client(self, wrapper: ChromaDBClientWrapper) -> bool:
        """验证ChromaDB客户端"""
        try:
            return wrapper.is_valid()
        except Exception as e:
            logger.warning(f"ChromaDB客户端验证失败: {e}")
            return False
    
    def _close_chromadb_client(self, wrapper: ChromaDBClientWrapper) -> None:
        """关闭ChromaDB客户端"""
        try:
            pass
        except Exception as e:
            logger.warning(f"关闭ChromaDB客户端失败: {e}")
    
    @contextmanager
    def get_client(self):
        """
        获取ChromaDB客户端
        
        Yields:
            ChromaDB客户端对象
            
        Example:
            with chromadb_pool.get_client() as client:
                collection = client.get_collection("my_collection")
        """
        pooled_conn = self._pool.acquire()
        wrapper = pooled_conn.connection
        
        try:
            yield wrapper.client
        except Exception as e:
            pooled_conn.mark_unhealthy(str(e))
            raise
        finally:
            self._pool.release(pooled_conn)
    
    def get_collection(self, name: str):
        """
        获取集合
        
        Args:
            name: 集合名称
            
        Returns:
            集合对象
        """
        with self.get_client() as client:
            return client.get_or_create_collection(name)
    
    def query(
        self,
        collection_name: str,
        query_texts: List[str],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        include: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        执行查询
        
        Args:
            collection_name: 集合名称
            query_texts: 查询文本列表
            n_results: 返回结果数量
            where: 过滤条件
            include: 包含的字段
            
        Returns:
            查询结果
        """
        with self.get_client() as client:
            collection = client.get_or_create_collection(collection_name)
            
            return collection.query(
                query_texts=query_texts,
                n_results=n_results,
                where=where,
                include=include or ["documents", "metadatas", "distances"]
            )
    
    def add(
        self,
        collection_name: str,
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        ids: Optional[List[str]] = None
    ) -> None:
        """
        添加文档
        
        Args:
            collection_name: 集合名称
            documents: 文档列表
            metadatas: 元数据列表
            ids: ID列表
        """
        with self.get_client() as client:
            collection = client.get_or_create_collection(collection_name)
            
            collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
    
    def get_stats(self) -> Dict[str, Any]:
        """获取连接池统计信息"""
        return {
            "persist_directory": self.persist_directory,
            **self._pool.get_stats()
        }
    
    def close(self) -> None:
        """关闭连接池"""
        if self._pool:
            self._pool.shutdown()
        logger.info("ChromaDB连接池已关闭")


_chromadb_pool_instance: Optional[ChromaDBConnectionPool] = None
_chromadb_pool_lock = None


def get_chromadb_pool(
    persist_directory: str = "data/chroma_db",
    pool_config: Optional[ConnectionPoolConfig] = None
) -> ChromaDBConnectionPool:
    """
    获取ChromaDB连接池单例
    
    Args:
        persist_directory: 数据持久化目录
        pool_config: 连接池配置
        
    Returns:
        ChromaDB连接池实例
    """
    global _chromadb_pool_instance, _chromadb_pool_lock
    
    if _chromadb_pool_lock is None:
        _chromadb_pool_lock = __import__('threading').Lock()
    
    if _chromadb_pool_instance is None:
        with _chromadb_pool_lock:
            if _chromadb_pool_instance is None:
                _chromadb_pool_instance = ChromaDBConnectionPool(
                    persist_directory=persist_directory,
                    pool_config=pool_config
                )
    
    return _chromadb_pool_instance
