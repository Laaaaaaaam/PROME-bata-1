"""
⚠️ DEPRECATED: 此文件已废弃，请使用 src/prome/foundation/schemas.py

迁移指南:
- from prome.core.schemas import ExecutionLog  →  from prome.foundation.schemas import ExecutionLog
- from prome.core.schemas import State         →  from prome.foundation.schemas import State
- from prome.core.schemas import Action        →  from prome.foundation.schemas import Action
- from prome.core.schemas import Hypothesis    →  from prome.foundation.schemas import Hypothesis

废弃日期: 2026-04-16
移除日期: 2026-05-01

此文件保留仅为向后兼容，将在未来版本中移除。
"""
import warnings
warnings.warn(
    "prome.core.schemas 已废弃，请使用 prome.foundation.schemas",
    DeprecationWarning,
    stacklevel=2
)

from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum


class KnowledgeLevel(str, Enum):
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"


class State(BaseModel):
    state_id: str = Field(default="", description="64位simhash hex，非UUID")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    features: Dict[str, Any] = Field(
        ...,
        description="解析后的结构化环境特征 (如坐标、物体识别结果、系统状态)"
    )
    raw_context: Optional[str] = Field(
        None,
        description="原始上下文 (如 Vision-Language Model 提取前的原始文本或图像引用)"
    )

class Action(BaseModel):
    """
    动作基元定义。
    描述智能体打算在环境中执行的具体指令及参数。
    """
    action_id: UUID = Field(default_factory=uuid4)
    skill_name: str = Field(..., description="要调用的 Skill API 名称")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="执行该技能所需的参数")

class ExecutionLog(BaseModel):
    """
    执行日志。
    系统的核心反馈载体，Middle Loop 的分析原料。
    """
    log_id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    pre_state: State = Field(..., description="执行动作前的环境状态")
    action: Action = Field(..., description="执行的动作")
    expected_outcome: str = Field(..., description="ReAct 规划时对执行结果的预期")
    actual_feedback: Dict[str, Any] = Field(..., description="执行后 API 返回或环境反馈的实际结果")
    post_state: Optional[State] = Field(None, description="执行动作后的环境状态")
    success: bool = Field(..., description="该动作是否达到了预期目的")
    error_delta: Optional[str] = Field(None, description="预期与实际的差异评估（若失败）")

class Hypothesis(BaseModel):
    """
    假设结构。
    Middle Loop 基于失败日志生成的改进假设，交由 Outer Loop 在沙盒中验证。
    """
    hypothesis_id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    source_log_ids: List[UUID] = Field(..., description="触发此假设的历史失败日志 ID 列表")
    problem_statement: str = Field(..., description="对失败根因的抽象描述")
    proposed_solution: str = Field(..., description="提出的解决方案或新的动作序列组合")
    expected_improvement: str = Field(..., description="预期该解决方案能带来的提升或改变")
    status: str = Field(default="PENDING", description="假设状态: PENDING, TESTING, DISTILLED, REJECTED")

class CausalEntity(BaseModel):
    """
    因果链实体节点。
    表示因果链中的一个实体，可以是事件、状态、条件或结果。
    """
    entity_id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., description="实体名称")
    entity_type: str = Field(..., description="实体类型: EVENT, STATE, CONDITION, RESULT")
    description: Optional[str] = Field(None, description="实体详细描述")
    properties: Dict[str, Any] = Field(default_factory=dict, description="实体自定义属性")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class CausalRelation(BaseModel):
    """
    因果链关系。
    表示两个实体之间的因果关系。
    """
    relation_id: UUID = Field(default_factory=uuid4)
    source_entity_id: UUID = Field(..., description="原因实体ID")
    target_entity_id: UUID = Field(..., description="结果实体ID")
    relation_type: str = Field(default="CAUSES", description="关系类型: CAUSES, ENABLES, PREVENTS")
    weight: float = Field(default=1.0, ge=0.0, le=1.0, description="关系权重 [0-1]")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="置信度 [0-1]")
    description: Optional[str] = Field(None, description="关系描述")
    evidence: List[str] = Field(default_factory=list, description="支持该关系的证据列表")
    created_at: datetime = Field(default_factory=datetime.utcnow)

class CausalPath(BaseModel):
    """
    因果路径。
    表示从起点到终点的完整因果链路径。
    """
    path_id: UUID = Field(default_factory=uuid4)
    entity_ids: List[UUID] = Field(..., description="路径上的实体ID序列")
    relation_ids: List[UUID] = Field(..., description="路径上的关系ID序列")
    total_weight: float = Field(..., description="路径总权重")
    path_length: int = Field(..., description="路径长度（关系数量）")
    impact_score: float = Field(default=0.0, description="影响评分")

class SkillNode(BaseModel):
    """
    技能节点。
    表示技能依赖图中的一个技能节点。
    """
    skill_id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., description="技能名称")
    category: str = Field(..., description="技能类别")
    level: int = Field(default=1, ge=1, le=10, description="技能等级 [1-10]")
    description: Optional[str] = Field(None, description="技能描述")
    prerequisites: List[str] = Field(default_factory=list, description="前置技能名称列表")
    learning_time_hours: Optional[float] = Field(None, description="预计学习时间（小时）")
    difficulty: str = Field(default="MEDIUM", description="难度: EASY, MEDIUM, HARD, EXPERT")
    properties: Dict[str, Any] = Field(default_factory=dict, description="自定义属性")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class SkillDependency(BaseModel):
    """
    技能依赖关系。
    表示两个技能之间的依赖关系。
    """
    dependency_id: UUID = Field(default_factory=uuid4)
    source_skill_id: UUID = Field(..., description="前置技能ID")
    target_skill_id: UUID = Field(..., description="目标技能ID")
    dependency_type: str = Field(default="REQUIRED", description="依赖类型: REQUIRED, RECOMMENDED, OPTIONAL")
    strength: float = Field(default=1.0, ge=0.0, le=1.0, description="依赖强度 [0-1]")
    description: Optional[str] = Field(None, description="依赖关系描述")
    created_at: datetime = Field(default_factory=datetime.utcnow)

class LearningPath(BaseModel):
    """
    学习路径。
    表示从当前技能状态到目标技能的学习路径。
    """
    path_id: UUID = Field(default_factory=uuid4)
    current_skills: List[str] = Field(..., description="当前已掌握的技能列表")
    target_skill: str = Field(..., description="目标技能名称")
    skill_sequence: List[str] = Field(..., description="学习序列（按顺序）")
    total_time_hours: float = Field(..., description="预计总学习时间（小时）")
    difficulty_level: str = Field(..., description="整体难度评估")
    skill_gaps: List[str] = Field(default_factory=list, description="技能缺口列表")

class ImpactAssessment(BaseModel):
    """
    影响评估结果。
    表示对某个实体或事件的影响评估。
    """
    assessment_id: UUID = Field(default_factory=uuid4)
    entity_id: UUID = Field(..., description="被评估实体ID")
    direct_impacts: List[Dict[str, Any]] = Field(default_factory=list, description="直接影响列表")
    indirect_impacts: List[Dict[str, Any]] = Field(default_factory=list, description="间接影响列表")
    total_impact_score: float = Field(default=0.0, description="总影响评分")
    affected_entities_count: int = Field(default=0, description="受影响实体数量")
    assessment_timestamp: datetime = Field(default_factory=datetime.utcnow)
