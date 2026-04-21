"""
学习源管理器
职责：
1. 注册/注销学习源
2. 为任务选择最适合的学习源
3. 发布学习事件到事件总线（事件驱动内核）
"""
import logging
from typing import Dict, List, Optional

from ..core.event_bus import UnifiedEventBus, get_event_bus
from .sources.base import LearningSource
from .types import LearningCapability, LearningResult, LearningTask, LearningSourceType

logger = logging.getLogger(__name__)


class LearningSourceManager:
    """
    学习源管理器
    
    采用事件驱动内部实现，为未来Agent化预留通道。
    当前阶段：单机Manager外观 + 事件总线内核
    未来演进：可将Manager的事件处理逻辑迁移到独立Agent
    """
    
    def __init__(self, event_bus: Optional[UnifiedEventBus] = None):
        self._sources: Dict[str, LearningSource] = {}
        self._event_bus = event_bus
        
        # 如果未提供event_bus，尝试获取全局实例，允许为None
        if self._event_bus is None:
            try:
                self._event_bus = get_event_bus()
            except Exception:
                self._event_bus = None
        
        self._default_source_type: Optional[str] = None
        
        logger.info(
            f"LearningSourceManager 初始化完成"
            f"{'（事件驱动架构）' if self._event_bus else '（无事件总线）'}"
        )
    
    @property
    def source_types(self) -> List[str]:
        """获取所有已注册的学习源类型"""
        return list(self._sources.keys())
    
    @property
    def source_count(self) -> int:
        """获取已注册学习源数量"""
        return len(self._sources)
    
    def register(self, source: LearningSource, set_as_default: bool = False) -> None:
        """
        注册学习源
        
        Args:
            source: 学习源实例
            set_as_default: 是否设为默认学习源
        """
        source_type = source.source_type
        if source_type in self._sources:
            logger.warning(f"学习源 {source_type} 已存在，将被覆盖")
        
        self._sources[source_type] = source
        
        if set_as_default:
            self._default_source_type = source_type
        
        # 发布注册事件（事件驱动内核）
        self._publish_event("learning.source.registered", {
            "source_type": source_type,
            "capabilities": [cap.name for cap in source.get_capabilities()]
        })
        
        logger.info(f"学习源已注册: {source_type}")
    
    def unregister(self, source_type: str) -> bool:
        """
        注销学习源
        
        Args:
            source_type: 学习源类型
            
        Returns:
            bool: 是否成功注销
        """
        if source_type in self._sources:
            del self._sources[source_type]
            
            if self._default_source_type == source_type:
                self._default_source_type = None
            
            # 发布注销事件
            self._publish_event("learning.source.unregistered", {
                "source_type": source_type
            })
            
            logger.info(f"学习源已注销: {source_type}")
            return True
        
        logger.warning(f"学习源 {source_type} 不存在，无法注销")
        return False
    
    def get_source(self, source_type: str) -> Optional[LearningSource]:
        """
        获取指定学习源
        
        Args:
            source_type: 学习源类型
            
        Returns:
            Optional[LearningSource]: 学习源实例，未找到返回None
        """
        return self._sources.get(source_type)
    
    async def select_best_source(self, task: LearningTask) -> Optional[LearningSource]:
        """
        为任务选择最适合的学习源
        
        选择逻辑：
        1. 收集所有能处理该任务的学习源
        2. 基于支持的任务类型数量排序
        3. 返回最匹配的学习源
        
        Args:
            task: 学习任务
            
        Returns:
            Optional[LearningSource]: 最适合的学习源，无匹配返回None
        """
        suitable_sources = []
        
        for source in self._sources.values():
            try:
                if await source.can_handle(task):
                    suitable_sources.append(source)
            except Exception as e:
                logger.warning(f"学习源 {source.source_type} 检查失败: {e}")
        
        if not suitable_sources:
            logger.info(f"无匹配的学习源处理任务类型: {task.learning_type}")
            
            # 发布无匹配事件
            self._publish_event("learning.source.no_match", {
                "task_id": task.task_id,
                "learning_type": task.learning_type
            })
            
            return None
        
        # 选择支持能力最多的学习源
        best_source = max(
            suitable_sources,
            key=lambda s: len(s.get_capabilities())
        )
        
        # 发布选择事件
        self._publish_event("learning.source.selected", {
            "task_id": task.task_id,
            "source_type": best_source.source_type,
            "candidate_count": len(suitable_sources)
        })
        
        logger.info(
            f"选择学习源: {best_source.source_type} "
            f"(候选数: {len(suitable_sources)})"
        )
        
        return best_source
    
    async def learn(self, task: LearningTask) -> LearningResult:
        """
        执行学习（自动选择学习源）
        
        Args:
            task: 学习任务
            
        Returns:
            LearningResult: 学习结果
        """
        # 发布学习开始事件
        self._publish_event("learning.started", {
            "task_id": task.task_id,
            "learning_type": task.learning_type,
            "target_name": task.target_name
        })
        
        # 选择学习源
        source = await self.select_best_source(task)
        
        if not source:
            return LearningResult(
                success=False,
                source_type="none",
                target_name=task.target_name,
                errors=["No suitable learning source found"]
            )
        
        logger.info(
            f"开始学习: task={task.task_id}, "
            f"source={source.source_type}, target={task.target_name}"
        )
        
        try:
            # 执行学习
            import time
            start_time = time.time()
            result = await source.learn(task)
            duration = time.time() - start_time
            
            result.duration_seconds = duration
            
            # 发布学习完成事件
            self._publish_event("learning.completed", {
                "task_id": task.task_id,
                "source_type": result.source_type,
                "success": result.success,
                "skills_registered": result.skills_registered,
                "duration": duration
            })
            
            if result.success:
                logger.info(
                    f"学习完成: {result.target_name}, "
                    f"技能注册={result.skills_registered}, "
                    f"耗时={duration:.2f}s"
                )
            else:
                logger.warning(
                    f"学习失败: {result.target_name}, "
                    f"错误={result.errors}"
                )
            
            return result
            
        except Exception as e:
            error_msg = f"学习执行异常: {e}"
            logger.error(error_msg, exc_info=True)
            
            # 发布学习失败事件
            self._publish_event("learning.failed", {
                "task_id": task.task_id,
                "source_type": source.source_type,
                "error": str(e)
            })
            
            return LearningResult(
                success=False,
                source_type=source.source_type,
                target_name=task.target_name,
                errors=[error_msg]
            )
    
    async def learn_with_source(self, task: LearningTask, source_type: str) -> LearningResult:
        """
        使用指定学习源执行学习
        
        Args:
            task: 学习任务
            source_type: 学习源类型
            
        Returns:
            LearningResult: 学习结果
        """
        source = self.get_source(source_type)
        
        if not source:
            return LearningResult(
                success=False,
                source_type=source_type,
                target_name=task.target_name,
                errors=[f"学习源 {source_type} 不存在"]
            )
        
        # 检查是否能处理
        can_handle = await source.can_handle(task)
        if not can_handle:
            return LearningResult(
                success=False,
                source_type=source_type,
                target_name=task.target_name,
                errors=[f"学习源 {source_type} 无法处理任务类型 {task.learning_type}"]
            )
        
        return await self.learn(task)
    
    def list_capabilities(self) -> List[LearningCapability]:
        """
        列出所有可用的学习能力
        
        Returns:
            List[LearningCapability]: 所有学习源的能力列表
        """
        capabilities = []
        for source in self._sources.values():
            capabilities.extend(source.get_capabilities())
        return capabilities
    
    def get_status(self) -> Dict:
        """
        获取管理器状态
        
        Returns:
            Dict: 状态信息
        """
        sources_info = {}
        for source_type, source in self._sources.items():
            sources_info[source_type] = {
                "capabilities": [cap.name for cap in source.get_capabilities()],
                "supported_task_types": [
                    task_type 
                    for cap in source.get_capabilities() 
                    for task_type in cap.supported_task_types
                ]
            }
        
        return {
            "source_count": self.source_count,
            "source_types": self.source_types,
            "default_source": self._default_source_type,
            "sources": sources_info
        }
    
    def _publish_event(self, event_type: str, data: Dict) -> None:
        """
        发布学习事件到事件总线
        
        Args:
            event_type: 事件类型
            data: 事件数据
        """
        # 检查event_bus是否可用
        if self._event_bus is None:
            logger.debug(f"事件总线未初始化，跳过事件发布: {event_type}")
            return
        
        try:
            self._event_bus.publish_nowait(event_type, data)
        except Exception as e:
            logger.debug(f"发布学习事件失败 [{event_type}]: {e}")
