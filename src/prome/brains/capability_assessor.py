"""
能力评估器模块
评估任务所需技能与现有技能匹配度，计算能力评分
"""
import logging
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class CapabilityAssessment:
    """能力评估结果"""
    task_id: str
    task_type: str
    skill_match: float  # 技能匹配度 (0-1)
    historical_success: float  # 历史成功率 (0-1)
    knowledge_coverage: float  # 知识覆盖度 (0-1)
    overall_score: float  # 综合评分 (0-1)
    should_learn: bool  # 是否需要学习
    confidence_level: str  # 置信度等级：HIGH/MEDIUM/LOW
    
    uncertainty: float = 0.0  # 总不确定性 (0-1)
    data_sufficiency: float = 1.0  # 数据充分性 (0-1)
    confidence_interval: Tuple[float, float] = (0.0, 1.0)  # 置信区间
    is_near_boundary: bool = False  # 是否接近能力边界
    boundary_description: Optional[str] = None  # 边界描述

    def to_dict(self) -> Dict[str, Any]:
        result = {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "skill_match": self.skill_match,
            "historical_success": self.historical_success,
            "knowledge_coverage": self.knowledge_coverage,
            "overall_score": self.overall_score,
            "should_learn": self.should_learn,
            "confidence_level": self.confidence_level,
            "uncertainty": self.uncertainty,
            "data_sufficiency": self.data_sufficiency,
            "confidence_interval": self.confidence_interval,
            "is_near_boundary": self.is_near_boundary,
            "boundary_description": self.boundary_description
        }
        return result


class CapabilityAssessor:
    """
    能力评估器
    
    评估任务所需技能与现有技能的匹配度，计算能力评分
    算法：能力评分 = 0.4 * 技能匹配度 + 0.4 * 历史成功率 + 0.2 * 知识覆盖度
    """

    def __init__(
        self,
        memory: Any,
        knowledge_base: Optional[Any] = None,
        skill_match_weight: float = 0.4,
        historical_success_weight: float = 0.4,
        knowledge_coverage_weight: float = 0.2
    ):
        """
        初始化能力评估器
        
        Args:
            memory: 统一记忆系统
            knowledge_base: 知识库（可选）
            skill_match_weight: 技能匹配度权重 (默认 0.4)
            historical_success_weight: 历史成功率权重 (默认 0.4)
            knowledge_coverage_weight: 知识覆盖度权重 (默认 0.2)
        """
        self.memory = memory
        self.knowledge_base = knowledge_base
        self.skill_match_weight = skill_match_weight
        self.historical_success_weight = historical_success_weight
        self.knowledge_coverage_weight = knowledge_coverage_weight
        
        logger.info("能力评估器初始化完成")

    async def assess(self, task: Any) -> CapabilityAssessment:
        """
        评估任务能力
        
        Args:
            task: 任务对象（包含 id, description, type 等属性）或字符串任务描述
        
        Returns:
            CapabilityAssessment: 能力评估结果
        """
        # 支持字符串输入：自动包装为伪任务对象
        if isinstance(task, str):
            task_description = task
            task_id = str(id(task))
            task_type = self._infer_task_type(task_description)
        else:
            task_id = getattr(task, 'id', str(id(task)))
            task_type = getattr(task, 'type', self._infer_task_type(task))
            task_description = getattr(task, 'description', str(task))
        
        # 1. 计算技能匹配度
        skill_match = await self._calculate_skill_match(task_description)
        
        # 2. 计算历史成功率
        historical_success = await self._calculate_historical_success(task_type)
        
        # 3. 计算知识覆盖度
        knowledge_coverage = await self._calculate_knowledge_coverage(task_description)
        
        # 4. 计算综合评分
        overall_score = (
            self.skill_match_weight * skill_match +
            self.historical_success_weight * historical_success +
            self.knowledge_coverage_weight * knowledge_coverage
        )
        
        # 5. 不确定性计算
        try:
            uncertainty = self._calculate_uncertainty(
                task_type, skill_match, historical_success, knowledge_coverage
            )
        except Exception as e:
            logger.warning(f"不确定性计算失败：{e}，使用默认值 0.0")
            uncertainty = 0.0
        
        # 6. 数据充分性
        try:
            data_sufficiency = self._calculate_data_sufficiency(task_type)
        except Exception as e:
            logger.warning(f"数据充分性计算失败：{e}，使用默认值 1.0")
            data_sufficiency = 1.0
        
        # 7. 能力边界检测
        try:
            is_near_boundary, boundary_description = self._detect_boundary(
                task_type, overall_score, uncertainty
            )
        except Exception as e:
            logger.warning(f"能力边界检测失败：{e}，使用默认值")
            is_near_boundary = False
            boundary_description = None
        
        # 8. 置信区间
        try:
            confidence_interval = self._calculate_confidence_interval(
                overall_score, uncertainty
            )
        except Exception as e:
            logger.warning(f"置信区间计算失败：{e}，使用默认值 (0.0, 1.0)")
            confidence_interval = (0.0, 1.0)
        
        # 9. 判断是否需要学习（增强版）
        should_learn = (
            overall_score < 0.6 or
            uncertainty > 0.6 or
            is_near_boundary
        )
        
        # 10. 确定置信度等级（增强版）
        if overall_score >= 0.8 and uncertainty < 0.3:
            confidence_level = "HIGH"
        elif overall_score >= 0.5 and uncertainty < 0.5:
            confidence_level = "MEDIUM"
        else:
            confidence_level = "LOW"
        
        assessment = CapabilityAssessment(
            task_id=task_id,
            task_type=task_type,
            skill_match=skill_match,
            historical_success=historical_success,
            knowledge_coverage=knowledge_coverage,
            overall_score=overall_score,
            should_learn=should_learn,
            confidence_level=confidence_level,
            uncertainty=uncertainty,
            data_sufficiency=data_sufficiency,
            confidence_interval=confidence_interval,
            is_near_boundary=is_near_boundary,
            boundary_description=boundary_description
        )
        
        logger.info(
            f"任务 {task_id} 能力评估完成："
            f"评分={overall_score:.2f}, "
            f"技能匹配={skill_match:.2f}, "
            f"历史成功率={historical_success:.2f}, "
            f"知识覆盖={knowledge_coverage:.2f}, "
            f"置信度={confidence_level}"
        )
        
        return assessment

    def _infer_task_type(self, task: Any) -> str:
        """推断任务类型"""
        task_description = str(task).lower()
        
        if any(kw in task_description for kw in ['api', '接口', '调用']):
            return "API_CALL"
        elif any(kw in task_description for kw in ['流程', 'workflow', '业务']):
            return "WORKFLOW"
        elif any(kw in task_description for kw in ['ui', '界面', '点击', '按钮']):
            return "UI_INTERACTION"
        elif any(kw in task_description for kw in ['新', 'unknown', '陌生']):
            return "NEW_TECHNOLOGY"
        else:
            return "GENERAL"

    async def _calculate_skill_match(self, task_description: str) -> float:
        """
        计算技能匹配度
        
        Args:
            task_description: 任务描述
        
        Returns:
            float: 技能匹配度 (0-1)
        """
        try:
            # 从记忆系统检索相关技能
            if hasattr(self.memory, 'retrieve_context'):
                context = await self.memory.retrieve_context(task_description, top_k=10)
                if context and len(context) > 0:
                    # 基于检索到的上下文数量估算匹配度
                    match_ratio = min(len(context) / 10.0, 1.0)
                    logger.debug(f"技能匹配度计算：检索到 {len(context)} 个相关上下文，匹配度={match_ratio:.2f}")
                    return match_ratio
            
            # 默认返回中等匹配度
            return 0.5
            
        except Exception as e:
            logger.warning(f"计算技能匹配度时出错：{e}")
            return 0.5

    async def _calculate_historical_success(self, task_type: str) -> float:
        """
        计算历史成功率
        
        Args:
            task_type: 任务类型
        
        Returns:
            float: 历史成功率 (0-1)
        """
        try:
            # 从记忆系统检索同类任务的历史记录
            if hasattr(self.memory, 'query_by_task_type'):
                logs = await self.memory.query_by_task_type(task_type, limit=50)
                if logs and len(logs) > 0:
                    success_count = sum(1 for log in logs if getattr(log, 'success', False))
                    success_rate = success_count / len(logs)
                    logger.debug(
                        f"历史成功率计算：任务类型={task_type}, "
                        f"总任务={len(logs)}, 成功={success_count}, "
                        f"成功率={success_rate:.2f}"
                    )
                    return success_rate
            
            # 没有历史数据时返回 0.5（中性值）
            return 0.5
            
        except Exception as e:
            logger.warning(f"计算历史成功率时出错：{e}")
            return 0.5

    async def _calculate_knowledge_coverage(self, task_description: str) -> float:
        """
        计算知识覆盖度
        
        Args:
            task_description: 任务描述
        
        Returns:
            float: 知识覆盖度 (0-1)
        """
        try:
            # 如果有知识库，检查相关概念的覆盖情况
            if self.knowledge_base and hasattr(self.knowledge_base, 'has_concept'):
                # 简单实现：提取关键词并检查覆盖率
                keywords = self._extract_keywords(task_description)
                covered_count = sum(
                    1 for kw in keywords 
                    if await self.knowledge_base.has_concept(kw)
                )
                if keywords:
                    coverage = covered_count / len(keywords)
                    logger.debug(
                        f"知识覆盖度计算：关键词={len(keywords)}, "
                        f"覆盖={covered_count}, 覆盖率={coverage:.2f}"
                    )
                    return coverage
            
            # 没有知识库时返回中等覆盖度
            return 0.5
            
        except Exception as e:
            logger.warning(f"计算知识覆盖度时出错：{e}")
            return 0.5

    def _calculate_uncertainty(
        self,
        task_type: str,
        skill_match: float,
        historical_success: float,
        knowledge_coverage: float
    ) -> float:
        """
        计算不确定性（轻量级）
        
        基于三个维度的不一致性估计不确定性：
        - 如果三个维度评分差异大 → 不确定性高
        - 如果数据不足 → 不确定性高
        
        Args:
            task_type: 任务类型
            skill_match: 技能匹配度 (0-1)
            historical_success: 历史成功率 (0-1)
            knowledge_coverage: 知识覆盖度 (0-1)
        
        Returns:
            float: 不确定性 (0-1)
        """
        scores = [skill_match, historical_success, knowledge_coverage]
        
        if len(scores) > 1:
            variance = float(np.var(scores))
        else:
            variance = 0.0
        
        data_sufficiency = self._calculate_data_sufficiency(task_type)
        
        uncertainty = 0.5 * variance * 4 + 0.5 * (1.0 - data_sufficiency)
        
        return min(1.0, max(0.0, uncertainty))
    
    def _calculate_data_sufficiency(self, task_type: str) -> float:
        """
        计算数据充分性
        
        基于该任务类型的历史数据量估计数据是否充分：
        - 0 条数据 → 0.0
        - 10 条数据 → 约 0.5
        - 50 条数据 → 约 0.8
        - 100+ 条数据 → 0.9-1.0
        
        Args:
            task_type: 任务类型
        
        Returns:
            float: 数据充分性 (0-1)
        """
        if not self.memory:
            return 0.5
        
        try:
            count = self.memory.query_count_by_type(task_type)
            if not isinstance(count, (int, float)):
                logger.warning(
                    f"memory.query_count_by_type 返回非数值类型: {type(count).__name__}"
                )
                count = 0
        except Exception as e:
            logger.warning(f"获取任务数据量失败：{e}")
            count = 0
        
        if count <= 0:
            return 0.0
        
        sufficiency = float(np.log(count + 1) / np.log(101))
        return min(1.0, max(0.0, sufficiency))
    
    def _detect_boundary(
        self,
        task_type: str,
        overall_score: float,
        uncertainty: float
    ) -> Tuple[bool, Optional[str]]:
        """
        检测能力边界
        
        判定条件：
        1. 评分在 0.3-0.6 之间 + 不确定性 > 0.5 → 不确定区域
        2. 评分 < 0.3 → 可能超出能力边界
        
        Args:
            task_type: 任务类型
            overall_score: 综合评分 (0-1)
            uncertainty: 不确定性 (0-1)
        
        Returns:
            Tuple[bool, Optional[str]]: (是否接近边界, 边界描述)
        """
        is_near = False
        description = None
        
        if 0.3 <= overall_score <= 0.6 and uncertainty > 0.5:
            is_near = True
            description = (
                f"任务类型 '{task_type}' 评分 {overall_score:.2f} "
                f"处于不确定区域，不确定性 {uncertainty:.2f}"
            )
        elif overall_score < 0.3:
            is_near = True
            description = (
                f"任务类型 '{task_type}' 评分 {overall_score:.2f} "
                f"可能超出能力边界"
            )
        
        return is_near, description
    
    def _calculate_confidence_interval(
        self,
        overall_score: float,
        uncertainty: float
    ) -> Tuple[float, float]:
        """
        计算置信区间（简化版）
        
        使用不确定性的 50% 作为边际
        
        Args:
            overall_score: 综合评分 (0-1)
            uncertainty: 不确定性 (0-1)
        
        Returns:
            Tuple[float, float]: (下限, 上限)
        """
        margin = uncertainty * 0.5
        lower = max(0.0, overall_score - margin)
        upper = min(1.0, overall_score + margin)
        return (lower, upper)

    def _extract_keywords(self, text: str) -> List[str]:
        """提取关键词（简单实现）"""
        # 简单分词，实际应用中可以使用更高级的 NLP 技术
        import re
        words = re.findall(r'\b\w+\b', text.lower())
        # 过滤停用词
        stop_words = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being'}
        return [w for w in words if w not in stop_words and len(w) > 2]
