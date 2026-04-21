"""
学习管理器
职责：知识蒸馏、网页学习任务管理
"""

import logging
from typing import Optional, TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..core.event_bus import UnifiedEventBus
    from ..world_state.sqlite_store import SQLiteStore
    from ..memory.chroma_vector_db import ChromaVectorDB
    from ..world_state.graph_manager import GraphManager
    from ..distillation.engine import DistillationEngine
    from ..browser.learning import WebLearningTask

logger = logging.getLogger(__name__)


class LearningManager:
    """
    学习管理 - 单一职责

    整合 DistillationEngine 和 WebLearningTask 的生命周期管理，
    提供统一的学习接口。
    """

    def __init__(
        self,
        event_bus: "UnifiedEventBus",
        store: "SQLiteStore",
        chroma: "ChromaVectorDB",
        graph: "GraphManager",
        llm_adapter: Any,
    ):
        self.event_bus = event_bus
        self.store = store
        self.chroma = chroma
        self.graph = graph
        self._llm_adapter = llm_adapter

        self._distillation_engine: Optional["DistillationEngine"] = None
        self._web_learning_task: Optional["WebLearningTask"] = None

    def initialize_distillation(self) -> None:
        """初始化蒸馏引擎"""
        from ..distillation.engine import DistillationEngine

        self._distillation_engine = DistillationEngine(
            bus=self.event_bus,
            store=self.store,
            chroma=self.chroma,
            graph=self.graph,
            llm=self._llm_adapter,
        )
        logger.info("LearningManager: DistillationEngine 初始化完成")

    def create_web_learning_task(
        self,
        actor: Any,
        perception: Any,
        graph_manager: "GraphManager",
        memory_manager: Any,
        llm_provider: Any,
        skill_writer: Any,
    ) -> "WebLearningTask":
        """创建网页学习任务"""
        from ..browser.learning import WebLearningTask

        self._web_learning_task = WebLearningTask(
            actor=actor,
            perception=perception,
            graph_manager=graph_manager,
            memory_manager=memory_manager,
            llm_provider=llm_provider,
            skill_writer=skill_writer,
            event_bus=self.event_bus,
            distillation_engine=self._distillation_engine,
        )
        logger.info("LearningManager: WebLearningTask 创建完成")
        return self._web_learning_task

    @property
    def distillation_engine(self) -> "DistillationEngine":
        """获取蒸馏引擎"""
        if self._distillation_engine is None:
            raise RuntimeError("DistillationEngine not initialized. Call initialize_distillation() first.")
        return self._distillation_engine

    @property
    def web_learning_task(self) -> Optional["WebLearningTask"]:
        """获取网页学习任务"""
        return self._web_learning_task

    @property
    def is_distillation_initialized(self) -> bool:
        """检查蒸馏引擎是否已初始化"""
        return self._distillation_engine is not None
