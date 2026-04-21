"""
增强版 Middle Loop 实现
集成向量数据库错误检索和持续学习机制
"""
import json
import logging
from typing import List, Dict, Any, Optional, Tuple, Union
from datetime import datetime

from ..foundation.schemas import ExecutionLog, Hypothesis
from ..core.error_extractor import ErrorFeatureExtractor
from ..core.unified_memory import UnifiedMemorySystem
from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class EnhancedMiddleLoop:
    """
    增强版 Middle Loop
    实现基于向量数据库的错误检索和持续学习机制
    """

    def __init__(
        self,
        memory: UnifiedMemorySystem,
        llm_provider: LLMProvider,
        similarity_threshold: float = 0.7
    ):
        """
        初始化增强版 Middle Loop

        Args:
            memory: 统一记忆系统
            llm_provider: LLM 提供者
            similarity_threshold: 相似度阈值
        """
        self.memory = memory
        self.llm_provider = llm_provider
        self.error_extractor = ErrorFeatureExtractor()
        self.similarity_threshold = similarity_threshold

        logger.info("增强版 Middle Loop 初始化完成")
    
    def _format_expected_outcome(self, expected_outcome: Union[str, Dict[str, Any]]) -> str:
        """
        格式化 expected_outcome 为字符串（兼容新旧格式）
        
        Args:
            expected_outcome: 字符串或 ExpectedOutcome 字典
            
        Returns:
            str: 格式化后的字符串
        """
        if isinstance(expected_outcome, dict):
            # 新格式：ExpectedOutcome 字典
            return expected_outcome.get("description", str(expected_outcome))
        else:
            # 旧格式：字符串
            return str(expected_outcome)
    
    def analyze_failure(self, execution_log: ExecutionLog) -> Tuple[List[Hypothesis], Dict[str, Any]]:
        """
        分析失败并生成假设
        
        Args:
            execution_log: 执行日志
            
        Returns:
            (假设列表，分析结果)
        """
        if execution_log.success:
            logger.info("执行成功，无需分析")
            return [], {}
        
        logger.info(f"开始分析失败案例：{execution_log.log_id}")
        
        error_features = self.error_extractor.extract_features(execution_log)
        searchable_text = self.error_extractor.create_searchable_text(execution_log)
        
        similar_errors = self.memory.retrieve_similar_errors(
            error_description=searchable_text,
            skill_name=execution_log.action.skill_name,
            n_results=5
        )
        
        successful_solutions = self.memory.retrieve_successful_solutions(
            skill_name=execution_log.action.skill_name,
            n_results=3
        )
        
        pattern_suggestions = self.error_extractor.get_error_pattern_suggestions(
            error_features['error_type']
        )
        
        analysis_result = {
            "error_features": error_features,
            "similar_errors": similar_errors,
            "successful_solutions": successful_solutions,
            "pattern_suggestions": pattern_suggestions,
            "analysis_timestamp": datetime.utcnow().isoformat()
        }
        
        hypotheses = self._generate_hypotheses_with_context(
            execution_log, 
            similar_errors, 
            successful_solutions,
            error_features
        )
        
        for hypothesis in hypotheses:
            self.memory.store_hypothesis(hypothesis)
        
        self.memory.store_error_case(execution_log)
        
        logger.info(f"分析完成，生成 {len(hypotheses)} 个假设")
        
        return hypotheses, analysis_result
    
    def _generate_hypotheses_with_context(
        self,
        execution_log: ExecutionLog,
        similar_errors: List[Dict[str, Any]],
        successful_solutions: List[Dict[str, Any]],
        error_features: Dict[str, Any]
    ) -> List[Hypothesis]:
        """
        基于上下文生成假设
        
        Args:
            execution_log: 执行日志
            similar_errors: 相似错误列表
            successful_solutions: 成功解决方案列表
            error_features: 错误特征
            
        Returns:
            假设列表
        """
        prompt = self._build_enhanced_prompt(
            execution_log, 
            similar_errors, 
            successful_solutions,
            error_features
        )
        
        try:
            analysis = self.llm_provider.generate(prompt)
            hypotheses = self._parse_hypotheses(analysis, execution_log)
            return hypotheses
        except Exception as e:
            logger.error(f"LLM 生成假设失败：{e}")
            return self._generate_fallback_hypotheses(execution_log, similar_errors, error_features)
    
    def _build_enhanced_prompt(
        self,
        log: ExecutionLog,
        similar_errors: List[Dict[str, Any]],
        successful_solutions: List[Dict[str, Any]],
        error_features: Dict[str, Any]
    ) -> str:
        """构建增强版提示"""
        
        similar_errors_str = self._format_similar_errors(similar_errors)
        successful_solutions_str = self._format_successful_solutions(successful_solutions)
        
        prompt = f"""
你是一个智能错误分析专家。请分析以下执行失败案例，并生成改进假设。

## 当前失败案例
- 技能：{log.action.skill_name}
- 参数：{log.action.parameters}
- 预期结果：{self._format_expected_outcome(log.expected_outcome)}
- 实际反馈：{log.actual_feedback}
- 错误信息：{log.error_delta}
- 错误类型：{error_features['error_type']}
- 错误类别：{error_features['error_category']}
- 严重性：{error_features['severity']}

## 历史相似错误案例
{similar_errors_str}

## 成功解决方案参考
{successful_solutions_str}

## 分析要求
请基于以上信息，生成 3-5 个具体的改进假设。每个假设应包含：
1. **问题描述**: 简要描述问题的根本原因
2. **解决方案**: 具体的改进措施
3. **预期效果**: 实施后预期的改进效果
4. **优先级**: 高/中/低

请以 JSON 数组格式返回，每个元素包含字段:
- problem_statement: 问题描述
- proposed_solution: 解决方案
- expected_improvement: 预期效果
- priority: 优先级
"""
        return prompt
    
    def _format_similar_errors(self, similar_errors: List[Dict[str, Any]]) -> str:
        """格式化相似错误"""
        if not similar_errors:
            return "暂无相似错误案例"
        
        formatted = []
        for i, error in enumerate(similar_errors[:3], 1):
            similarity = error.get('similarity', 0)
            metadata = error.get('metadata', {})
            
            formatted.append(f"""
### 相似案例 {i} (相似度：{similarity:.2%})
- 技能：{metadata.get('skill_name', 'unknown')}
- 错误类型：{metadata.get('error_type', 'unknown')}
- 时间：{metadata.get('timestamp', 'unknown')}
- 参数：{metadata.get('parameters', {})}
""")
        
        return "\n".join(formatted)
    
    def _format_successful_solutions(self, successful_solutions: List[Dict[str, Any]]) -> str:
        """格式化成功解决方案"""
        if not successful_solutions:
            return "暂无成功解决方案参考"
        
        formatted = []
        for i, solution in enumerate(successful_solutions[:2], 1):
            metadata = solution.get('metadata', {})
            
            formatted.append(f"""
### 成功案例 {i}
- 技能：{metadata.get('skill_name', 'unknown')}
- 参数：{metadata.get('parameters', {})}
- 时间：{metadata.get('timestamp', 'unknown')}
""")
        
        return "\n".join(formatted)
    
    def _parse_hypotheses(self, analysis: str, execution_log: ExecutionLog) -> List[Hypothesis]:
        """解析 LLM 输出的假设"""
        try:
            hypothesis_data_list = json.loads(analysis)
            hypotheses = []
            
            for data in hypothesis_data_list:
                hypothesis = Hypothesis(
                    source_log_ids=[execution_log.log_id],
                    problem_statement=data.get("problem_statement", ""),
                    proposed_solution=data.get("proposed_solution", ""),
                    expected_improvement=data.get("expected_improvement", ""),
                    status="PENDING"
                )
                hypotheses.append(hypothesis)
            
            return hypotheses
            
        except Exception as e:
            logger.error(f"解析假设失败：{e}")
            return self._generate_fallback_hypotheses(execution_log, [], {})
    
    def _generate_fallback_hypotheses(
        self,
        execution_log: ExecutionLog,
        similar_errors: List[Dict[str, Any]],
        error_features: Dict[str, Any]
    ) -> List[Hypothesis]:
        """生成后备假设"""
        hypotheses = []
        
        error_type = error_features.get('error_type', 'unknown')
        suggestions = self.error_extractor.get_error_pattern_suggestions(error_type)
        
        for i, suggestion in enumerate(suggestions[:3], 1):
            hypothesis = Hypothesis(
                source_log_ids=[execution_log.log_id],
                problem_statement=f"错误类型：{error_type}",
                proposed_solution=suggestion,
                expected_improvement="预期解决当前错误",
                status="PENDING"
            )
            hypotheses.append(hypothesis)
        
        return hypotheses
    
    def learn_from_success(self, execution_log: ExecutionLog):
        """
        从成功案例中学习
        
        Args:
            execution_log: 成功的执行日志
        """
        if not execution_log.success:
            logger.warning("尝试从失败案例学习，忽略")
            return
        
        self.memory.store_success_case(execution_log)
        logger.info(f"成功案例已存储：{execution_log.log_id}")
    
    def update_hypothesis_status(self, hypothesis_id: str, status: str) -> bool:
        """
        更新假设状态
        
        Args:
            hypothesis_id: 假设 ID
            status: 新状态
            
        Returns:
            是否成功
        """
        return self.memory.update_hypothesis_status(hypothesis_id, status)
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """
        获取错误统计信息
        
        Returns:
            统计信息字典
        """
        return self.memory.get_error_statistics()
    
    def find_similar_past_errors(
        self, 
        error_description: str,
        skill_name: Optional[str] = None,
        min_similarity: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        查找历史相似错误
        
        Args:
            error_description: 错误描述
            skill_name: 技能名称（可选）
            min_similarity: 最小相似度
            
        Returns:
            相似错误列表
        """
        similar_errors = self.memory.retrieve_similar_errors(
            error_description=error_description,
            skill_name=skill_name,
            limit=n_results
        )
        filtered_errors = [
            error for error in similar_errors 
            if error.get('similarity', 0) >= min_similarity
        ]
        
        logger.info(f"找到 {len(filtered_errors)} 个相似度 >= {min_similarity} 的错误")
        
        return filtered_errors
    
    def get_solution_recommendations(
        self,
        skill_name: str,
        error_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取解决方案推荐
        
        Args:
            skill_name: 技能名称
            error_type: 错误类型（可选）
            
        Returns:
            推荐方案字典
        """
        recommendations = {
            "successful_cases": self.memory.retrieve_successful_solutions(skill_name, limit=5),
            "pattern_suggestions": self.error_extractor.get_error_pattern_suggestions(error_type or 'unknown'),
            "statistics": self.get_error_statistics()
        }
        
        return recommendations
