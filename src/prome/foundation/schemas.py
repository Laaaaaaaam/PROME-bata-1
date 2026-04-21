from pydantic import BaseModel, Field, ConfigDict
from typing import Any, Dict, List, Optional, Union
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum
from typing import TypedDict, Literal


class InquiryContextBase(TypedDict, total=False):
    """询问上下文基础结构"""
    doubt_type: str
    confidence: float
    uncertainty: float
    data_sufficiency: float
    is_near_boundary: bool
    task_context: Dict[str, Any]
    environment_state: Dict[str, Any]


class ComparativeAnalysisBase(TypedDict, total=False):
    """对比分析基础结构"""
    autonomous_solution: str
    user_guidance: str
    similarity_score: float
    preference: str
    reason: str


class GuidanceSource(str, Enum):
    """指导来源枚举
    
    枚举值说明:
    - AUTONOMOUS: 系统自主决策产生的经验
    - USER_DIRECT: 用户直接提供的指导
    - USER_VERIFIED: 用户验证过的自主方案（最高价值）
    - HYBRID: 系统与用户共同决策
    - EXTERNAL: 外部知识源（文档、搜索等）
    """
    AUTONOMOUS = "autonomous"
    USER_DIRECT = "user_direct"
    USER_VERIFIED = "user_verified"
    HYBRID = "hybrid"
    EXTERNAL = "external"
    # 向后兼容别名
    USER = "user_direct"


class KnowledgeLevel(str, Enum):
    L0 = "L0"
    L1 = "L1"
    L2 = "L2"
    L3 = "L3"


class FailureMode(str, Enum):
    SKILL_BUG = "skill_bug"
    ENV_VARIANCE = "env_variance"
    PRECONDITION_UNMET = "precondition_unmet"
    EXTERNAL_DISTURBANCE = "external_disturbance"
    UNKNOWN = "unknown"


class RewardComponents(BaseModel):
    success_base: float = 0.0
    speed_factor: float = 0.0
    progress_factor: float = 0.0
    penalty: float = 0.0
    final: float = 0.0

    model_config = ConfigDict(extra="forbid")


class SelectionMeta(BaseModel):
    selected_from: list = Field(default_factory=list)
    ucb_scores: list = Field(default_factory=list)
    chosen_index: int = 0
    reason: str = ""
    exploitation_value: float = 0.0
    exploration_bonus: float = 0.0

    model_config = ConfigDict(extra="forbid")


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
    expected_outcome: Union[str, Dict[str, Any]] = Field(..., description="ReAct 规划时对执行结果的预期（支持字符串或结构化 ExpectedOutcome）")
    actual_feedback: Dict[str, Any] = Field(..., description="执行后 API 返回或环境反馈的实际结果")
    post_state: Optional[State] = Field(None, description="执行动作后的环境状态")
    success: bool = Field(..., description="该动作是否达到了预期目的")
    error_delta: Optional[str] = Field(None, description="预期与实际的差异评估（若失败）")
    inquiry_context: Optional[Dict[str, Any]] = Field(None, description="询问上下文（如有询问发生）")
    guidance_source: GuidanceSource = Field(default=GuidanceSource.AUTONOMOUS, description="指导来源：自主/用户/混合")
    user_guidance: Optional[Dict[str, Any]] = Field(None, description="用户指导详情（如来自用户）")
    guidance_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0, description="对指导来源的置信度（0-1）。AUTONOMOUS默认1.0，USER/HYBRID需显式设置")
    comparative_analysis: Optional[Dict[str, Any]] = Field(None, description="自主方案与用户指导的对比分析")

    # UCB-Skill 新增字段（全部 Optional，向后兼容）
    skill_id: Optional[str] = Field(
        default=None,
        description="实际执行的技能 ID"
    )
    skill_version: Optional[str] = Field(
        default=None,
        description="技能版本号（区分 SkillSelfWriter 产出的变体）"
    )
    execution_mode: Optional[Literal["sandbox", "real", "dry_run"]] = Field(
        default=None,
        description="执行环境类型"
    )
    failure_mode: Optional[FailureMode] = Field(
        default=None,
        description="失败模式分类（由 FailureClassifier 填充）"
    )
    reward_components: Optional[RewardComponents] = Field(
        default=None,
        description="结构化奖励分解"
    )
    selection_metadata: Optional[SelectionMeta] = Field(
        default=None,
        description="UCB 选择时的元数据"
    )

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
    entity_type: str = Field(..., description="实体类型: EVENT, STATE, CONDITION, RESULT, PRINCIPLE")
    description: Optional[str] = Field(None, description="实体详细描述")
    properties: Dict[str, Any] = Field(default_factory=dict, description="实体自定义属性")
    confidence: float = Field(default=1.0, description="置信度 0-1，用于知识回收")
    confidence_decay_rate: float = Field(default=0.01, description="每次验证失败的衰减率")
    evidence_count: int = Field(default=0, description="支撑证据数量")
    last_validated_at: Optional[datetime] = Field(None, description="最后验证时间")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def decay_confidence(self) -> float:
        """验证失败时衰减置信度，返回衰减后的值"""
        self.confidence = max(0.0, self.confidence - self.confidence_decay_rate)
        self.updated_at = datetime.utcnow()
        return self.confidence

    def reinforce_confidence(self, delta: float = 0.02) -> float:
        """验证成功时增强置信度，返回增强后的值"""
        self.confidence = min(1.0, self.confidence + delta)
        self.evidence_count += 1
        self.last_validated_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        return self.confidence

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