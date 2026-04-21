import asyncio
import logging
import time
from enum import Enum
from typing import Any, Dict, List, Optional

from .unified_executor import UnifiedSkillExecutor
from .unified_perception import UnifiedPerceptionSystem, PerceptionMode, PerceptionResult
from .unified_memory import UnifiedMemorySystem
from .event_bus import UnifiedEventBus, EventType, get_event_bus
from .protocols import DecisionStrategyProtocol, GoalCheckerProtocol, UserNotificationProtocol, StdoutNotifier, FallbackInfo
from .strategies.decision import (
    RuleBasedDecisionStrategy,
    LLMDecisionStrategy,
)
from .strategies.goal_checker import SimpleGoalChecker
from .strategies.state_manager import SimpleStateManager
from ..foundation.schemas import Action, State, ExecutionLog

logger = logging.getLogger(__name__)


class ExecutionMode(str, Enum):
    INTERACTIVE = "interactive"
    AUTONOMOUS = "autonomous"
    SANDBOX = "sandbox"


class ExecutionStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class UnifiedExecutionEngine:
    """
    统一执行引擎

    整合 UnifiedSkillExecutor、UnifiedPerceptionSystem、UnifiedMemorySystem
    和 EventBus，提供高层的"感知-推理-行动"执行循环。

    支持三种执行模式:
    - INTERACTIVE: 交互模式，逐步执行，等待用户确认
    - AUTONOMOUS: 自主模式，自动循环执行
    - SANDBOX: 沙盒模式，在模拟环境中执行
    """

    def __init__(
        self,
        executor: Optional[UnifiedSkillExecutor] = None,
        perception: Optional[UnifiedPerceptionSystem] = None,
        memory: Optional[UnifiedMemorySystem] = None,
        event_bus: Optional[UnifiedEventBus] = None,
        llm_provider: Optional[Any] = None,
        max_iterations: int = 20,
        mode: ExecutionMode = ExecutionMode.AUTONOMOUS,
        decision_strategy: Optional[DecisionStrategyProtocol] = None,
        goal_checker: Optional[GoalCheckerProtocol] = None,
        notifier: Optional[Any] = None,
    ):
        self._executor = executor or UnifiedSkillExecutor()
        self._perception = perception or UnifiedPerceptionSystem()
        self._memory = memory or UnifiedMemorySystem()
        self._event_bus = event_bus or get_event_bus()
        self._llm_provider = llm_provider
        self._max_iterations = max_iterations
        self._mode = mode
        self._status = ExecutionStatus.IDLE
        self._current_iteration = 0
        self._execution_history: List[Dict[str, Any]] = []
        self._state_manager = SimpleStateManager()
        self._notifier = notifier or StdoutNotifier()

        if decision_strategy is not None:
            self._decision_strategy = decision_strategy
        elif llm_provider is not None:
            self._decision_strategy = LLMDecisionStrategy(llm_provider)
        else:
            self._decision_strategy = RuleBasedDecisionStrategy()

        self._goal_checker = goal_checker or SimpleGoalChecker()

    @property
    def executor(self) -> UnifiedSkillExecutor:
        return self._executor

    @property
    def perception(self) -> UnifiedPerceptionSystem:
        return self._perception

    @property
    def memory(self) -> UnifiedMemorySystem:
        return self._memory

    @property
    def status(self) -> ExecutionStatus:
        return self._status

    @property
    def mode(self) -> ExecutionMode:
        return self._mode

    @mode.setter
    def mode(self, value: ExecutionMode) -> None:
        self._mode = value

    @property
    def decision_strategy(self) -> DecisionStrategyProtocol:
        return self._decision_strategy

    @decision_strategy.setter
    def decision_strategy(self, value: DecisionStrategyProtocol) -> None:
        self._decision_strategy = value

    @property
    def goal_checker(self) -> GoalCheckerProtocol:
        return self._goal_checker

    @goal_checker.setter
    def goal_checker(self, value: GoalCheckerProtocol) -> None:
        self._goal_checker = value

    async def run(
        self,
        goal: str,
        initial_state: Optional[State] = None,
        max_iterations: Optional[int] = None,
    ) -> Dict[str, Any]:
        max_iter = max_iterations or self._max_iterations
        self._status = ExecutionStatus.RUNNING
        self._current_iteration = 0
        start_time = time.perf_counter()

        if initial_state is None:
            initial_state = State(features={"goal": goal})

        self._emit(EventType.TASK_STARTED.value, {"goal": goal, "mode": self._mode.value})

        try:
            if self._mode == ExecutionMode.SANDBOX:
                result = await self._run_sandbox(goal, initial_state, max_iter)
            else:
                result = await self._run_loop(goal, initial_state, max_iter)

            self._status = ExecutionStatus.COMPLETED
            self._emit(EventType.TASK_COMPLETED.value, {"goal": goal, "result": str(result)})
            return result

        except Exception as e:
            self._status = ExecutionStatus.FAILED
            self._emit(EventType.TASK_FAILED.value, {"goal": goal, "error": str(e)})
            raise

        finally:
            elapsed = time.perf_counter() - start_time
            self._execution_history.append({
                "goal": goal,
                "iterations": self._current_iteration,
                "elapsed_ms": elapsed * 1000,
                "status": self._status.value,
            })

    def _emit(self, event_type: str, data: Dict[str, Any]) -> None:
        try:
            self._event_bus.publish_nowait(event_type, data)
        except Exception as e:
            logger.warning(f"事件发布失败 [{event_type}]: {e}")

    async def _run_loop(
        self,
        goal: str,
        current_state: State,
        max_iterations: int,
    ) -> Dict[str, Any]:
        iteration = 0
        success = False
        last_action = None
        last_error = ""
        last_skill_name = ""
        action_history: List[Dict[str, Any]] = []

        while iteration < max_iterations and self._status == ExecutionStatus.RUNNING:
            iteration += 1
            self._current_iteration = iteration

            self._emit(EventType.ITERATION_STARTED.value, {"goal": goal, "iteration": iteration})

            perception_result = await self._perceive(current_state)

            action = await self._decide(goal, current_state, perception_result)
            last_action = action

            execution_result = await self._act(action, current_state)

            new_state = self._update_state(current_state, action, execution_result)

            log = ExecutionLog(
                pre_state=current_state,
                action=action,
                expected_outcome="",
                actual_feedback=execution_result,
                post_state=new_state,
                success=execution_result.get("success", False),
            )
            self._memory.store_log(log)

            action_history.append({
                "action": action.dict() if hasattr(action, 'dict') else str(action),
                "success": execution_result.get("success", False),
                "error": execution_result.get("error", ""),
            })

            if not execution_result.get("success"):
                last_error = execution_result.get("error", "未知错误")
                last_skill_name = getattr(action, 'skill_name', '') or getattr(action, 'name', '') or ''

            current_state = new_state

            if execution_result.get("success") and self._goal_checker.is_achieved(goal, current_state):
                success = True
                break

        fallback_info = None
        if not success and iteration >= max_iterations:
            logger.warning(f"达到最大迭代次数: {max_iterations}，触发兜底机制")
            fallback_info = FallbackInfo(
                task_id=getattr(current_state, 'task_id', ''),
                goal=goal,
                actual_iterations=iteration,
                stuck_skill=last_skill_name,
                failure_reason=last_error,
                suggested_action="建议用户干预或尝试替代技能组合",
                retry_attempts=0,
                last_actions=action_history[-5:] if action_history else [],
            )
            self._emit(EventType.TASK_FAILED.value, {
                "goal": goal,
                "fallback_info": fallback_info,
            })
            try:
                await self._notifier.notify(fallback_info)
            except Exception as e:
                logger.error(f"通知器执行失败: {e}")

        result = {
            "success": success,
            "iterations": iteration,
            "final_state": current_state,
            "goal": goal,
        }
        if fallback_info is not None:
            result["fallback_info"] = fallback_info

        return result

    async def _run_sandbox(
        self,
        goal: str,
        initial_state: State,
        max_iterations: int,
    ) -> Dict[str, Any]:
        return await self._run_loop(goal, initial_state, max_iterations)

    async def _perceive(self, state: State) -> PerceptionResult:
        try:
            result = await self._perception.perceive()
            return result
        except Exception as e:
            logger.warning(f"感知失败: {e}")
            return PerceptionResult(mode="error", metadata={"error": str(e)})

    async def _decide(
        self,
        goal: str,
        state: State,
        perception_result: PerceptionResult,
    ) -> Action:
        return await self._decision_strategy.decide(
            goal, state, perception_result, self._memory, self._executor
        )

    async def _act(self, action: Action, state: State) -> Dict[str, Any]:
        return await self._executor.execute(action, from_state_id=state.state_id)

    def _update_state(
        self,
        old_state: State,
        action: Action,
        execution_result: Dict[str, Any],
    ) -> State:
        return SimpleStateManager.update_state_from_execution(old_state, action, execution_result)

    def cancel(self) -> None:
        self._status = ExecutionStatus.CANCELLED
        self._emit(EventType.TASK_CANCELLED.value, {"reason": "user_cancelled"})

    def get_execution_history(self) -> List[Dict[str, Any]]:
        return list(self._execution_history)

    def get_stats(self) -> Dict[str, Any]:
        return {
            "status": self._status.value,
            "mode": self._mode.value,
            "current_iteration": self._current_iteration,
            "total_executions": len(self._execution_history),
            "memory_stats": self._memory.get_memory_stats(),
        }
