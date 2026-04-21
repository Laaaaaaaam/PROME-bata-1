"""
OAR统一数据流 - 数据结构定义

Observation-Action-Reaction-Knowledge 统一数据模型
用于三脑架构与三环学习循环的数据格式统一

版本: v1.0
日期: 2026-04-19
状态: P0阶段 - 数据结构定义
"""

from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Any, Dict, List, Optional, Literal
from datetime import datetime
from enum import Enum
from uuid import uuid4


# ============================================================
# 枚举定义
# ============================================================

class ErrorType(str, Enum):
    """错误类型枚举"""
    TIMEOUT = "timeout"                              # 超时
    PARAMETER_ERROR = "parameter_error"              # 参数错误
    NOT_FOUND = "not_found"                          # 未找到
    PERMISSION_ERROR = "permission_error"            # 权限错误
    NETWORK_ERROR = "network_error"                  # 网络错误
    RESOURCE_ERROR = "resource_error"                # 资源错误
    STATE_ERROR = "state_error"                      # 状态错误
    EXECUTION_ERROR = "execution_error"              # 执行错误


class KnowledgeType(str, Enum):
    """知识类型枚举"""
    EXPERIENCE = "experience"                        # 经验知识
    CAUSAL = "causal"                               # 因果知识
    SKILL = "skill"                                 # 技能知识


class ReactionStatus(str, Enum):
    """反应状态枚举"""
    PENDING = "pending"                             # 待处理
    PROCESSING = "processing"                       # 处理中
    COMPLETED = "completed"                         # 已完成
    FAILED = "failed"                               # 失败
    DISTILLED = "distilled"                         # 已蒸馏


# ============================================================
# Observation - 统一的感知数据
# ============================================================

class Observation(BaseModel):
    """
    统一的感知数据
    
    代表智能体在某一时刻对环境的完整观测
    用于替代原有的FrameResult、State等分散格式
    """
    
    state_id: str = Field(
        default_factory=lambda: str(uuid4())[:16],
        description="状态唯一标识（建议使用simhash或短UUID）"
    )
    
    timestamp: float = Field(
        default_factory=datetime.now().timestamp,
        description="观测时间戳（Unix时间戳，秒级精度）"
    )
    
    elements: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="UI元素列表，包含类型、位置、文本等属性"
    )
    
    raw_frame: Optional[str] = Field(
        default=None,
        description="原始帧的引用路径（可选，用于调试）"
    )
    
    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="上下文信息（环境标签、任务目标、当前页面等）"
    )
    
    explored_ratio: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="状态探索比例（0.0=未探索，1.0=完全探索）"
    )
    
    @field_validator('elements')
    @classmethod
    def validate_elements(cls, v: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """验证元素格式"""
        for elem in v:
            if not isinstance(elem, dict):
                raise ValueError("elements必须包含字典类型的元素")
        return v
    
    @property
    def element_count(self) -> int:
        """获取元素数量"""
        return len(self.elements)
    
    @property
    def is_fully_explored(self) -> bool:
        """判断是否完全探索"""
        return self.explored_ratio >= 1.0


# ============================================================
# UnifiedAction - 统一的动作数据
# ============================================================

class UnifiedAction(BaseModel):
    """
    统一的动作数据
    
    代表智能体决定执行的具体动作
    用于替代原有的ActionEdge.action等分散格式
    """
    
    action_id: str = Field(
        default_factory=lambda: str(uuid4())[:16],
        description="动作唯一标识"
    )
    
    skill_name: str = Field(
        ...,
        min_length=1,
        description="要调用的技能名称"
    )
    
    parameters: Dict[str, Any] = Field(
        default_factory=dict,
        description="技能执行所需的参数"
    )
    
    from_state_id: str = Field(
        ...,
        description="动作执行前的状态ID"
    )
    
    expected_outcome: Dict[str, Any] = Field(
        default_factory=dict,
        description="预期结果（从历史统计或LLM推导）"
    )
    
    reasoning: Optional[str] = Field(
        default=None,
        description="动作选择的推理过程（LLM生成，可选）"
    )
    
    @field_validator('expected_outcome')
    @classmethod
    def validate_expected_outcome(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        """验证expected_outcome格式"""
        if v and 'description' not in v and 'estimated_reward' not in v:
            # 允许空字典，但如果有内容则至少包含一个关键字段
            pass
        return v
    
    @model_validator(mode='after')
    def validate_action_completeness(self) -> 'UnifiedAction':
        """验证动作完整性"""
        if not self.skill_name:
            raise ValueError("skill_name不能为空")
        if not self.from_state_id:
            raise ValueError("from_state_id不能为空")
        return self
    
    @property
    def has_reasoning(self) -> bool:
        """判断是否有推理过程"""
        return self.reasoning is not None and len(self.reasoning) > 0


# ============================================================
# Reaction - 统一的反应数据
# ============================================================

class Reaction(BaseModel):
    """
    统一的反应数据
    
    代表动作执行后的反馈结果
    用于替代原有的ActionResult和ExecutionLog
    是Middle Loop学习循环的核心输入
    """
    
    reaction_id: str = Field(
        default_factory=lambda: str(uuid4())[:16],
        description="反应唯一标识"
    )
    
    action_id: str = Field(
        ...,
        description="关联的动作ID"
    )
    
    success: bool = Field(
        ...,
        description="动作是否成功执行"
    )
    
    actual_observation: Optional[Observation] = Field(
        default=None,
        description="动作执行后的实际观测"
    )
    
    error_type: Optional[ErrorType] = Field(
        default=None,
        description="错误类型（仅在失败时有效）"
    )
    
    error_message: Optional[str] = Field(
        default=None,
        description="错误详情描述"
    )
    
    duration_ms: float = Field(
        default=0.0,
        ge=0.0,
        description="执行耗时（毫秒）"
    )
    
    reward: float = Field(
        default=0.0,
        ge=-1.0,
        le=1.0,
        description="奖励值（-1.0到1.0）"
    )
    
    knowledge_hints: List[str] = Field(
        default_factory=list,
        description="潜在知识线索（用于知识蒸馏）"
    )
    
    status: ReactionStatus = Field(
        default=ReactionStatus.PENDING,
        description="反应处理状态"
    )
    
    created_at: float = Field(
        default_factory=datetime.now().timestamp,
        description="创建时间戳"
    )
    
    @field_validator('error_type')
    @classmethod
    def validate_error_type(cls, v: Optional[ErrorType], info) -> Optional[ErrorType]:
        """验证错误类型与成功状态的一致性"""
        values = info.data
        if values.get('success') is False and v is None:
            # 失败时必须有错误类型
            pass  # 在model_validator中统一验证
        return v
    
    @model_validator(mode='after')
    def validate_reaction_consistency(self) -> 'Reaction':
        """验证反应数据一致性"""
        # 失败反应必须有错误信息
        if not self.success:
            if self.error_type is None and self.error_message is None:
                raise ValueError("失败反应必须包含error_type或error_message")
        else:
            # 成功反应不应有错误信息
            if self.error_type is not None:
                raise ValueError("成功反应不应包含error_type")
            if self.error_message is not None:
                raise ValueError("成功反应不应包含error_message")
        return self
    
    @property
    def has_error(self) -> bool:
        """判断是否有错误"""
        return not self.success
    
    @property
    def is_processable(self) -> bool:
        """判断是否可以被Middle Loop处理"""
        return self.status in [ReactionStatus.COMPLETED, ReactionStatus.FAILED]
    
    def to_knowledge_hint(self) -> str:
        """生成知识线索摘要"""
        if self.success:
            return f"成功执行 {self.action_id}，奖励={self.reward:.2f}"
        else:
            return f"失败 {self.action_id}，错误={self.error_type.value if self.error_type else 'unknown'}"


# ============================================================
# Knowledge - 统一的知识数据
# ============================================================

class Knowledge(BaseModel):
    """
    统一的知识数据
    
    代表从Reaction中提炼出的可复用知识
    存储于分层记忆系统（ContextRAM / VectorDB / GraphDB）
    """
    
    knowledge_id: str = Field(
        default_factory=lambda: str(uuid4())[:16],
        description="知识唯一标识"
    )
    
    source_reaction_ids: List[str] = Field(
        default_factory=list,
        description="来源反应ID列表"
    )
    
    knowledge_type: KnowledgeType = Field(
        ...,
        description="知识类型"
    )
    
    content: Dict[str, Any] = Field(
        ...,
        description="知识内容（结构化）"
    )
    
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="置信度（0.0=完全不确定，1.0=完全确定）"
    )
    
    applicable_states: List[str] = Field(
        default_factory=list,
        description="适用状态ID列表"
    )
    
    created_at: float = Field(
        default_factory=datetime.now().timestamp,
        description="创建时间戳"
    )
    
    version: str = Field(
        default="v1",
        description="知识版本"
    )
    
    @field_validator('content')
    @classmethod
    def validate_content(cls, v: Dict[str, Any], info) -> Dict[str, Any]:
        """验证知识内容非空"""
        if not v:
            raise ValueError("知识内容不能为空")
        return v
    
    @model_validator(mode='after')
    def validate_knowledge_integrity(self) -> 'Knowledge':
        """验证知识完整性"""
        if not self.source_reaction_ids:
            raise ValueError("知识必须至少有一个来源反应")
        if self.confidence < 0.0 or self.confidence > 1.0:
            raise ValueError("置信度必须在[0.0, 1.0]范围内")
        return self
    
    @property
    def is_reliable(self) -> bool:
        """判断知识是否可靠（置信度>0.7）"""
        return self.confidence >= 0.7
    
    @property
    def source_count(self) -> int:
        """获取来源反应数量"""
        return len(self.source_reaction_ids)


# ============================================================
# 辅助类：OAR完整会话记录
# ============================================================

class OARTrajectory(BaseModel):
    """
    OAR完整轨迹记录
    
    记录一次完整的 O→A→R 循环
    用于回放、分析和知识蒸馏
    """
    
    trajectory_id: str = Field(
        default_factory=lambda: str(uuid4())[:16],
        description="轨迹唯一标识"
    )
    
    observation: Observation = Field(
        ...,
        description="观测数据"
    )
    
    action: UnifiedAction = Field(
        ...,
        description="动作数据"
    )
    
    reaction: Reaction = Field(
        ...,
        description="反应数据"
    )
    
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="额外元数据"
    )
    
    @model_validator(mode='after')
    def validate_trajectory_consistency(self) -> 'OARTrajectory':
        """验证轨迹一致性"""
        # 验证状态ID关联
        if self.observation.state_id != self.action.from_state_id:
            raise ValueError(
                f"Observation的state_id({self.observation.state_id}) "
                f"与Action的from_state_id({self.action.from_state_id})不匹配"
            )
        
        # 验证动作ID关联
        if self.action.action_id != self.reaction.action_id:
            raise ValueError(
                f"Action的action_id({self.action.action_id}) "
                f"与Reaction的action_id({self.reaction.action_id})不匹配"
            )
        
        return self
    
    @property
    def is_successful(self) -> bool:
        """判断轨迹是否成功"""
        return self.reaction.success
    
    @property
    def duration_ms(self) -> float:
        """获取总执行时间"""
        return self.reaction.duration_ms


# ============================================================
# 类型别名（用于类型提示）
# ============================================================

ObservationList = List[Observation]
ActionList = List[UnifiedAction]
ReactionList = List[Reaction]
KnowledgeList = List[Knowledge]
TrajectoryList = List[OARTrajectory]
