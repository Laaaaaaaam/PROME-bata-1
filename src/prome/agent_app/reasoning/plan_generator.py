"""
操作方案生成器

基于不同策略生成操作方案
"""

from typing import Any, Dict, List, Optional
import logging
from uuid import uuid4

from ..core.types import OperationPlan, OperationStep, TaskDescription
from ..core.config import AgentConfig

logger = logging.getLogger(__name__)


class PlanGenerator:
    """操作方案生成器"""
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self._strategies = {
            "sequential": self._generate_sequential_plan,
            "parallel": self._generate_parallel_plan,
            "adaptive": self._generate_adaptive_plan,
        }
    
    def generate(
        self,
        task: TaskDescription,
        strategy: str = "sequential",
        context: Optional[Dict[str, Any]] = None,
    ) -> Optional[OperationPlan]:
        strategy_func = self._strategies.get(strategy)
        
        if strategy_func is None:
            logger.warning(f"未知策略: {strategy}, 使用顺序策略")
            strategy_func = self._generate_sequential_plan
        
        try:
            plan = strategy_func(task, context or {})
            return plan
        except Exception as e:
            logger.error(f"生成方案失败: {e}")
            return None
    
    def _generate_sequential_plan(
        self,
        task: TaskDescription,
        context: Dict[str, Any],
    ) -> OperationPlan:
        steps = []
        step_id = 1
        
        steps.append(OperationStep(
            step_id=step_id,
            action_type="capture",
            target="screen",
            operation="screenshot",
            expected_result="获取当前屏幕状态",
            error_handling="重试截图或使用缓存",
        ))
        step_id += 1
        
        steps.append(OperationStep(
            step_id=step_id,
            action_type="analyze",
            target="screenshot",
            operation="analyze_screen",
            params={"task_goal": task.goal},
            expected_result="分析屏幕内容，识别相关元素",
            error_handling="使用默认分析或请求用户输入",
        ))
        step_id += 1
        
        action_steps = self._infer_action_steps(task)
        for action_step in action_steps:
            action_step.step_id = step_id
            steps.append(action_step)
            step_id += 1
        
        steps.append(OperationStep(
            step_id=step_id,
            action_type="capture",
            target="screen",
            operation="screenshot",
            expected_result="验证操作结果",
        ))
        step_id += 1
        
        steps.append(OperationStep(
            step_id=step_id,
            action_type="report",
            target="user",
            operation="report_result",
            expected_result="报告执行结果",
        ))
        
        return OperationPlan(
            task_id=task.task_id,
            steps=steps,
            overall_goal=task.goal,
            estimated_duration=len(steps) * 2.0,
            risk_assessment="中等风险",
            fallback_strategy="重试或请求用户干预",
        )
    
    def _generate_parallel_plan(
        self,
        task: TaskDescription,
        context: Dict[str, Any],
    ) -> OperationPlan:
        plan = self._generate_sequential_plan(task, context)
        
        parallel_groups = []
        current_group = []
        
        for step in plan.steps:
            if step.action_type in ["capture", "analyze"]:
                current_group.append(step)
            else:
                if current_group:
                    parallel_groups.append(current_group)
                    current_group = []
                parallel_groups.append([step])
        
        if current_group:
            parallel_groups.append(current_group)
        
        return plan
    
    def _generate_adaptive_plan(
        self,
        task: TaskDescription,
        context: Dict[str, Any],
    ) -> OperationPlan:
        plan = self._generate_sequential_plan(task, context)
        
        for step in plan.steps:
            step.error_handling = "根据错误类型自动调整策略"
        
        return plan
    
    def _infer_action_steps(self, task: TaskDescription) -> List[OperationStep]:
        steps = []
        goal_lower = task.goal.lower()
        
        if any(kw in goal_lower for kw in ["打开", "open", "访问", "visit"]):
            steps.append(OperationStep(
                step_id=0,
                action_type="click",
                target="目标链接或按钮",
                operation="open_target",
                expected_result="成功打开目标",
                error_handling="检查目标是否存在",
            ))
        
        if any(kw in goal_lower for kw in ["点击", "click", "选择", "select"]):
            steps.append(OperationStep(
                step_id=0,
                action_type="click",
                target="目标元素",
                operation="click_element",
                expected_result="成功点击目标",
                error_handling="等待元素加载后重试",
            ))
        
        if any(kw in goal_lower for kw in ["输入", "type", "填写", "fill"]):
            steps.append(OperationStep(
                step_id=0,
                action_type="type",
                target="输入框",
                operation="type_text",
                params={"text": task.context.get("text", "")},
                expected_result="成功输入文本",
                error_handling="检查输入框是否可用",
            ))
        
        if any(kw in goal_lower for kw in ["搜索", "search", "查找", "find"]):
            steps.append(OperationStep(
                step_id=0,
                action_type="type",
                target="搜索框",
                operation="type_search_query",
                expected_result="输入搜索关键词",
            ))
            steps.append(OperationStep(
                step_id=0,
                action_type="click",
                target="搜索按钮",
                operation="click_search",
                expected_result="执行搜索",
            ))
        
        if any(kw in goal_lower for kw in ["滚动", "scroll", "翻页"]):
            steps.append(OperationStep(
                step_id=0,
                action_type="scroll",
                target="页面",
                operation="scroll_page",
                params={"direction": "down", "amount": 3},
                expected_result="成功滚动页面",
            ))
        
        if not steps:
            steps.append(OperationStep(
                step_id=0,
                action_type="analyze",
                target="current_state",
                operation="determine_action",
                expected_result="确定下一步操作",
                error_handling="请求用户指导",
            ))
        
        return steps
    
    def refine_plan(
        self,
        plan: OperationPlan,
        feedback: Dict[str, Any],
    ) -> OperationPlan:
        failed_steps = [
            step for step in plan.steps
            if step.status.value == "failed"
        ]
        
        if not failed_steps:
            return plan
        
        new_steps = list(plan.steps)
        
        for failed_step in failed_steps:
            idx = failed_step.step_id - 1
            
            alternative_step = OperationStep(
                step_id=len(new_steps) + 1,
                action_type="wait",
                target="system",
                operation="wait_and_retry",
                params={"seconds": 2},
                expected_result="等待后重试",
            )
            new_steps.insert(idx + 1, alternative_step)
        
        return OperationPlan(
            plan_id=plan.plan_id,
            task_id=plan.task_id,
            steps=new_steps,
            overall_goal=plan.overall_goal,
            estimated_duration=len(new_steps) * 2.0,
            risk_assessment="已根据反馈调整",
            fallback_strategy=plan.fallback_strategy,
        )
