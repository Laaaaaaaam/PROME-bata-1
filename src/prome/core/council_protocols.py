"""
多模式会谈决策架构——核心协议定义

定义会谈角色、仲裁者、会谈协调器的协议接口。
支持三种决策模式：极简（MINIMAL）、正交（ORTHOGONAL）、深度思辨（DEEP_DEBATE）。
"""

from enum import Enum
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable


class DecisionMode(str, Enum):
    """决策模式枚举"""
    MINIMAL = "minimal"
    """极简自我仲裁模式：A输出初步方案 → A自我仲裁 → 直接输出"""
    
    ORTHOGONAL = "orthogonal"
    """正交双维度仲裁模式（预留）：A → B理论批判 → C现实批判 → D综合仲裁"""
    
    DEEP_DEBATE = "deep_debate"
    """全链路深度思辨仲裁模式（预留）：三级分层思辨 + 全局裁决"""


@runtime_checkable
class CouncilRoleProtocol(Protocol):
    """会谈角色协议——每个决策角色必须实现的接口"""
    
    async def critique(
        self,
        proposal: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        对方案进行批判/评审
        
        Args:
            proposal: 待评审的方案描述
            context: 上下文信息（目标、状态、可用技能等）
        
        Returns:
            Dict，包含：
                - opinion: 评审意见
                - confidence: 置信度 0-1
                - suggested_modifications: 建议修改项列表
                - approved: 是否通过
        """
        ...
    
    @property
    def role_name(self) -> str:
        """角色名称标识"""
        ...


@runtime_checkable
class ArbiterProtocol(Protocol):
    """仲裁者协议——负责综合多方意见作出裁决"""
    
    async def arbitrate(
        self,
        proposal: str,
        opinions: List[Dict[str, Any]],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        综合多方意见作出裁决
        
        Args:
            proposal: 原始方案
            opinions: 各角色的评审意见列表
            context: 上下文信息
        
        Returns:
            Dict，包含：
                - final_decision: 最终决策（approved/rejected/modified）
                - final_proposal: 最终方案描述
                - reasoning: 裁决理由
                - confidence: 置信度 0-1
        """
        ...
    
    @property
    def role_name(self) -> str:
        """仲裁者名称标识"""
        ...


@runtime_checkable
class CouncilProtocol(Protocol):
    """会谈协调器协议——编排多角色会谈流程"""
    
    async def deliberate(
        self,
        goal: str,
        state: Any,
        perception_result: Any,
        memory: Any,
        executor: Any,
    ) -> Dict[str, Any]:
        """
        执行一轮会谈决策
        
        Args:
            goal: 任务目标
            state: 当前状态
            perception_result: 感知结果
            memory: 记忆系统
            executor: 技能执行器
        
        Returns:
            Dict，包含：
                - action: 最终决策的动作（Action）
                - mode: 使用的决策模式
                - deliberation_log: 会谈过程日志
                - confidence: 决策置信度
        """
        ...
    
    @property
    def mode(self) -> DecisionMode:
        """当前会谈模式"""
        ...
