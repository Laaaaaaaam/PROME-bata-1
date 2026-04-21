import math
import logging
from typing import Protocol, Optional, List, Any, Dict, Tuple
from datetime import datetime

from .protocols import Action
from .exceptions import NoPlanError
from ..core.expected_outcome import ExpectedOutcome

logger = logging.getLogger(__name__)


# 验证类型判定规则
VERIFICATION_RULES: List[Tuple[List[str], str]] = [
    (["打开", "创建", "下载", "保存", "生成"], "state"),
    (["点击", "选择", "输入", "滚动", "拖拽"], "visual"),
    (["设置", "配置", "修改", "切换"], "skip"),
    (["等待", "延迟", "暂停"], "skip"),
]


def infer_verification_type(action_description: str) -> str:
    """
    根据动作描述推断验证类型
    
    Args:
        action_description: 动作描述
    
    Returns:
        str: 验证类型（skip/visual/state/custom）
    """
    for keywords, v_type in VERIFICATION_RULES:
        if any(kw in action_description for kw in keywords):
            return v_type
    return "skip"


class ActionEdgeProtocol(Protocol):
    edge_id: str
    from_state_id: str
    to_state_id: Optional[str]
    action: dict[str, Any]
    aqs: float
    visits: int
    avg_reward: float

    @property
    def is_unexplored(self) -> bool:
        ...


class GraphProtocol(Protocol):
    async def get_unexplored(self, state_id: str) -> List["ActionEdgeProtocol"]:
        ...

    async def get_all(self, state_id: str) -> List["ActionEdgeProtocol"]:
        ...


class StoreProtocol(Protocol):
    async def inc_visit(self, edge_id: str, reward: float) -> None:
        ...


class LearningTrigger:
    """学习触发器 - 事不过三原则"""
    
    FAILURE_THRESHOLD = 3  # 失败 3 次触发
    CONFIDENCE_THRESHOLD = 0.6  # 置信度阈值 60%
    COOLDOWN_PERIOD = 300  # 5 分钟冷却时间
    
    def __init__(self):
        self.last_trigger_time: Dict[str, datetime] = {}
    
    async def should_trigger(
        self,
        task_id: str,
        capability_score: float,
        failure_count: int,
        force_learn: bool = False,
        uncertainty: float = 0.0,
        is_near_boundary: bool = False
    ) -> bool:
        """
        判断是否应触发学习（增强版）
        
        新增触发条件：
        - 不确定性 > 0.6
        - 接近能力边界
        
        Args:
            task_id: 任务 ID
            capability_score: 能力评分 (0-1)
            failure_count: 失败次数
            force_learn: 是否强制学习
            uncertainty: 不确定性 (0-1)
            is_near_boundary: 是否接近能力边界
        
        Returns:
            bool: 是否应触发学习
        """
        # 条件 0: 检查冷却时间
        if task_id in self.last_trigger_time:
            elapsed = (datetime.now() - self.last_trigger_time[task_id]).total_seconds()
            if elapsed < self.COOLDOWN_PERIOD:
                logger.debug(f"任务 {task_id} 处于冷却期（{elapsed:.0f}秒），不触发学习")
                return False
        
        # 条件 1: 用户强制学习
        if force_learn:
            logger.info(f"任务 {task_id} 用户要求强制学习")
            self.last_trigger_time[task_id] = datetime.now()
            return True
        
        # 条件 2: 失败次数达到阈值
        if failure_count >= self.FAILURE_THRESHOLD:
            logger.info(f"任务 {task_id} 失败{failure_count}次，达到阈值{self.FAILURE_THRESHOLD}，触发学习")
            self.last_trigger_time[task_id] = datetime.now()
            return True
        
        # 条件 3: 置信度低于阈值
        if capability_score < self.CONFIDENCE_THRESHOLD:
            logger.info(
                f"任务 {task_id} 能力评分{capability_score:.2f}低于阈值{self.CONFIDENCE_THRESHOLD}，建议学习"
            )
            self.last_trigger_time[task_id] = datetime.now()
            return True
        
        # 条件 4: 高不确定性触发
        if uncertainty > 0.6:
            logger.info(f"任务 {task_id} 不确定性{uncertainty:.2f}过高，触发学习")
            self.last_trigger_time[task_id] = datetime.now()
            return True
        
        # 条件 5: 能力边界触发
        if is_near_boundary:
            logger.info(f"任务 {task_id} 接近能力边界，触发学习")
            self.last_trigger_time[task_id] = datetime.now()
            return True
        
        return False


class Planner:
    """
    增强版 Planner
    
    在原有 UCB 算法基础上，增加：
    1. 能力评估器集成
    2. 失败追踪器集成
    3. 学习触发逻辑
    """
    
    def __init__(
        self, 
        store: StoreProtocol,
        capability_assessor: Optional[Any] = None,
        failure_tracker: Optional[Any] = None
    ) -> None:
        """
        初始化 Planner
        
        Args:
            store: 存储协议实现
            capability_assessor: 能力评估器（可选）
            failure_tracker: 失败追踪器（可选）
        """
        self.store = store
        self.ucb_c: float = 1.414
        self._total_visits: int = 0
        
        # 能力指导系统组件
        self.capability_assessor = capability_assessor
        self.failure_tracker = failure_tracker
        self.learning_trigger = LearningTrigger()
        
        logger.info("增强版 Planner 初始化完成")

    @property
    def total_visits(self) -> int:
        return self._total_visits

    async def select(
        self, graph: GraphProtocol, state_id: str, task_goal: Optional[str] = None
    ) -> ActionEdgeProtocol:
        edges = await graph.get_unexplored(state_id)

        if not edges:
            edges = await graph.get_all(state_id)
            edges = sorted(edges, key=lambda e: e.avg_reward, reverse=True)

        if not edges:
            raise NoPlanError("cold_start" if task_goal else "")

        def ucb_score(edge: ActionEdgeProtocol) -> float:
            exploration = self.ucb_c * math.sqrt(
                math.log(max(1, self._total_visits)) / (edge.visits + 1)
            )
            return 0.4 * (edge.avg_reward + exploration) + 0.4 * edge.aqs

        return max(edges, key=ucb_score)

    async def update_visit(self, edge_id: str, reward: float) -> None:
        self._total_visits += 1
        await self.store.inc_visit(edge_id, reward)

    async def analyze_task(
        self, 
        task: Any,
        force_learn: bool = False
    ) -> Dict[str, Any]:
        """
        分析任务，评估是否需要先学习
        
        Args:
            task: 任务对象
            force_learn: 是否强制学习
        
        Returns:
            Dict[str, Any]: 分析结果，包含：
                - should_learn: 是否需要学习
                - capability_assessment: 能力评估结果
                - failure_count: 失败次数
                - learning_reason: 学习原因
        """
        task_id = getattr(task, 'id', str(id(task)))
        
        # 1. 能力评估（如果有评估器）
        capability_assessment = None
        capability_score = 0.5  # 默认中等评分
        
        if self.capability_assessor:
            try:
                capability_assessment = await self.capability_assessor.assess(task)
                capability_score = capability_assessment.overall_score
                logger.info(
                    f"任务 {task_id} 能力评估完成："
                    f"评分={capability_score:.2f}, "
                    f"置信度={capability_assessment.confidence_level}"
                )
            except Exception as e:
                logger.warning(f"能力评估失败：{e}")
                capability_score = 0.5
        else:
            logger.debug(f"任务 {task_id} 未配置能力评估器，使用默认评分")
        
        # 2. 获取失败次数（如果有追踪器）
        failure_count = 0
        if self.failure_tracker:
            try:
                failure_count = self.failure_tracker.get_count(task_id)
                if failure_count > 0:
                    logger.info(f"任务 {task_id} 历史失败次数：{failure_count}")
            except Exception as e:
                logger.warning(f"获取失败次数失败：{e}")
        
        # 3. 判断是否应触发学习
        uncertainty = getattr(capability_assessment, 'uncertainty', 0.0) if capability_assessment else 0.0
        is_near_boundary = getattr(capability_assessment, 'is_near_boundary', False) if capability_assessment else False
        
        should_learn = await self.learning_trigger.should_trigger(
            task_id=task_id,
            capability_score=capability_score,
            failure_count=failure_count,
            force_learn=force_learn,
            uncertainty=uncertainty,
            is_near_boundary=is_near_boundary
        )
        
        # 4. 确定学习原因
        learning_reason = None
        if should_learn:
            learning_reason = self._determine_learning_reason(
                capability_assessment, failure_count
            )
        
        data_sufficiency = getattr(capability_assessment, 'data_sufficiency', 1.0) if capability_assessment else 1.0
        confidence_interval = getattr(capability_assessment, 'confidence_interval', (0.0, 1.0)) if capability_assessment else (0.0, 1.0)
        boundary_description = getattr(capability_assessment, 'boundary_description', None) if capability_assessment else None
        
        result = {
            'should_learn': should_learn,
            'capability_assessment': capability_assessment,
            'capability_score': capability_score,
            'failure_count': failure_count,
            'learning_reason': learning_reason,
            'task_id': task_id,
            'uncertainty': uncertainty,
            'data_sufficiency': data_sufficiency,
            'confidence_interval': confidence_interval,
            'is_near_boundary': is_near_boundary,
            'boundary_description': boundary_description
        }
        
        if should_learn:
            logger.info(
                f"任务 {task_id} 触发学习：原因={learning_reason}"
            )
        
        return result

    def record_failure(self, task_id: str, reason: str) -> int:
        """
        记录任务失败
        
        Args:
            task_id: 任务 ID
            reason: 失败原因
        
        Returns:
            int: 当前失败次数
        """
        if self.failure_tracker:
            try:
                failure_count = self.failure_tracker.record_failure(task_id, reason)
                logger.info(f"任务 {task_id} 失败记录：次数={failure_count}, 原因={reason}")
                return failure_count
            except Exception as e:
                logger.warning(f"记录失败失败：{e}")
                return 0
        else:
            logger.debug(f"任务 {task_id} 未配置失败追踪器")
            return 0

    def record_success(self, task_id: str) -> None:
        """
        记录任务成功
        
        Args:
            task_id: 任务 ID
        """
        if self.failure_tracker:
            try:
                self.failure_tracker.record_success(task_id)
                logger.info(f"任务 {task_id} 成功记录，失败计数已重置")
            except Exception as e:
                logger.warning(f"记录成功失败：{e}")
        else:
            logger.debug(f"任务 {task_id} 未配置失败追踪器")

    def _determine_learning_reason(
        self,
        assessment: Optional[Any],
        failure_count: int
    ) -> str:
        """
        确定学习原因（增强版）
        
        Args:
            assessment: 能力评估结果（可为 None）
            failure_count: 失败次数
        
        Returns:
            str: 学习原因描述
        """
        if failure_count >= 3:
            return f"失败{failure_count}次，达到阈值"
        
        if assessment is None:
            return "无法评估能力"
        
        overall_score = getattr(assessment, 'overall_score', 0.5)
        uncertainty = getattr(assessment, 'uncertainty', 0.0)
        is_near_boundary = getattr(assessment, 'is_near_boundary', False)
        boundary_description = getattr(assessment, 'boundary_description', None)
        
        if overall_score < 0.6:
            return f"置信度{overall_score:.2f}低于阈值"
        
        if uncertainty > 0.6:
            return f"不确定性{uncertainty:.2f}过高"
        
        if is_near_boundary:
            return f"接近能力边界：{boundary_description}"
        
        return "用户要求"

    @staticmethod
    def generate_expected_outcome(
        action_description: str,
        description: Optional[str] = None
    ) -> ExpectedOutcome:
        """
        根据动作描述生成 ExpectedOutcome
        
        Args:
            action_description: 动作描述
            description: 预期结果描述（可选，默认使用 action_description）
        
        Returns:
            ExpectedOutcome: 结构化的预期结果
        """
        if description is None:
            description = action_description
        
        verification_type = infer_verification_type(action_description)
        
        return ExpectedOutcome(
            description=description,
            verification_type=verification_type
        )
