"""
持久化存储管理器
职责：数据库初始化、连接管理、资源清理
"""

import logging
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from ..world_state.sqlite_store import SQLiteStore
    from ..memory.chroma_vector_db import ChromaVectorDB
    from ..world_state.graph_manager import GraphManager

logger = logging.getLogger(__name__)


class StorageManager:
    """
    持久化存储管理 - 单一职责

    整合 SQLiteStore、ChromaVectorDB 和 GraphManager 的生命周期管理，
    提供统一的初始化和关闭接口。
    """

    def __init__(self, db_path: str, chroma_path: str):
        self.db_path = db_path
        self.chroma_path = chroma_path
        self.store: Optional["SQLiteStore"] = None
        self.chroma: Optional["ChromaVectorDB"] = None
        self.graph: Optional["GraphManager"] = None

    async def initialize(self) -> None:
        """初始化所有存储组件"""
        from ..world_state.sqlite_store import SQLiteStore
        from ..memory.chroma_vector_db import ChromaVectorDB
        from ..world_state.graph_manager import GraphManager

        self.store = SQLiteStore(self.db_path)
        await self.store.initialize()

        self.chroma = ChromaVectorDB(self.chroma_path)

        self.graph = GraphManager(self.db_path)
        await self.graph.init()

        logger.info("StorageManager: 所有存储组件初始化完成")

    async def close(self) -> None:
        """关闭所有存储连接"""
        if self.graph is not None:
            await self.graph.close()
            self.graph = None

        if self.store is not None:
            await self.store.close()
            self.store = None

        self.chroma = None
        logger.info("StorageManager: 所有存储连接已关闭")

    @property
    def is_initialized(self) -> bool:
        """检查是否已初始化"""
        return self.store is not None and self.graph is not None
