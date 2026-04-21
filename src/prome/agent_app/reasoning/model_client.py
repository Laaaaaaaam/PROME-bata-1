"""
推理模型客户端

与LLM推理模型交互，生成操作方案
"""

import json
import time
from typing import Any, Dict, List, Optional
import logging

from ..core.config import AgentConfig
from ..core.types import OperationPlan, OperationStep

logger = logging.getLogger(__name__)


PLAN_GENERATION_PROMPT = """你是一个智能助手，需要根据用户任务生成详细的操作方案。

任务信息:
{task_info}

当前状态:
{state_info}

历史截图摘要:
{snapshot_info}

请生成一个详细的操作方案，包含以下内容：
1. 具体操作步骤（每步操作需明确操作对象、操作方式）
2. 预期结果描述
3. 可能的异常处理建议

请以JSON格式返回操作方案，格式如下：
{{
    "steps": [
        {{
            "step_id": 1,
            "action_type": "click|type|scroll|capture|analyze|wait",
            "target": "操作目标描述",
            "operation": "具体操作",
            "params": {{}},
            "expected_result": "预期结果",
            "error_handling": "异常处理建议"
        }}
    ],
    "overall_goal": "总体目标",
    "estimated_duration": 预计时长(秒),
    "risk_assessment": "风险评估",
    "fallback_strategy": "备用策略"
}}
"""


class ReasoningClient:
    """推理模型客户端"""
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self._llm_provider = None
        self._init_provider()
    
    def _init_provider(self) -> None:
        try:
            from prome.llm.provider import LLMProvider
            self._llm_provider = LLMProvider()
            logger.info("LLM提供商已初始化")
        except Exception as e:
            logger.warning(f"LLM提供商初始化失败: {e}")
    
    def generate_plan(
        self,
        context: Dict[str, Any],
    ) -> Optional[OperationPlan]:
        if self._llm_provider is None:
            logger.warning("LLM提供商未初始化")
            return None
        
        try:
            prompt = self._build_prompt(context)
            
            start_time = time.time()
            response = self._llm_provider.generate(
                prompt,
                max_tokens=self.config.llm.max_tokens,
                temperature=self.config.llm.temperature,
                enable_thinking=self.config.llm.enable_thinking,
            )
            elapsed = (time.time() - start_time) * 1000
            
            if elapsed > self.config.performance.llm_max_response_time_ms:
                logger.warning(f"LLM响应时间超过阈值: {elapsed:.0f}ms")
            
            plan = self._parse_response(response, context)
            return plan
            
        except Exception as e:
            logger.error(f"生成操作方案失败: {e}")
            return None
    
    def _build_prompt(self, context: Dict[str, Any]) -> str:
        task_info = json.dumps(context.get("task", {}), ensure_ascii=False, indent=2)
        state_info = json.dumps(context.get("current_state", {}), ensure_ascii=False, indent=2)
        
        snapshots = context.get("previous_snapshots", [])
        snapshot_info = ""
        for i, snap in enumerate(snapshots[-3:]):
            snapshot_info += f"\n截图 {i+1}: {snap.get('summary', '无摘要')}"
        
        if not snapshot_info:
            snapshot_info = "无历史截图"
        
        prompt = PLAN_GENERATION_PROMPT.format(
            task_info=task_info,
            state_info=state_info,
            snapshot_info=snapshot_info,
        )
        
        return prompt
    
    def _parse_response(
        self,
        response: str,
        context: Dict[str, Any],
    ) -> Optional[OperationPlan]:
        try:
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                logger.error("响应中未找到JSON内容")
                return None
            
            json_str = response[json_start:json_end]
            data = json.loads(json_str)
            
            steps = []
            for step_data in data.get("steps", []):
                step = OperationStep(
                    step_id=step_data.get("step_id", len(steps) + 1),
                    action_type=step_data.get("action_type", "unknown"),
                    target=step_data.get("target", ""),
                    operation=step_data.get("operation", ""),
                    params=step_data.get("params", {}),
                    expected_result=step_data.get("expected_result", ""),
                    error_handling=step_data.get("error_handling", ""),
                )
                steps.append(step)
            
            task_id = context.get("task", {}).get("task_id")
            from uuid import UUID
            try:
                task_uuid = UUID(task_id) if task_id else None
            except Exception:
                logger.debug(f"无效的task_id格式: {task_id}")
                task_uuid = None
            
            plan = OperationPlan(
                task_id=task_uuid,
                steps=steps,
                overall_goal=data.get("overall_goal", ""),
                estimated_duration=data.get("estimated_duration", 0.0),
                risk_assessment=data.get("risk_assessment", ""),
                fallback_strategy=data.get("fallback_strategy", ""),
            )
            
            return plan
            
        except json.JSONDecodeError as e:
            logger.error(f"解析JSON失败: {e}")
            return None
        except Exception as e:
            logger.error(f"解析响应失败: {e}")
            return None
    
    def analyze(
        self,
        params: Dict[str, Any],
    ) -> Dict[str, Any]:
        if self._llm_provider is None:
            return {"success": False, "error": "LLM提供商未初始化"}
        
        try:
            prompt = params.get("prompt", "请分析当前状态")
            
            response = self._llm_provider.generate(
                prompt,
                max_tokens=self.config.llm.max_tokens,
                temperature=self.config.llm.temperature,
            )
            
            return {
                "success": True,
                "analysis": response,
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def analyze_screen(
        self,
        image_base64: str,
        task_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if self._llm_provider is None:
            return {"success": False, "error": "LLM提供商未初始化"}
        
        try:
            prompt = "请分析这张屏幕截图，识别其中的UI元素、文本内容和可操作区域。"
            
            if task_context:
                goal = task_context.get("goal", "")
                if goal:
                    prompt += f"\n\n当前任务目标: {goal}"
                    prompt += "\n请特别关注与任务目标相关的元素。"
            
            response = self._llm_provider.generate_with_vision(
                prompt=prompt,
                image_base64=image_base64,
            )
            
            return {
                "success": True,
                "analysis": response,
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def suggest_next_action(
        self,
        task: Dict[str, Any],
        current_state: Dict[str, Any],
        screen_analysis: str,
    ) -> Dict[str, Any]:
        if self._llm_provider is None:
            return {"success": False, "error": "LLM提供商未初始化"}
        
        try:
            prompt = f"""根据当前任务和屏幕分析结果，建议下一步操作。

任务: {json.dumps(task, ensure_ascii=False)}
当前状态: {json.dumps(current_state, ensure_ascii=False)}
屏幕分析: {screen_analysis}

请以JSON格式返回建议的下一步操作:
{{
    "action_type": "click|type|scroll|wait|capture",
    "target": "操作目标",
    "params": {{}},
    "reasoning": "选择此操作的原因"
}}
"""
            
            response = self._llm_provider.generate(prompt)
            
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start != -1 and json_end > 0:
                action = json.loads(response[json_start:json_end])
                return {"success": True, "action": action}
            else:
                return {"success": False, "error": "无法解析响应"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
