"""
蒸馏引擎初始化模块

负责组装 DistillationEngine 所需的所有依赖，
提供一键初始化的便捷接口。
"""
import logging
from typing import Any, Dict, Optional

from ..core.event_bus import UnifiedEventBus
from ..world_state.sqlite_store import SQLiteStore
from ..knowledge.log_store_adapter import UnifiedLogStore

logger = logging.getLogger(__name__)


async def setup_distillation_engine(
    bus: UnifiedEventBus,
    sqlite_store: SQLiteStore,
    llm_provider: Any,
    chroma: Any = None,
    config: Optional[Dict] = None
) -> Any:
    """
    初始化蒸馏引擎
    
    Args:
        bus: 事件总线实例
        sqlite_store: SQLite 存储实例
        llm_provider: LLM 提供者实例
        chroma: Chroma 实例（如为 None 则自动初始化本地模式）
        config: 配置字典（可选）
    
    Returns:
        DistillationEngine 实例
    
    Raises:
        ImportError: 如果蒸馏模块未正确安装
    """
    try:
        from ..distillation import DistillationEngine
    except ImportError as e:
        logger.error(f"Failed to import DistillationEngine: {e}")
        raise
    
    log_store = UnifiedLogStore(sqlite_store)
    
    if chroma is None:
        chroma = await _init_chroma_local(config)
        logger.info("Chroma initialized in local mode")
    
    engine = DistillationEngine(
        bus=bus,
        store=log_store,
        chroma=chroma,
        graph=None,
        llm=llm_provider,
        enable_heartbeat=True,
    )
    
    logger.info("DistillationEngine initialized successfully")
    return engine


async def _init_chroma_local(config: Optional[Dict] = None) -> Any:
    """
    初始化本地 Chroma 实例，并包装为蒸馏系统适配接口
    
    Args:
        config: 配置字典，可包含 path 键指定存储路径
    
    Returns:
        ChromaAdapter 实例（已包装为蒸馏系统期望的接口）
    """
    try:
        import chromadb
    except ImportError:
        logger.warning(
            "chromadb not installed. "
            "Install with: pip install chromadb"
        )
        raise
    
    if config and "path" in config:
        path = config["path"]
    else:
        path = "./data/chroma_distillation"
    
    client = chromadb.PersistentClient(path=path)
    
    from .chroma_adapter import ChromaAdapter
    return ChromaAdapter(client)


async def setup_distillation_with_learning(
    bus: UnifiedEventBus,
    sqlite_store: SQLiteStore,
    llm_provider: Any,
    web_learning_task: Any,
    config: Optional[Dict] = None
) -> Any:
    """
    初始化蒸馏引擎并注入到 WebLearningTask
    
    Args:
        bus: 事件总线实例
        sqlite_store: SQLite 存储实例
        llm_provider: LLM 提供者实例
        web_learning_task: WebLearningTask 实例
        config: 配置字典（可选）
    
    Returns:
        DistillationEngine 实例
    """
    engine = await setup_distillation_engine(
        bus=bus,
        sqlite_store=sqlite_store,
        llm_provider=llm_provider,
        config=config,
    )
    
    log_store = UnifiedLogStore(sqlite_store)
    
    web_learning_task.distillation_engine = engine
    web_learning_task._log_store = log_store
    
    logger.info("DistillationEngine injected into WebLearningTask")
    return engine
