"""
OAR统一数据流 - 接口契约定义

定义各模块间交互的Protocol接口
确保P1和P2阶段可以基于契约并行开发

版本: v1.0
日期: 2026-04-19
状态: P0阶段 - 接口契约定义
"""

from typing import Protocol, List, Optional, Dict, Any, runtime_checkable
from abc import abstractmethod

from .oar_schemas import (
    Observation,
    UnifiedAction,
    Reaction,
    Knowledge,
    OARTrajectory,
    ErrorType,
    KnowledgeType
)


# ============================================================
# Observation相关协议
# ============================================================

@runtime_checkable
class ObservationProvider(Protocol):
    """
    观测数据提供者协议
    
    任何能够产生Observation的模块都应实现此协议
    例如：PerceptionPipeline、WorldStateGraph
    """
    
    @abstractmethod
    async def observe(self) -> Observation:
        """
        获取当前环境的观测数据
        
        Returns:
            Observation: 当前状态的完整观测
        """
        ...
    
    @abstractmethod
    async def observe_batch(self, count: int = 1) -> List[Observation]:
        """
        批量获取观测数据
        
        Args:
            count: 需要获取的观测数量
            
        Returns:
            List[Observation]: 观测数据列表
        """
        ...
    
    @abstractmethod
    def get_explored_ratio(self, state_id: str) -> float:
        """
        获取指定状态的探索比例
        
        Args:
            state_id: 状态ID
            
        Returns:
            float: 探索比例 [0.0, 1.0]
        """
        ...


@runtime_checkable
class ObservationConsumer(Protocol):
    """
    观测数据消费者协议
    
    任何需要消费Observation的模块都应实现此协议
    例如：Planner、MemoryManager
    """
    
    @abstractmethod
    async def on_observation(self, observation: Observation) -> None:
        """
        处理新的观测数据
        
        Args:
            observation: 新的观测数据
        """
        ...
    
    @abstractmethod
    async def on_observations(self, observations: List[Observation]) -> None:
        """
        批量处理观测数据
        
        Args:
            observations: 观测数据列表
        """
        ...


# ============================================================
# Action相关协议
# ============================================================

@runtime_checkable
class ActionProvider(Protocol):
    """
    动作提供者协议
    
    任何能够生成UnifiedAction的模块都应实现此协议
    例如：Planner
    """
    
    @abstractmethod
    async def select_action(
        self,
        observation: Observation,
        context: Optional[Dict[str, Any]] = None
    ) -> UnifiedAction:
        """
        基于观测数据选择下一个动作
        
        Args:
            observation: 当前观测
            context: 额外上下文信息
            
        Returns:
            UnifiedAction: 选择的动作
        """
        ...
    
    @abstractmethod
    async def select_action_batch(
        self,
        observations: List[Observation],
        context: Optional[Dict[str, Any]] = None
    ) -> List[UnifiedAction]:
        """
        批量选择动作
        
        Args:
            observations: 观测数据列表
            context: 额外上下文信息
            
        Returns:
            List[UnifiedAction]: 动作列表
        """
        ...


@runtime_checkable
class ActionConsumer(Protocol):
    """
    动作消费者协议
    
    任何需要消费UnifiedAction的模块都应实现此协议
    例如：Actor
    """
    
    @abstractmethod
    async def execute_action(
        self,
        action: UnifiedAction
    ) -> Reaction:
        """
        执行动作并返回结果
        
        Args:
            action: 要执行的动作
            
        Returns:
            Reaction: 动作执行结果
        """
        ...
    
    @abstractmethod
    async def execute_action_batch(
        self,
        actions: List[UnifiedAction]
    ) -> List[Reaction]:
        """
        批量执行动作
        
        Args:
            actions: 动作列表
            
        Returns:
            List[Reaction]: 执行结果列表
        """
        ...


# ============================================================
# Reaction相关协议
# ============================================================

@runtime_checkable
class ReactionProvider(Protocol):
    """
    反应提供者协议
    
    任何能够产生Reaction的模块都应实现此协议
    例如：Actor、ArchivistAdapter
    """
    
    @abstractmethod
    async def generate_reaction(
        self,
        action_id: str,
        success: bool,
        observation: Optional[Observation] = None,
        error_type: Optional[ErrorType] = None,
        error_message: Optional[str] = None,
        duration_ms: float = 0.0,
        reward: float = 0.0
    ) -> Reaction:
        """
        生成反应数据
        
        Args:
            action_id: 关联的动作ID
            success: 是否成功
            observation: 实际观测（可选）
            error_type: 错误类型（失败时提供）
            error_message: 错误消息（失败时提供）
            duration_ms: 执行耗时
            reward: 奖励值
            
        Returns:
            Reaction: 生成的反应数据
        """
        ...


@runtime_checkable
class ReactionConsumer(Protocol):
    """
    反应消费者协议
    
    任何需要消费Reaction的模块都应实现此协议
    例如：MemoryManager、MiddleLoop
    """
    
    @abstractmethod
    async def on_reaction(self, reaction: Reaction) -> None:
        """
        处理反应数据
        
        Args:
            reaction: 反应数据
        """
        ...
    
    @abstractmethod
    async def on_reactions(self, reactions: List[Reaction]) -> None:
        """
        批量处理反应数据
        
        Args:
            reactions: 反应数据列表
        """
        ...
    
    @abstractmethod
    async def process_failed_reaction(self, reaction: Reaction) -> None:
        """
        处理失败的反应（用于Middle Loop失败分析）
        
        Args:
            reaction: 失败的反应数据
        """
        ...


# ============================================================
# Knowledge相关协议
# ============================================================

@runtime_checkable
class KnowledgeProvider(Protocol):
    """
    知识提供者协议
    
    任何能够生成Knowledge的模块都应实现此协议
    例如：DistillationEngine
    """
    
    @abstractmethod
    async def extract_knowledge(
        self,
        reactions: List[Reaction],
        knowledge_type: KnowledgeType
    ) -> Knowledge:
        """
        从反应列表中提取知识
        
        Args:
            reactions: 反应数据列表
            knowledge_type: 知识类型
            
        Returns:
            Knowledge: 提取的知识
        """
        ...
    
    @abstractmethod
    async def distill_knowledge(
        self,
        source_knowledge: List[Knowledge],
        target_type: KnowledgeType
    ) -> Knowledge:
        """
        蒸馏知识（从低层级到高层级）
        
        Args:
            source_knowledge: 源知识列表
            target_type: 目标知识类型
            
        Returns:
            Knowledge: 蒸馏后的知识
        """
        ...


@runtime_checkable
class KnowledgeConsumer(Protocol):
    """
    知识消费者协议
    
    任何需要消费Knowledge的模块都应实现此协议
    例如：Planner、SkillRegistry
    """
    
    @abstractmethod
    async def on_knowledge(self, knowledge: Knowledge) -> None:
        """
        处理新知识
        
        Args:
            knowledge: 新知识
        """
        ...
    
    @abstractmethod
    async def retrieve_knowledge(
        self,
        query: str,
        knowledge_type: Optional[KnowledgeType] = None,
        top_k: int = 5
    ) -> List[Knowledge]:
        """
        检索相关知识
        
        Args:
            query: 查询内容
            knowledge_type: 知识类型过滤（可选）
            top_k: 返回数量
            
        Returns:
            List[Knowledge]: 相关知识列表
        """
        ...


# ============================================================
# 完整OAR流程协议
# ============================================================

@runtime_checkable
class OARPipeline(Protocol):
    """
    OAR完整流程协议
    
    定义完整的 Observation → Action → Reaction 流程
    用于验证OAR数据流的端到端连通性
    """
    
    @abstractmethod
    async def run_oar_cycle(
        self,
        observation: Observation,
        context: Optional[Dict[str, Any]] = None
    ) -> OARTrajectory:
        """
        执行完整的OAR循环
        
        Args:
            observation: 初始观测
            context: 额外上下文信息
            
        Returns:
            OARTrajectory: 完整的OAR轨迹记录
        """
        ...
    
    @abstractmethod
    async def run_oar_cycle_batch(
        self,
        observations: List[Observation],
        context: Optional[Dict[str, Any]] = None
    ) -> List[OARTrajectory]:
        """
        批量执行OAR循环
        
        Args:
            observations: 观测数据列表
            context: 额外上下文信息
            
        Returns:
            List[OARTrajectory]: 轨迹记录列表
        """
        ...


# ============================================================
# 记忆系统协议
# ============================================================

@runtime_checkable
class MemorySystem(Protocol):
    """
    记忆系统协议
    
    定义分层记忆系统的统一接口
    用于ContextRAM、VectorDB、GraphDB的统一访问
    """
    
    @abstractmethod
    async def store_observation(self, observation: Observation) -> str:
        """
        存储观测数据
        
        Args:
            observation: 观测数据
            
        Returns:
            str: 存储ID
        """
        ...
    
    @abstractmethod
    async def store_reaction(self, reaction: Reaction) -> str:
        """
        存储反应数据
        
        Args:
            reaction: 反应数据
            
        Returns:
            str: 存储ID
        """
        ...
    
    @abstractmethod
    async def store_knowledge(self, knowledge: Knowledge) -> str:
        """
        存储知识数据
        
        Args:
            knowledge: 知识数据
            
        Returns:
            str: 存储ID
        """
        ...
    
    @abstractmethod
    async def get_reaction(self, reaction_id: str) -> Optional[Reaction]:
        """
        获取反应数据
        
        Args:
            reaction_id: 反应ID
            
        Returns:
            Optional[Reaction]: 反应数据（如果存在）
        """
        ...
    
    @abstractmethod
    async def get_recent_reactions(
        self,
        limit: int = 100,
        filter_success: Optional[bool] = None
    ) -> List[Reaction]:
        """
        获取最近的反应数据
        
        Args:
            limit: 返回数量限制
            filter_success: 过滤成功/失败（None=不过滤）
            
        Returns:
            List[Reaction]: 反应数据列表
        """
        ...
    
    @abstractmethod
    async def get_knowledge(
        self,
        knowledge_id: str
    ) -> Optional[Knowledge]:
        """
        获取知识数据
        
        Args:
            knowledge_id: 知识ID
            
        Returns:
            Optional[Knowledge]: 知识数据（如果存在）
        """
        ...
