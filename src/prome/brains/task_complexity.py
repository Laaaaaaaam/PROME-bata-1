"""
复杂任务识别统一入口

将 CapabilityAssessor + FailureTracker + LearningTrigger 组合为统一的
ComplexTaskRecognizer，对外提供单一接口 assess_complexity()。
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from prome.core.council_protocols import DecisionMode

logger = logging.getLogger(__name__)


@dataclass(repr=True)
class ComplexityAssessment:
    """复杂任务评估结果"""
    
    task_id: str
    complexity_score: float
    """综合复杂度评分 0-1，越高越复杂"""
    
    capability_score: float
    """能力匹配度评分 0-1，越低表示能力越不足"""
    
    failure_count: int
    """当前任务累计失败次数"""
    
    bottleneck_skills: List[str]
    """瓶颈技能列表——匹配度最低的关键技能"""
    
    should_learn: bool
    """是否需要学习"""
    
    recommended_action: str
    """建议操作：learn/retry/skip/user_intervention"""
    
    confidence: float = 0.5
    """评估置信度 0-1，越高表示评估结果越可靠"""
    
    mode_suggestion: str = "MINIMAL"
    """模式建议：MINIMAL/ORTHOGONAL/DEEP_DEBATE"""
    
    confidence_level: str = "UNKNOWN"
    """置信度等级：HIGH/MEDIUM/LOW"""
    
    learning_reason: str = ""
    """学习原因说明"""
    
    is_near_boundary: bool = False
    """是否接近能力边界"""
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    """附加元数据"""


class ComplexTaskRecognizer:
    """
    复杂任务识别器
    
    组合 CapabilityAssessor + FailureTracker + LearningTrigger，
    对外提供统一的 assess_complexity() 接口。
    
    注意：本模块是概率性评估而非精准判定。能力评分低不等于任务
    绝对复杂，可能只是当前技能库不匹配该任务类型。
    """
    
    def __init__(
        self,
        capability_assessor: Any = None,
        failure_tracker: Any = None,
        complexity_threshold: float = 0.6,
        learn_threshold: float = 0.6,
        capability_weight: float = 0.6,
        failure_weight: float = 0.4,
    ) -> None:
        """
        初始化复杂任务识别器
        
        Args:
            capability_assessor: 能力评估器实例
            failure_tracker: 失败追踪器实例
            complexity_threshold: 复杂度阈值，超过此值判定为复杂任务
            learn_threshold: 学习触发阈值，能力评分低于此值触发学习
            capability_weight: 能力评分在复杂度中的权重
            failure_weight: 失败次数在复杂度中的权重
        """
        self.capability_assessor = capability_assessor
        self.failure_tracker = failure_tracker
        self.complexity_threshold = complexity_threshold
        self.learn_threshold = learn_threshold
        self.capability_weight = capability_weight
        self.failure_weight = failure_weight
        
        logger.info(
            f"ComplexTaskRecognizer 初始化完成："
            f"复杂度阈值={complexity_threshold}, "
            f"学习阈值={learn_threshold}, "
            f"能力权重={capability_weight}, "
            f"失败权重={failure_weight}"
        )
    
    async def assess_complexity(self, task: Any) -> ComplexityAssessment:
        """
        评估任务复杂度
        
        综合调用能力评估器和失败追踪器，输出统一的复杂度评估结果。
        包含置信度计算和模式建议。
        
        Args:
            task: 任务对象（需包含 id 属性）
        
        Returns:
            ComplexityAssessment: 复杂度评估结果
        """
        task_id = getattr(task, 'id', str(id(task)))
        logger.info(f"开始评估任务 {task_id} 的复杂度")
        
        # 1. 能力评估
        capability_score = 0.5
        capability_assessment = None
        confidence_level = "UNKNOWN"
        learning_reason = ""
        is_near_boundary = False
        bottleneck_skills = []
        data_sufficiency = 0.5
        uncertainty = 0.5
        
        if self.capability_assessor:
            try:
                capability_assessment = await self.capability_assessor.assess(task)
                capability_score = capability_assessment.overall_score
                confidence_level = capability_assessment.confidence_level
                is_near_boundary = capability_assessment.is_near_boundary
                data_sufficiency = getattr(capability_assessment, 'data_sufficiency', 0.5)
                uncertainty = getattr(capability_assessment, 'uncertainty', 0.5)
                
                # 提取瓶颈技能（匹配度最低的技能）
                if hasattr(capability_assessment, 'skill_matches') and capability_assessment.skill_matches:
                    sorted_skills = sorted(
                        capability_assessment.skill_matches.items(),
                        key=lambda x: x[1]
                    )
                    bottleneck_skills = [
                        name for name, score in sorted_skills[:3]
                        if score < 0.5
                    ]
                
                # 确定学习原因
                learning_reason = self._determine_learning_reason(
                    capability_assessment
                )
                
                logger.info(
                    f"任务 {task_id} 能力评估："
                    f"评分={capability_score:.2f}, "
                    f"置信度={confidence_level}, "
                    f"边界={is_near_boundary}"
                )
            except Exception as e:
                logger.warning(f"任务 {task_id} 能力评估失败：{e}")
                capability_score = 0.5
        else:
            logger.debug(f"任务 {task_id} 未配置能力评估器")
        
        # 2. 失败追踪
        failure_count = 0
        if self.failure_tracker:
            try:
                failure_count = self.failure_tracker.failure_count
                logger.info(f"任务 {task_id} 失败次数：{failure_count}")
            except Exception as e:
                logger.warning(f"任务 {task_id} 失败追踪查询失败：{e}")
                failure_count = 0
        
        # 3. 综合复杂度计算
        normalized_failures = min(failure_count / 3.0, 1.0)
        complexity_score = (
            (1 - capability_score) * self.capability_weight
            + normalized_failures * self.failure_weight
        )
        
        # 4. 判定是否需要学习
        should_learn = capability_score < self.learn_threshold or failure_count >= 3
        
        # 5. 判定推荐操作
        if failure_count >= 3:
            recommended_action = "user_intervention"
        elif capability_score < self.learn_threshold:
            recommended_action = "learn"
        elif complexity_score > self.complexity_threshold:
            recommended_action = "learn"
        else:
            recommended_action = "retry"
        
        # 6. 计算评估置信度
        confidence = self._calculate_confidence(
            data_sufficiency=data_sufficiency,
            uncertainty=uncertainty,
            failure_count=failure_count,
            is_near_boundary=is_near_boundary,
        )
        
        # 7. 计算模式建议
        mode_suggestion = self._suggest_mode(
            confidence=confidence,
            complexity_score=complexity_score,
            failure_count=failure_count,
        )
        
        assessment = ComplexityAssessment(
            task_id=task_id,
            complexity_score=complexity_score,
            capability_score=capability_score,
            failure_count=failure_count,
            bottleneck_skills=bottleneck_skills,
            should_learn=should_learn,
            recommended_action=recommended_action,
            confidence=confidence,
            mode_suggestion=mode_suggestion,
            confidence_level=confidence_level,
            learning_reason=learning_reason,
            is_near_boundary=is_near_boundary,
        )
        
        logger.info(
            f"任务 {task_id} 复杂度评估完成："
            f"复杂度={complexity_score:.2f}, "
            f"能力={capability_score:.2f}, "
            f"失败={failure_count}, "
            f"置信度={confidence:.2f}, "
            f"模式建议={mode_suggestion}, "
            f"学习={should_learn}, "
            f"建议={recommended_action}"
        )
        
        return assessment
    
    def _calculate_confidence(
        self,
        data_sufficiency: float,
        uncertainty: float,
        failure_count: int,
        is_near_boundary: bool,
    ) -> float:
        """
        计算评估置信度
        
        基于数据充分性、不确定性、失败次数和能力边界综合计算。
        置信度越高表示评估结果越可靠。
        
        Args:
            data_sufficiency: 数据充分性 0-1
            uncertainty: 不确定性 0-1
            failure_count: 失败次数
            is_near_boundary: 是否接近能力边界
        
        Returns:
            float: 置信度 0-1
        """
        # 基础置信度：数据充分性越高、不确定性越低，置信度越高
        base_confidence = 0.5 * data_sufficiency + 0.5 * (1.0 - uncertainty)
        
        # 失败次数惩罚：失败越多，置信度越低
        failure_penalty = min(failure_count * 0.1, 0.3)
        
        # 能力边界惩罚：接近边界时置信度降低
        boundary_penalty = 0.15 if is_near_boundary else 0.0
        
        confidence = base_confidence - failure_penalty - boundary_penalty
        
        return max(0.0, min(1.0, confidence))
    
    def _suggest_mode(
        self,
        confidence: float,
        complexity_score: float,
        failure_count: int,
    ) -> str:
        """
        根据评估结果推荐决策模式
        
        推荐逻辑：
        - 置信度低（<0.4）→ MINIMAL（保守模式，减少风险）
        - 置信度中等（0.4-0.7）→ ORTHOGONAL（多视角批判）
        - 置信度高（>0.7）且复杂度高 → DEEP_DEBATE（深度辩论）
        - 置信度高且复杂度低 → MINIMAL（简单任务无需复杂决策）
        - 失败次数>=3 → ORTHOGONAL（需要多视角分析失败原因）
        
        注意：当前仅 MINIMAL 模式已实现，此建议仅供参考。
        
        Args:
            confidence: 评估置信度 0-1
            complexity_score: 复杂度评分 0-1
            failure_count: 失败次数
        
        Returns:
            str: 推荐模式名称
        """
        # 失败次数过多时，需要多视角分析
        if failure_count >= 3:
            return DecisionMode.ORTHOGONAL.value
        
        # 置信度很低时，使用保守模式
        if confidence < 0.4:
            return DecisionMode.MINIMAL.value
        
        # 置信度高且复杂度高，需要深度分析
        if confidence > 0.7 and complexity_score > 0.7:
            return DecisionMode.DEEP_DEBATE.value
        
        # 置信度中等或高但复杂度中等，使用正交批判
        if 0.4 <= confidence <= 0.7:
            return DecisionMode.ORTHOGONAL.value
        
        # 默认使用MINIMAL
        return DecisionMode.MINIMAL.value
    
    def _determine_learning_reason(self, assessment: Any) -> str:
        """根据能力评估结果确定学习原因"""
        reasons = []
        
        if assessment.overall_score < 0.6:
            reasons.append(f"能力评分过低({assessment.overall_score:.2f})")
        
        if assessment.uncertainty > 0.6:
            reasons.append(f"不确定性过高({assessment.uncertainty:.2f})")
        
        if assessment.is_near_boundary:
            reasons.append("接近能力边界")
        
        return "；".join(reasons) if reasons else "能力充足"
