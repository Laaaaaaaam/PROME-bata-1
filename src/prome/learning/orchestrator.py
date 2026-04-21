"""
学习编排器
职责：
1. 协调多个学习源
2. 集成到MetaController的学习流程
3. 实现学习触发逻辑
"""
import logging
from typing import Any, Dict, Optional

from ..core.event_bus import UnifiedEventBus, get_event_bus
from ..learning.source_manager import LearningSourceManager
from ..learning.sources.base import LearningSource
from ..learning.sources.web_learning import WebLearningSource
from ..learning.sources.local_doc_learning import LocalDocLearningSource
from ..learning.types import LearningResult, LearningTask

logger = logging.getLogger(__name__)


class LearningOrchestrator:
    """
    学习编排器
    
    高层协调器，负责：
    1. 初始化和注册所有学习源
    2. 提供统一的学习接口供MetaController调用
    3. 将学习结果转换为技能注册
    
    设计原则：
    - Manager外观 + 事件驱动内核（DCALL共识）
    - 学习源即插即用，零依赖
    """
    
    def __init__(
        self,
        actor: Any = None,
        perception: Any = None,
        graph_manager: Any = None,
        memory_manager: Any = None,
        llm_provider: Any = None,
        skill_writer: Any = None,
        event_bus: Optional[UnifiedEventBus] = None,
        distillation_engine: Any = None
    ):
        self._actor = actor
        self._perception = perception
        self._graph_manager = graph_manager
        self._memory_manager = memory_manager
        self._llm_provider = llm_provider
        self._skill_writer = skill_writer
        self._event_bus = event_bus or get_event_bus()
        self._distillation_engine = distillation_engine
        
        # 创建学习源管理器
        self.source_manager = LearningSourceManager(event_bus=self._event_bus)
        
        # 注册默认学习源
        self._register_default_sources()
        
        logger.info("LearningOrchestrator 初始化完成")
    
    def _register_default_sources(self) -> None:
        """注册默认学习源"""
        # 注册网页学习源
        web_source = WebLearningSource(
            actor=self._actor,
            perception=self._perception,
            graph_manager=self._graph_manager,
            memory_manager=self._memory_manager,
            llm_provider=self._llm_provider,
            skill_writer=self._skill_writer,
            event_bus=self._event_bus,
            distillation_engine=self._distillation_engine
        )
        self.source_manager.register(web_source, set_as_default=True)
        
        # 注册本地文档学习源
        doc_source = LocalDocLearningSource(
            llm_provider=self._llm_provider
        )
        self.source_manager.register(doc_source)
        
        logger.info(f"已注册 {self.source_manager.source_count} 个默认学习源")
    
    async def learn_from_task(
        self,
        game_name: str,
        learning_type: str = "tutorial",
        source_url: Optional[str] = None,
        max_pages: int = 10
    ) -> Dict[str, Any]:
        """
        从任务触发学习（供MetaController调用）
        
        Args:
            game_name: 游戏名称
            learning_type: 学习类型
            source_url: 学习源URL（可选）
            max_pages: 最多访问页面
            
        Returns:
            Dict: 学习结果字典
        """
        # 创建学习任务
        task = LearningTask(
            task_id=f"learn_{game_name}_{learning_type}",
            description=f"从{learning_type}学习{game_name}",
            learning_type=learning_type,
            target_name=game_name,
            source_url=source_url,
            max_pages=max_pages
        )
        
        # 执行学习
        result = await self.source_manager.learn(task)
        
        # 转换为字典格式
        return {
            "success": result.success,
            "game_name": result.target_name,
            "source_type": result.source_type,
            "tutorials_found": len(result.knowledge_items),
            "skills_generated": result.skills_generated,
            "skills_registered": result.skills_registered,
            "pages_visited": result.pages_visited,
            "duration_seconds": result.duration_seconds,
            "errors": result.errors,
            "metadata": result.metadata
        }
    
    async def learn_from_web(
        self,
        game_name: str,
        max_pages: int = 10
    ) -> Dict[str, Any]:
        """
        从网页学习（兼容旧接口）
        
        Args:
            game_name: 游戏名称
            max_pages: 最多访问的页面数
            
        Returns:
            Dict: 学习结果
        """
        return await self.learn_from_task(
            game_name=game_name,
            learning_type="tutorial",
            max_pages=max_pages
        )
    
    def register_learning_source(self, source: LearningSource, set_as_default: bool = False) -> None:
        """
        注册新的学习源
        
        Args:
            source: 学习源实例
            set_as_default: 是否设为默认
        """
        self.source_manager.register(source, set_as_default=set_as_default)
        logger.info(f"已注册学习源: {source.source_type}")
    
    def unregister_learning_source(self, source_type: str) -> bool:
        """
        注销学习源
        
        Args:
            source_type: 学习源类型
            
        Returns:
            bool: 是否成功注销
        """
        return self.source_manager.unregister(source_type)
    
    def get_capabilities(self) -> list:
        """
        获取所有可用的学习能力
        
        Returns:
            list: 能力列表
        """
        return self.source_manager.list_capabilities()
    
    def get_status(self) -> Dict[str, Any]:
        """
        获取编排器状态
        
        Returns:
            Dict: 状态信息
        """
        return {
            "source_count": self.source_manager.source_count,
            "source_types": self.source_manager.source_types,
            "capabilities": [
                {
                    "name": cap.name,
                    "source_type": cap.source_type,
                    "description": cap.description,
                    "supported_task_types": cap.supported_task_types
                }
                for cap in self.get_capabilities()
            ]
        }
