"""
极简自我仲裁模式——会谈决策最小可用版本

流程：ProposalGenerator 输出初步方案 → SelfArbiter 自我仲裁 → 输出最终决策

使用同一LLM实例，以不同prompt分别扮演"提案者"和"仲裁者"角色。
"""

import logging
from typing import Any, Dict, List, Optional

from .council_protocols import DecisionMode, CouncilRoleProtocol, ArbiterProtocol, CouncilProtocol
from .council_parser import ResponseParser
from prome.foundation.schemas import Action, State

logger = logging.getLogger(__name__)


class ProposalGenerator(CouncilRoleProtocol):
    """
    提案生成器——生成初步决策方案
    
    复用现有的 LLMDecisionStrategy 逻辑，将目标、状态、感知结果、可用技能
    整合为 prompt，请求 LLM 生成初步方案。
    """
    
    def __init__(self, llm_provider: Any) -> None:
        self._llm = llm_provider
    
    @property
    def role_name(self) -> str:
        return "ProposalGenerator"
    
    async def critique(
        self,
        proposal: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """提案生成器不执行批判，此方法用于生成提案"""
        return await self.generate_proposal(context)
    
    async def generate_proposal(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成初步方案
        
        Args:
            context: 包含 goal, state, perception_result, available_skills
        
        Returns:
            Dict with skill_name, parameters, confidence
        """
        default = {
            "skill_name": "observe",
            "parameters": {"target": "all"},
            "confidence": 0.3,
        }
        
        if not self._llm or not hasattr(self._llm, 'generate'):
            logger.warning("LLM提供者不可用，使用默认方案")
            return default
        
        goal = context.get("goal", "")
        state = context.get("state", {})
        perception = context.get("perception_result", {})
        skills = context.get("available_skills", [])
        
        skills_str = "\n".join([
            f"- {s.get('name', 'unknown')}: {s.get('schema', '')}" for s in skills
        ])
        
        prompt = (
            f"任务目标: {goal}\n"
            f"当前状态: {state}\n"
            f"感知结果: {perception}\n"
            f"可用技能: {skills_str}\n\n"
            f"请以JSON格式输出下一步行动方案：\n"
            f'{{"skill_name": "技能名称", "parameters": {{参数}}, "confidence": 置信度0-1}}'
        )
        
        try:
            # 优先使用异步 API
            if hasattr(self._llm, 'async_generate'):
                response = await self._llm.async_generate(prompt)
            else:
                response = self._llm.generate(prompt)
            
            if isinstance(response, dict):
                parsed = response
            else:
                parsed = ResponseParser.parse_opinion(str(response))
            
            return {
                "skill_name": parsed.get("skill_name", default["skill_name"]),
                "parameters": parsed.get("parameters", default["parameters"]),
                "confidence": parsed.get("confidence", default["confidence"]),
            }
        except Exception as e:
            logger.warning(f"提案生成失败：{e}")
            return default


class SelfArbiter(CouncilRoleProtocol):
    """
    自我仲裁者——对提案进行自我审视和批判
    
    使用同一LLM实例，但使用不同的prompt，从批判性视角审视提案的合理性。
    """
    
    def __init__(self, llm_provider: Any) -> None:
        self._llm = llm_provider
    
    @property
    def role_name(self) -> str:
        return "SelfArbiter"
    
    async def critique(
        self,
        proposal: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        对提案进行自我批判审查
        
        Args:
            proposal: 提案描述
            context: 上下文信息
        
        Returns:
            评审意见（opinion, confidence, suggested_modifications, approved）
        """
        default = {
            "opinion": "提案基本可行",
            "confidence": 0.6,
            "suggested_modifications": [],
            "approved": True,
        }
        
        if not self._llm or not hasattr(self._llm, 'generate'):
            logger.warning("LLM提供者不可用，默认通过")
            return default
        
        goal = context.get("goal", "")
        state = context.get("state", {})
        
        prompt = (
            f"你是一位严格的决策审查专家。请审查以下行动方案：\n\n"
            f"任务目标: {goal}\n"
            f"当前状态: {state}\n"
            f"拟定方案: {proposal}\n\n"
            f"请从以下角度审查：\n"
            f"1. 方案是否与目标一致？\n"
            f"2. 方案是否考虑了当前状态？\n"
            f"3. 是否有更好的替代方案？\n"
            f"4. 方案是否存在明显风险？\n\n"
            f"请以JSON格式输出审查结果：\n"
            f'{{"opinion": "审查意见", "confidence": 置信度0-1, '
            f'"suggested_modifications": ["修改建议"], "approved": 是否通过}}'
        )
        
        try:
            # 优先使用异步 API
            if hasattr(self._llm, 'async_generate'):
                response = await self._llm.async_generate(prompt)
            else:
                response = self._llm.generate(prompt)
            
            if isinstance(response, dict):
                return response
            return ResponseParser.parse_opinion(str(response))
        except Exception as e:
            logger.warning(f"自我仲裁失败：{e}")
            return default


class MinimalCouncilArbiter(ArbiterProtocol):
    """
    极简仲裁者——综合提案和仲裁意见作出最终裁决
    
    逻辑规则（不依赖LLM）：
    - 仲裁者confidence > 0.7 且 approved → 直接通过
    - 仲裁者confidence > 0.5 且 approved → 通过但降低confidence
    - 仲裁者 approved=False → 回退到默认observe
    - 解析错误 → 回退到默认observe
    """
    
    @property
    def role_name(self) -> str:
        return "MinimalCouncilArbiter"
    
    async def arbitrate(
        self,
        proposal: str,
        opinions: List[Dict[str, Any]],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        作出最终裁决
        
        Args:
            proposal: 原始提案
            opinions: 评审意见列表（当前只有SelfArbiter一条）
            context: 上下文信息
        
        Returns:
            最终裁决（final_decision, final_proposal, reasoning, confidence）
        """
        if not opinions:
            return {
                "final_decision": "approved",
                "final_proposal": proposal,
                "reasoning": "无评审意见，直接通过",
                "confidence": 0.5,
            }
        
        arbiter_opinion = opinions[0]
        parse_error = arbiter_opinion.get("parse_error", False)
        approved = arbiter_opinion.get("approved", False)
        confidence = arbiter_opinion.get("confidence", 0.3)
        opinion_text = arbiter_opinion.get("opinion", "")
        modifications = arbiter_opinion.get("suggested_modifications", [])
        
        if parse_error:
            return {
                "final_decision": "rejected",
                "final_proposal": "observe",
                "reasoning": "仲裁意见解析失败，回退到默认方案",
                "confidence": 0.2,
            }
        
        if not approved:
            return {
                "final_decision": "rejected",
                "final_proposal": "observe",
                "reasoning": f"仲裁者否决提案: {opinion_text}",
                "confidence": 0.3,
            }
        
        if confidence > 0.7:
            return {
                "final_decision": "approved",
                "final_proposal": proposal,
                "reasoning": f"仲裁者高度认可: {opinion_text}",
                "confidence": confidence,
            }
        
        # confidence 0.5-0.7：通过但降低置信度
        return {
            "final_decision": "approved",
            "final_proposal": proposal,
            "reasoning": f"仲裁者基本认可: {opinion_text}，修改建议: {modifications}",
            "confidence": confidence * 0.8,
        }


class MinimalCouncil(CouncilProtocol):
    """
    极简会谈协调器——编排"提案→仲裁→决策"流程
    
    实现 CouncilProtocol 接口，可集成到 UnifiedExecutionEngine。
    """
    
    def __init__(self, llm_provider: Any) -> None:
        self._proposal_generator = ProposalGenerator(llm_provider)
        self._self_arbiter = SelfArbiter(llm_provider)
        self._final_arbiter = MinimalCouncilArbiter()
        self._parser = ResponseParser()
    
    @property
    def mode(self) -> DecisionMode:
        return DecisionMode.MINIMAL
    
    async def deliberate(
        self,
        goal: str,
        state: Any,
        perception_result: Any,
        memory: Any,
        executor: Any,
    ) -> Dict[str, Any]:
        """
        执行一轮极简会谈决策
        
        流程：
        1. ProposalGenerator 生成初步方案
        2. SelfArbiter 对方案进行批判审查
        3. MinimalCouncilArbiter 综合裁决
        """
        deliberation_log = []
        
        # 步骤1：生成提案
        logger.info("[MinimalCouncil] 步骤1：生成提案")
        context = {
            "goal": goal,
            "state": state.features if hasattr(state, 'features') else str(state),
            "perception_result": perception_result,
            "available_skills": executor.get_available_skills() if executor else [],
        }
        
        proposal = await self._proposal_generator.generate_proposal(context)
        deliberation_log.append({
            "step": "proposal",
            "role": self._proposal_generator.role_name,
            "result": proposal,
        })
        logger.info(f"[MinimalCouncil] 提案: {proposal}")
        
        # 步骤2：自我仲裁
        logger.info("[MinimalCouncil] 步骤2：自我仲裁")
        proposal_str = f"技能={proposal.get('skill_name')}, 参数={proposal.get('parameters')}"
        critique_result = await self._self_arbiter.critique(proposal_str, context)
        deliberation_log.append({
            "step": "critique",
            "role": self._self_arbiter.role_name,
            "result": critique_result,
        })
        logger.info(f"[MinimalCouncil] 仲裁: {critique_result}")
        
        # 步骤3：最终裁决
        logger.info("[MinimalCouncil] 步骤3：最终裁决")
        final_decision = await self._final_arbiter.arbitrate(
            proposal_str, [critique_result], context
        )
        deliberation_log.append({
            "step": "arbitration",
            "role": self._final_arbiter.role_name,
            "result": final_decision,
        })
        logger.info(f"[MinimalCouncil] 裁决: {final_decision}")
        
        # 步骤4：生成 Action（含回退技能存在性检查）
        available_skills = executor.get_available_skills() if executor else []
        available_names = {s.get("name") for s in available_skills if isinstance(s, dict)}
        fallback_skill = "observe" if "observe" in available_names else (
            list(available_names)[0] if available_names else None
        )

        if final_decision.get("final_decision") == "approved":
            proposed_skill = proposal.get("skill_name", "observe")
            if proposed_skill in available_names or not available_names:
                action_skill = proposed_skill
            else:
                logger.warning(f"提案技能 '{proposed_skill}' 不在可用列表中，使用回退技能")
                action_skill = fallback_skill if fallback_skill else proposed_skill

            action = Action(
                skill_name=action_skill,
                parameters=proposal.get("parameters", {}),
            )
        else:
            if fallback_skill is None:
                logger.error("仲裁否决提案且无可回退技能")
                action = Action(
                    skill_name="observe",
                    parameters={"target": "all"},
                )
            else:
                action = Action(
                    skill_name=fallback_skill,
                    parameters={"target": "all"},
                )
        
        return {
            "action": action,
            "mode": DecisionMode.MINIMAL,
            "deliberation_log": deliberation_log,
            "confidence": final_decision.get("confidence", 0.3),
        }


class CouncilDecisionStrategy:
    """
    会谈决策策略——适配 DecisionStrategyProtocol 接口
    
    将 MinimalCouncil 包装为标准的 DecisionStrategyProtocol 实现，
    可无缝集成到 UnifiedExecutionEngine。
    """
    
    def __init__(self, llm_provider: Any) -> None:
        self._council = MinimalCouncil(llm_provider)
    
    async def decide(
        self,
        goal: str,
        state: State,
        perception_result: Any,
        memory: Any,
        executor: Any,
    ) -> Action:
        """执行会谈决策并返回 Action"""
        result = await self._council.deliberate(
            goal, state, perception_result, memory, executor
        )
        return result["action"]
