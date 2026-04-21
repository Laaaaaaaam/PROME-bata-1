import logging
from typing import List
import asyncio
from ..foundation.schemas import ExecutionLog, Hypothesis
from ..core.unified_memory import UnifiedMemorySystem
from ..llm.provider import LLMProvider
from .expected_outcome_utils import format_expected_outcome

logger = logging.getLogger(__name__)


class MiddleLoop:
    """Middle loop implementation for failure analysis and hypothesis generation"""

    def __init__(self, memory_manager: UnifiedMemorySystem, llm_provider: LLMProvider):
        self.memory_manager = memory_manager
        self.llm_provider = llm_provider
    
    async def async_run(self, execution_log: ExecutionLog) -> List[Hypothesis]:
        """异步版本运行中间循环以分析失败并生成假设"""
        if execution_log.success:
            return []  # No failure, no need for analysis
        
        # 1. Retrieve similar failed logs
        similar_logs = self.memory_manager.retrieve_execution_logs(
            f"failure {execution_log.action.skill_name} {execution_log.error_delta}"
        )
        
        # 2. Analyze failure and generate hypotheses
        prompt = self._build_prompt(execution_log, similar_logs)
        
        # 使用异步 LLM 调用
        if hasattr(self.llm_provider, 'async_generate'):
            analysis = await self.llm_provider.async_generate(prompt)
        else:
            analysis = self.llm_provider.generate(prompt)
        
        # 3. Parse hypotheses
        hypotheses = self._parse_hypotheses(analysis, execution_log)
        
        # 4. Store hypotheses
        for hypothesis in hypotheses:
            self.memory_manager.store_hypothesis(hypothesis)
        
        return hypotheses
    
    def _build_prompt(self, log: ExecutionLog, similar_logs: list) -> str:
        """Build prompt for failure analysis"""
        similar_logs_str = "\n".join([
            f"- Skill: {l.action.skill_name}, Error: {l.error_delta}"
            for l in similar_logs[:5]  # Limit to 5 similar logs
        ])
        
        prompt = f"""
        Execution log:
        - Skill: {log.action.skill_name}
        - Parameters: {log.action.parameters}
        - Expected outcome: {format_expected_outcome(log.expected_outcome)}
        - Actual feedback: {log.actual_feedback}
        - Error delta: {log.error_delta}
        
        Similar past failures:
        {similar_logs_str}
        
        Analyze why this action failed and generate 3-5 hypotheses for the failure. 
        For each hypothesis, include:
        1. A brief description of the hypothesis
        2. A possible root cause
        3. A proposed solution
        
        Return the hypotheses as a JSON list of objects with fields: description, root_cause, proposed_solution.
        """
        return prompt
    
    def _parse_hypotheses(self, analysis: str, execution_log: ExecutionLog) -> List[Hypothesis]:
        """Parse hypotheses from LLM output"""
        import json
        try:
            hypothesis_data_list = json.loads(analysis)
            hypotheses = []
            for data in hypothesis_data_list:
                hypothesis = Hypothesis(
                    source_log_ids=[execution_log.log_id],
                    problem_statement=data.get("description"),
                    proposed_solution=data.get("proposed_solution"),
                    expected_improvement="Expected to fix the failure",
                    status="PENDING"
                )
                hypotheses.append(hypothesis)
            return hypotheses
        except Exception:
            logger.warning("假设生成失败，使用默认假设", exc_info=True)
            # Fallback to default hypotheses
            return [
                Hypothesis(
                    source_log_ids=[execution_log.log_id],
                    problem_statement="Action parameters incorrect",
                    proposed_solution="Check and correct the parameters",
                    expected_improvement="Parameters will be valid",
                    status="PENDING"
                ),
                Hypothesis(
                    source_log_ids=[execution_log.log_id],
                    problem_statement="Skill implementation issue",
                    proposed_solution="Fix the skill implementation",
                    expected_improvement="Skill will work correctly",
                    status="PENDING"
                ),
                Hypothesis(
                    source_log_ids=[execution_log.log_id],
                    problem_statement="State dependency issue",
                    proposed_solution="Ensure the required state is properly initialized",
                    expected_improvement="State will be correct",
                    status="PENDING"
                )
            ]