"""
决策策略实现
"""

import logging
from typing import Any, Dict, List, Optional

from ..protocols import DecisionStrategyProtocol
from ...foundation.schemas import Action, State

logger = logging.getLogger(__name__)


class DecisionStrategy:
    def __init__(self, strategy: DecisionStrategyProtocol):
        self._strategy = strategy

    async def decide(
        self,
        goal: str,
        state: State,
        perception_result: Any,
        memory: Any,
        executor: Any,
    ) -> Action:
        return await self._strategy.decide(
            goal, state, perception_result, memory, executor
        )

    def __repr__(self) -> str:
        return f"DecisionStrategy({self._strategy.__class__.__name__})"


class LLMDecisionStrategy:
    def __init__(self, llm_provider: Any):
        self._llm = llm_provider

    async def decide(
        self,
        goal: str,
        state: State,
        perception_result: Any,
        memory: Any,
        executor: Any,
    ) -> Action:
        if not hasattr(self._llm, 'generate'):
            return _default_fallback_decide(state, perception_result)

        try:
            context = memory.retrieve_context(state) if memory else {}
            available_skills = executor.get_available_skills() if executor else []

            skills_str = "\n".join([
                f"- {s['name']}: {s.get('schema', '')}" for s in available_skills
            ])

            prompt = (
                f"Goal: {goal}\n"
                f"State: {state.features}\n"
                f"Perception: {_perception_to_dict(perception_result)}\n"
                f"Skills: {skills_str}\n"
                f"Decide next action as JSON: {{\"skill_name\": \"...\", \"parameters\": {{...}}}}"
            )

            # 优先使用异步 API
            if hasattr(self._llm, 'async_generate'):
                response = await self._llm.async_generate(prompt)
            else:
                response = self._llm.generate(prompt)
            
            if isinstance(response, dict) and "skill_name" in response:
                return Action(
                    skill_name=response["skill_name"],
                    parameters=response.get("parameters", {}),
                )
        except Exception as e:
            logger.warning(f"LLM 决策失败：{e}，使用默认策略")

        return _default_fallback_decide(state, perception_result)


class RuleBasedDecisionStrategy:
    async def decide(
        self,
        goal: str,
        state: State,
        perception_result: Any,
        memory: Any,
        executor: Any,
    ) -> Action:
        return _default_fallback_decide(state, perception_result)


class AlwaysSucceedDecisionStrategy:
    async def decide(
        self,
        goal: str,
        state: State,
        perception_result: Any,
        memory: Any,
        executor: Any,
    ) -> Action:
        return Action(skill_name="observe", parameters={"target": "all"})


def _default_fallback_decide(state: State, perception_result: Any) -> Action:
    if perception_result and hasattr(perception_result, 'get_first_element_position'):
        pos = perception_result.get_first_element_position()
        if pos is not None:
            return Action(
                skill_name="click",
                parameters={"x": pos[0], "y": pos[1]},
            )
    return Action(skill_name="observe", parameters={"target": "all"})


def _perception_to_dict(perception_result: Any) -> str:
    if perception_result is None:
        return "no perception"
    if hasattr(perception_result, 'to_dict'):
        return str(perception_result.to_dict())
    if hasattr(perception_result, 'metadata'):
        return str(perception_result.metadata)
    return str(perception_result)
