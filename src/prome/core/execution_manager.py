"""
执行管理器
职责：LLM交互、归档、规划、执行
"""

import logging
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from ..world_state.sqlite_store import SQLiteStore
    from ..world_state.graph_manager import GraphManager
    from ..brains.archivist import Archivist
    from ..brains.planner import Planner
    from ..brains.actor import Actor
    from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class ExecutionManager:
    """
    执行管理 - 单一职责

    整合 LLMClient、Archivist、Planner、Actor 的生命周期管理，
    提供统一的执行接口。
    """

    def __init__(
        self,
        store: "SQLiteStore",
        llm_provider: Optional["LLMProvider"] = None,
    ):
        self.store = store
        self._llm_provider = llm_provider
        self.graph: Optional["GraphManager"] = None

        self._llm_client: Optional["LLMClient"] = None
        self._llm_adapter: Optional["LLMAdapter"] = None
        self._archivist: Optional["Archivist"] = None
        self._planner: Optional["Planner"] = None
        self._actor: Optional["Actor"] = None

    def initialize_llm(self) -> None:
        """初始化 LLM 组件"""
        from ..llm.provider import LLMProvider
        from ..meta.controller import LLMClient, LLMAdapter

        if self._llm_provider is None:
            self._llm_provider = LLMProvider()

        self._llm_client = LLMClient(self._llm_provider)
        self._llm_adapter = LLMAdapter(self._llm_client)
        logger.info("ExecutionManager: LLM 组件初始化完成")

    def set_graph(self, graph: "GraphManager") -> None:
        """设置图管理器并初始化相关组件"""
        self.graph = graph
        if self._llm_client is not None:
            from ..brains.archivist import Archivist
            from ..brains.planner import Planner
            self._archivist = Archivist(self.store, self._llm_client)
            self._planner = Planner(self.store)
            logger.info("ExecutionManager: Archivist 和 Planner 初始化完成")
        else:
            logger.warning("ExecutionManager: LLM 组件未初始化，Archivist 和 Planner 将延迟初始化")

    def set_actor(self, actor: "Actor") -> None:
        """设置执行器"""
        self._actor = actor
        logger.info("ExecutionManager: Actor 已设置")

    @property
    def archivist(self) -> "Archivist":
        """获取归档器"""
        if self._archivist is None:
            raise RuntimeError("Archivist not initialized. Call set_graph() first.")
        return self._archivist

    @property
    def planner(self) -> "Planner":
        """获取规划器"""
        if self._planner is None:
            raise RuntimeError("Planner not initialized. Call set_graph() first.")
        return self._planner

    @property
    def actor(self) -> "Actor":
        """获取执行器"""
        if self._actor is None:
            raise RuntimeError("Actor not initialized. Call set_actor() first.")
        return self._actor

    @property
    def llm_adapter(self) -> "LLMAdapter":
        """获取 LLM 适配器"""
        if self._llm_adapter is None:
            raise RuntimeError("LLM adapter not initialized. Call initialize_llm() first.")
        return self._llm_adapter

    @property
    def llm_client(self) -> "LLMClient":
        """获取 LLM 客户端"""
        if self._llm_client is None:
            raise RuntimeError("LLM client not initialized. Call initialize_llm() first.")
        return self._llm_client

    @property
    def is_llm_initialized(self) -> bool:
        """检查 LLM 组件是否已初始化"""
        return self._llm_client is not None

    @property
    def is_initialized(self) -> bool:
        """检查核心组件是否已初始化"""
        return self._archivist is not None and self._planner is not None
