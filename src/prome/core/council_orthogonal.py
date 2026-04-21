"""
正交双维度仲裁模式（模式2）实现

4角色流水线：
ProposalGenerator（提案生成） → TheoryCritic（理论批判） → RealityCritic（现实批判） → OrthogonalArbiter（综合仲裁）

固定单轮辩论，不允许回环，共4次调用。
每个角色输出硬上限500 tokens，仲裁角色800 tokens。
"""

import logging
from typing import Any, Dict, List, Optional

from .council_protocols import DecisionMode, CouncilRoleProtocol, ArbiterProtocol, CouncilProtocol
from .council_parser import ResponseParser
from .council_minimal import ProposalGenerator
from prome.foundation.schemas import Action, State

logger = logging.getLogger(__name__)


class TheoryCritic(CouncilRoleProtocol):
    """
    理论批判者——从逻辑和理论层面审查方案
    
    检查方案的逻辑一致性、理论可行性、潜在漏洞。
    不讨论实际资源、成本、时间等现实约束。
    """
    
    def __init__(self, llm: Any):
        self._llm = llm
    
    @property
    def role_name(self) -> str:
        return "TheoryCritic"
    
    async def critique(self, proposal: str, context: Dict[str, Any]) -> Dict[str, Any]:
        default = {
            "opinion": "方案理论可行",
            "confidence": 0.7,
            "suggested_modifications": [],
            "approved": True,
        }
        
        goal = context.get("goal", "未知目标")
        state = context.get("state", "未知状态")
        
        prompt = (
            f"你是理论可行性审查官。你的唯一职责是从逻辑和理论层面审查方案。\n\n"
            f"## 原始目标\n{goal}\n\n"
            f"## 待审查方案\n{proposal}\n\n"
            f"## 审查要点\n"
            f"1. 方案逻辑是否自洽？是否存在内在矛盾？\n"
            f"2. 方案是否与已知理论/知识一致？\n"
            f"3. 方案是否存在理论层面的致命缺陷？\n"
            f"4. 是否有理论上的改进建议？\n\n"
            f"## 强制输出格式（严格遵守）\n"
            f'{{"opinion": "审查意见", "confidence": 0.0-1.0, '
            f'"suggested_modifications": ["修改建议"], "approved": true/false}}'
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
            logger.warning(f"理论批判失败：{e}")
            return default


class RealityCritic(CouncilRoleProtocol):
    """
    现实批判者——从实际资源和约束层面审查方案
    
    检查方案的可行性、资源需求、风险评估。
    不讨论理论逻辑（那是理论批判官的职责）。
    """
    
    def __init__(self, llm: Any):
        self._llm = llm
    
    @property
    def role_name(self) -> str:
        return "RealityCritic"
    
    async def critique(self, proposal: str, context: Dict[str, Any]) -> Dict[str, Any]:
        default = {
            "opinion": "方案现实可行",
            "confidence": 0.7,
            "suggested_modifications": [],
            "approved": True,
        }
        
        goal = context.get("goal", "未知目标")
        state = context.get("state", "未知状态")
        skills = context.get("available_skills", [])
        skills_str = ", ".join([s.get("name", "") for s in skills[:10]]) if skills else "未知"
        
        prompt = (
            f"你是现实可行性审查官。你的唯一职责是从实际资源和约束层面审查方案。\n\n"
            f"## 原始目标\n{goal}\n\n"
            f"## 待审查方案\n{proposal}\n\n"
            f"## 可用技能\n{skills_str}\n\n"
            f"## 审查要点\n"
            f"1. 方案在当前环境下是否可执行？\n"
            f"2. 方案所需的技能/资源是否可用？\n"
            f"3. 方案是否存在实际执行风险？\n"
            f"4. 是否有更简单/更安全的替代方案？\n\n"
            f"## 禁止行为\n"
            f"- 禁止讨论理论逻辑、因果关系（那是理论审查官的职责）\n"
            f"- 禁止给出完整替代方案\n\n"
            f"## 强制输出格式（严格遵守）\n"
            f'{{"opinion": "审查意见", "confidence": 0.0-1.0, '
            f'"suggested_modifications": ["修改建议"], "approved": true/false}}'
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
            logger.warning(f"现实批判失败：{e}")
            return default


class OrthogonalArbiter(ArbiterProtocol):
    """
    正交仲裁者——综合理论批判和现实批判作出最终裁决
    
    裁决原则：
    1. 当理论和现实批判冲突时，优先采纳现实批判
    2. 当两者都判定"不通过"时，必须输出降级方案而非空结果
    3. 禁止输出"需要进一步讨论"——必须做出决定
    """
    
    def __init__(self, llm: Any):
        self._llm = llm
    
    @property
    def role_name(self) -> str:
        return "OrthogonalArbiter"
    
    async def arbitrate(
        self,
        proposal: str,
        opinions: List[Dict[str, Any]],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        default = {
            "final_decision": "modified",
            "final_proposal": proposal,
            "reasoning": "仲裁完成，方案已调整",
            "confidence": 0.6,
            "skill_name": "observe",
            "parameters": {},
        }
        
        goal = context.get("goal", "未知目标")
        
        # 提取理论和现实批判意见
        theory_opinion = opinions[0] if len(opinions) > 0 else {}
        reality_opinion = opinions[1] if len(opinions) > 1 else {}
        
        theory_approved = theory_opinion.get("approved", True)
        reality_approved = reality_opinion.get("approved", True)
        
        theory_opinion_text = theory_opinion.get("opinion", "无意见")
        reality_opinion_text = reality_opinion.get("opinion", "无意见")
        
        prompt = (
            f"你是最终仲裁官。基于理论审查和现实审查的结果，输出可执行的最终方案。\n\n"
            f"## 原始目标\n{goal}\n\n"
            f"## 原始方案\n{proposal}\n\n"
            f"## 理论审查结果\n"
            f"通过: {theory_approved}\n{theory_opinion_text}\n\n"
            f"## 现实审查结果\n"
            f"通过: {reality_approved}\n{reality_opinion_text}\n\n"
            f"## 裁决原则\n"
            f"1. 当理论和现实批判冲突时，优先采纳现实批判\n"
            f"2. 当两者都判定'不通过'时，必须输出降级方案而非空结果\n"
            f"3. 禁止输出'需要进一步讨论'——你必须做出决定\n\n"
            f"## 强制输出格式\n"
            f'{{"final_decision": "approved/modified/rejected", '
            f'"final_proposal": "最终方案描述", '
            f'"reasoning": "裁决理由", '
            f'"confidence": 0.0-1.0, '
            f'"skill_name": "技能名称", '
            f'"parameters": {{参数}}}}'
        )
        
        try:
            # 优先使用异步 API
            if hasattr(self._llm, 'async_generate'):
                response = await self._llm.async_generate(prompt)
            else:
                response = self._llm.generate(prompt)
            
            if isinstance(response, dict):
                return response
            return ResponseParser.parse_arbitration(str(response))
        except Exception as e:
            logger.warning(f"正交仲裁失败：{e}")
            return default


class OrthogonalCouncil(CouncilProtocol):
    """
    正交双维度会谈——4角色固定单轮流水线
    
    ProposalGenerator → TheoryCritic → RealityCritic → OrthogonalArbiter
    
    特点：
    - 固定单轮，不允许回环，共4次LLM调用
    - 每个角色输出硬上限500 tokens，仲裁角色800 tokens
    - 适用于中等复杂度任务（置信度0.4-0.7）
    """
    
    def __init__(self, llm: Any):
        self._proposal_generator = ProposalGenerator(llm)
        self._theory_critic = TheoryCritic(llm)
        self._reality_critic = RealityCritic(llm)
        self._arbiter = OrthogonalArbiter(llm)
    
    @property
    def mode(self) -> DecisionMode:
        return DecisionMode.ORTHOGONAL
    
    async def deliberate(
        self,
        goal: str,
        state: Any,
        perception_result: Any,
        memory: Any,
        executor: Any,
    ) -> Dict[str, Any]:
        deliberation_log = []
        
        # 准备上下文
        context = {
            "goal": goal,
            "state": state.features if hasattr(state, 'features') else str(state),
            "perception_result": perception_result,
            "memory": memory,
            "executor": executor,
        }
        
        # 获取可用技能
        available_skills = []
        if executor and hasattr(executor, 'get_available_skills'):
            try:
                available_skills = executor.get_available_skills()
                context["available_skills"] = available_skills
            except Exception as e:
                logger.warning(f"获取可用技能失败：{e}")
        
        # 获取技能字符串用于prompt
        skills_str = ", ".join(
            [s.get("name", "") for s in (available_skills or [])[:10]]
        ) or "未知"
        
        # Step 1: 提案生成
        logger.info("OrthogonalCouncil: Step 1 - ProposalGenerator")
        proposal = await self._proposal_generator.generate_proposal(context)
        deliberation_log.append({"role": "ProposalGenerator", "output": proposal})
        
        proposal_text = (
            f"技能: {proposal.get('skill_name', 'unknown')}\n"
            f"参数: {proposal.get('parameters', {})}\n"
            f"置信度: {proposal.get('confidence', 0.5)}"
        )
        
        # Step 2: 理论批判
        logger.info("OrthogonalCouncil: Step 2 - TheoryCritic")
        theory_opinion = await self._theory_critic.critique(proposal_text, context)
        deliberation_log.append({"role": "TheoryCritic", "output": theory_opinion})
        
        # Step 3: 现实批判
        logger.info("OrthogonalCouncil: Step 3 - RealityCritic")
        reality_opinion = await self._reality_critic.critique(proposal_text, context)
        deliberation_log.append({"role": "RealityCritic", "output": reality_opinion})
        
        # Step 4: 综合仲裁
        logger.info("OrthogonalCouncil: Step 4 - OrthogonalArbiter")
        opinions = [theory_opinion, reality_opinion]
        arbitration_result = await self._arbiter.arbitrate(
            proposal=proposal_text,
            opinions=opinions,
            context=context,
        )
        deliberation_log.append({"role": "OrthogonalArbiter", "output": arbitration_result})
        
        # 转换为Action
        final_decision = arbitration_result.get("final_decision", "modified")
        skill_name = arbitration_result.get("skill_name", proposal.get("skill_name", "observe"))
        parameters = arbitration_result.get("parameters", proposal.get("parameters", {}))
        
        # 技能存在性检查
        available_names = {s.get("name") for s in available_skills if isinstance(s, dict)} if available_skills else set()
        if skill_name not in available_names and available_names:
            fallback_skill = "observe" if "observe" in available_names else list(available_names)[0]
            logger.warning(f"仲裁指定技能 '{skill_name}' 不可用，回退到 '{fallback_skill}'")
            skill_name = fallback_skill
        
        action = Action(
            skill_name=skill_name,
            parameters=parameters,
        )
        
        # 计算置信度
        base_confidence = arbitration_result.get("confidence", 0.5)
        theory_conf = theory_opinion.get("confidence", 0.5)
        reality_conf = reality_opinion.get("confidence", 0.5)
        confidence = (base_confidence * 0.5 + theory_conf * 0.25 + reality_conf * 0.25)
        
        return {
            "action": action,
            "mode": DecisionMode.ORTHOGONAL,
            "deliberation_log": deliberation_log,
            "confidence": confidence,
        }
