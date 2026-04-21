import json
import time
import asyncio
from typing import Optional, Union
from ..foundation.schemas import State, Action, ExecutionLog
from ..core.unified_executor import UnifiedSkillExecutor
from ..core.unified_memory import UnifiedMemorySystem
from ..core.expected_outcome import ExpectedOutcome
from ..llm.provider import LLMProvider


def _normalize_expected_outcome(
    outcome: Union[str, ExpectedOutcome, dict, None]
) -> ExpectedOutcome:
    """
    标准化 expected_outcome 为新格式（向后兼容）
    
    Args:
        outcome: 旧格式（字符串）或新格式（ExpectedOutcome/字典）
    
    Returns:
        ExpectedOutcome: 标准化的预期结果
    """
    if outcome is None:
        return ExpectedOutcome(description="")
    elif isinstance(outcome, ExpectedOutcome):
        return outcome
    elif isinstance(outcome, dict):
        return ExpectedOutcome.from_dict(outcome)
    elif isinstance(outcome, str):
        return ExpectedOutcome.from_string(outcome)
    else:
        return ExpectedOutcome(description=str(outcome))

class InnerLoop:
    def __init__(
        self,
        memory: UnifiedMemorySystem,
        skills: UnifiedSkillExecutor,
        llm_client: LLMProvider,
        executor: Optional[UnifiedSkillExecutor] = None,
    ):
        self.memory = memory
        self._skills = skills
        self.llm_client = llm_client
        self._executor = executor or UnifiedSkillExecutor(skill_registry=None)

    @property
    def executor(self) -> UnifiedSkillExecutor:
        return self._executor

    @property
    def skills(self) -> UnifiedSkillExecutor:
        return self._skills

    async def async_step(self, current_state: State, goal: str) -> State:
        """
        异步版本执行单个 Inner Loop 的迭代：感知 -> 推理 -> 行动 -> 日志。
        """
        # 1. 召回认知记忆 (Perceive & Recall)
        context = self.memory.retrieve_context(current_state)
        available_skills = self._executor.get_available_skills()

        # 2. 动态规划与推理 (Think / ReAct)
        react_prompt = self._build_react_prompt(current_state, goal, context, available_skills)
        
        # 使用异步 LLM 调用
        if hasattr(self.llm_client, 'async_generate'):
            llm_response = await self.llm_client.async_generate(react_prompt)
        else:
            llm_response = self.llm_client.generate(react_prompt)
        
        if isinstance(llm_response, str):
            try:
                llm_response = json.loads(llm_response)
            except json.JSONDecodeError:
                try:
                    json_start = llm_response.find('{')
                    json_end = llm_response.rfind('}') + 1
                    if json_start != -1 and json_end > 0:
                        llm_response = json.loads(llm_response[json_start:json_end])
                    else:
                        llm_response = {}
                except json.JSONDecodeError:
                    llm_response = {}
        
        thought = llm_response.get("thought", "")
        action_data = llm_response.get("action", {})
        expected_outcome = llm_response.get("expected_outcome", "")
        
        if not action_data:
            print("Agent decided to wait or failed to generate an action.")
            return current_state

        action = Action(
            skill_name=action_data["skill_name"],
            parameters=action_data["parameters"]
        )

        # 3. 统一执行 (Act) - 通过 UnifiedSkillExecutor
        try:
            result = self._executor.execute_sync(action, from_state_id=current_state.state_id)
            success = result.get("success", False)
            error_delta = result.get("message") if not success else None
            actual_feedback = result
        except Exception as e:
            actual_feedback = {"error": str(e), "success": False}
            success = False
            error_delta = f"Execution crash: {str(e)}"

        # 4. 获取执行后状态 (Observe)
        post_state = self._get_new_state(current_state)

        # 5. 生成并存储执行日志 (Log)
        normalized_outcome = _normalize_expected_outcome(expected_outcome)
        
        execution_log = ExecutionLog(
            pre_state=current_state,
            action=action,
            expected_outcome=normalized_outcome.to_dict(),  # 保存完整结构化数据
            actual_feedback=actual_feedback,
            post_state=post_state,
            success=success,
            error_delta=error_delta
        )
        self.memory.store_log(execution_log)

        return post_state

    def _build_react_prompt(self, state: State, goal: str, context: dict, skills: list) -> str:
        """构建 ReAct 模式的 prompt"""
        skills_str = "\n".join([f"- {skill['name']}: {skill['schema']}" for skill in skills])
        context_str = f"Recent logs: {len(context.get('recent_logs', []))} items\n"
        
        prompt = """
        You are an intelligent agent. Your goal is: {goal}
        
        Current state: {state.features}
        
        Available context:
        {context_str}
        
        Available skills:
        {skills_str}
        
        Please generate a thought about what to do next, then select an action to execute.
        Return your response as a JSON object with the following fields:
        {{
            "thought": "Your reasoning here",
            "action": {{
                "skill_name": "name_of_skill",
                "parameters": {{"param1": "value1", "param2": "value2"}}
            }},
            "expected_outcome": "What you expect to happen"
        }}
        """
        return prompt.format(goal=goal, state=state, context_str=context_str, skills_str=skills_str)

    def _get_new_state(self, old_state: State) -> State:
        """获取执行后的新状态"""
        from datetime import datetime
        from uuid import uuid4
        
        # 简单实现：基于旧状态创建新状态
        new_features = old_state.features.copy()
        new_features["last_updated"] = datetime.utcnow().isoformat()
        
        return State(
            state_id=str(uuid4()),
            timestamp=datetime.utcnow(),
            features=new_features,
            raw_context=old_state.raw_context
        )
    
    def run(self, current_state: State, goal: str) -> ExecutionLog:
        """Run the inner loop to select and execute an action"""
        # 调用 step 方法执行一次迭代
        post_state = self.step(current_state, goal)
        
        # 为了保持向后兼容，返回一个执行日志
        # 这里简化处理，实际应该从 memory 中获取最新的日志
        from datetime import datetime
        from uuid import uuid4
        
        # 创建一个默认的执行日志
        execution_log = ExecutionLog(
            pre_state=current_state,
            action=Action(skill_name="default", parameters={}),
            expected_outcome="Execute action",
            actual_feedback={"success": True},
            post_state=post_state,
            success=True,
            error_delta=None
        )
        
        return execution_log