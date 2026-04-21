"""
三环交互编排器
实现Inner Loop、Middle Loop、Outer Loop的完整交互机制
核心流程：Inner执行→失败检测→Middle分析→假设生成→Outer验证→技能注册→Inner增强
"""
import logging
import time
from typing import Dict, Any, List, Optional
from datetime import datetime
from uuid import uuid4
from enum import Enum

from ..foundation.schemas import State, Action, ExecutionLog, Hypothesis
from ..core.exceptions import PromeException
from ..core.event_bus import UnifiedEventBus, EventType, get_event_bus
from ..core.unified_memory import UnifiedMemorySystem
from ..core.unified_executor import UnifiedSkillExecutor
from ..skills.primitives.mock_actions import get_all_skills, get_skill_schemas
from ..skills.self_writer import SkillSelfWriter
from ..skills.evaluator import SkillEvaluator
from ..sandbox.environment import SimulationEnvironment, TaskType
from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class LoopPhase(Enum):
    INNER = "inner"
    MIDDLE = "middle"
    OUTER = "outer"
    IDLE = "idle"


class OrchestratorEvent(Enum):
    TASK_STARTED = "task_started"
    INNER_STEP_COMPLETED = "inner_step_completed"
    INNER_STEP_FAILED = "inner_step_failed"
    MIDDLE_ANALYSIS_COMPLETED = "middle_analysis_completed"
    OUTER_VALIDATION_COMPLETED = "outer_validation_completed"
    SKILL_REGISTERED = "skill_registered"
    SKILL_REJECTED = "skill_rejected"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    LOOP_CYCLE_COMPLETED = "loop.cycle_completed"


class ThreeLoopOrchestrator:
    def __init__(
        self,
        memory: Optional[UnifiedMemorySystem] = None,
        skill_executor: Optional[UnifiedSkillExecutor] = None,
        llm_provider: Optional[LLMProvider] = None,
        max_loop_cycles: int = 5,
        inner_max_iterations: int = 5,
        outer_success_threshold: float = 0.7,
        event_bus: Optional[UnifiedEventBus] = None,
        app_name: str = "orchestrator"
    ):
        self._memory = memory
        self._skill_executor = skill_executor
        self.llm_provider = llm_provider

        self.max_loop_cycles = max_loop_cycles
        self.inner_max_iterations = inner_max_iterations
        self.outer_success_threshold = outer_success_threshold

        self._event_bus = event_bus if event_bus is not None else get_event_bus()
        self._app_name = app_name

        self._init_default_skills()

        self.self_writer = SkillSelfWriter(llm_provider)
        self.evaluator = SkillEvaluator(success_threshold=outer_success_threshold)

        self.current_phase: LoopPhase = LoopPhase.IDLE
        self.event_log: List[Dict[str, Any]] = []
        self.cycle_count: int = 0
        self.skills_learned: List[str] = []
        self.total_errors_encountered: int = 0
        self.total_hypotheses_generated: int = 0
        self._session_id: Optional[str] = None

        logger.info("三环交互编排器初始化完成")

    @property
    def memory(self) -> UnifiedMemorySystem:
        if self._memory is None:
            self._memory = UnifiedMemorySystem()
        return self._memory

    @property
    def skill_executor(self) -> UnifiedSkillExecutor:
        if self._skill_executor is None:
            self._skill_executor = UnifiedSkillExecutor(skill_registry=None)
        return self._skill_executor

    @property
    def skill_registry(self) -> Any:
        reg = self.skill_executor._ensure_registry()
        reg.list_skills = lambda: list(reg.skills.keys())
        return reg

    @property
    def event_bus(self) -> UnifiedEventBus:
        return self._event_bus

    def _init_default_skills(self):
        default_skills = get_all_skills()
        default_schemas = get_skill_schemas()
        registry = self.skill_executor._ensure_registry()
        for name, func in default_skills.items():
            registry.register_skill(name, func)
            registry.skill_schemas[name] = default_schemas.get(name, {})
        logger.info(f"已注册 {len(default_skills)} 个默认技能")

    def _safe_publish(self, evt: str, data: dict) -> None:
        self._event_bus.publish_nowait(evt, data)

    def run_task(
        self,
        initial_state: State,
        goal: str,
        task_type: TaskType = TaskType.SORTING
    ) -> Dict[str, Any]:
        start_time = time.time()
        self.cycle_count = 0
        self.event_log.clear()
        self._session_id = uuid4().hex[:12]

        logger.info("=" * 70)
        logger.info("三环交互编排器 - 任务开始")
        logger.info(f"  目标: {goal}")
        logger.info(f"  任务类型: {task_type.value if hasattr(task_type, 'value') else task_type}")
        logger.info(f"  最大循环次数: {self.max_loop_cycles}")
        logger.info("=" * 70)

        self._emit_event(OrchestratorEvent.TASK_STARTED, {"goal": goal})

        current_state = initial_state
        task_completed = False
        final_result = {
            "success": False,
            "goal": goal,
            "cycles": 0,
            "skills_learned": [],
            "errors_encountered": 0,
            "hypotheses_generated": 0
        }

        while self.cycle_count < self.max_loop_cycles and not task_completed:
            self.cycle_count += 1
            logger.info(f"\n{'='*70}")
            logger.info(f"三环循环 第 {self.cycle_count}/{self.max_loop_cycles} 轮")
            logger.info(f"{'='*70}")

            cycle_result = self._run_one_cycle(current_state, goal, task_type)

            if cycle_result.get("task_completed"):
                task_completed = True
                final_result["success"] = cycle_result.get("success", False)

            if cycle_result.get("new_state"):
                current_state = cycle_result["new_state"]

            self.total_errors_encountered += cycle_result.get("errors", 0)
            self.total_hypotheses_generated += cycle_result.get("hypotheses", 0)

            self._emit_event(OrchestratorEvent.LOOP_CYCLE_COMPLETED, {
                "cycle": self.cycle_count,
                "result": cycle_result
            })

        final_result.update({
            "cycles": self.cycle_count,
            "skills_learned": self.skills_learned.copy(),
            "errors_encountered": self.total_errors_encountered,
            "hypotheses_generated": self.total_hypotheses_generated,
            "total_time": time.time() - start_time,
            "event_log": self.event_log.copy()
        })

        if task_completed:
            self._emit_event(OrchestratorEvent.TASK_COMPLETED, final_result)
        else:
            self._emit_event(OrchestratorEvent.TASK_FAILED, final_result)

        self._publish_session_end_event(final_result)

        logger.info("=" * 70)
        logger.info(f"任务{'成功' if task_completed else '未完成'}")
        logger.info(f"  循环次数: {self.cycle_count}")
        logger.info(f"  学习技能: {self.skills_learned}")
        logger.info(f"  总耗时: {final_result['total_time']:.2f}s")
        logger.info("=" * 70)

        return final_result

    def _run_one_cycle(
        self,
        current_state: State,
        goal: str,
        task_type: TaskType
    ) -> Dict[str, Any]:
        cycle_result = {
            "task_completed": False,
            "success": False,
            "new_state": None,
            "errors": 0,
            "hypotheses": 0,
            "inner_result": None,
            "middle_result": None,
            "outer_result": None
        }

        self.current_phase = LoopPhase.INNER
        logger.info(f"\n--- [Inner Loop] 第{self.cycle_count}轮 ---")

        inner_result = self._run_inner_loop(current_state, goal, task_type)
        cycle_result["inner_result"] = inner_result

        if inner_result.get("new_state"):
            cycle_result["new_state"] = inner_result["new_state"]

        if inner_result.get("completed"):
            cycle_result["task_completed"] = True
            cycle_result["success"] = inner_result.get("success", False)
            return cycle_result

        failed_logs = inner_result.get("failed_logs", [])
        if not failed_logs:
            logger.info("Inner Loop无失败，继续下一轮")
            return cycle_result

        cycle_result["errors"] = len(failed_logs)
        self._emit_event(OrchestratorEvent.INNER_STEP_FAILED, {
            "failed_count": len(failed_logs)
        })

        self.current_phase = LoopPhase.MIDDLE
        logger.info(f"\n--- [Middle Loop] 分析 {len(failed_logs)} 个失败案例 ---")

        middle_result = self._run_middle_loop(failed_logs)
        cycle_result["middle_result"] = middle_result

        hypotheses = middle_result.get("hypotheses", [])
        cycle_result["hypotheses"] = len(hypotheses)

        if not hypotheses:
            logger.info("Middle Loop未生成假设，继续下一轮Inner Loop")
            return cycle_result

        self._emit_event(OrchestratorEvent.MIDDLE_ANALYSIS_COMPLETED, {
            "hypotheses_count": len(hypotheses)
        })

        self.current_phase = LoopPhase.OUTER
        logger.info(f"\n--- [Outer Loop] 验证 {len(hypotheses)} 个假设 ---")

        outer_result = self._run_outer_loop(hypotheses, task_type)
        cycle_result["outer_result"] = outer_result

        new_skills = outer_result.get("skills_registered", [])
        for skill_name in new_skills:
            self.skills_learned.append(skill_name)
            self._emit_event(OrchestratorEvent.SKILL_REGISTERED, {
                "skill_name": skill_name
            })
            self._publish_skill_learned_event(skill_name, goal)

        rejected = outer_result.get("hypotheses_rejected", 0)
        if rejected > 0:
            self._emit_event(OrchestratorEvent.SKILL_REJECTED, {
                "rejected_count": rejected
            })

        self._emit_event(OrchestratorEvent.OUTER_VALIDATION_COMPLETED, {
            "distilled": outer_result.get("hypotheses_distilled", 0),
            "rejected": rejected,
            "new_skills": new_skills
        })

        self.current_phase = LoopPhase.IDLE
        return cycle_result

    def _run_inner_loop(
        self,
        current_state: State,
        goal: str,
        task_type: TaskType
    ) -> Dict[str, Any]:
        result = {
            "completed": False,
            "success": False,
            "new_state": None,
            "failed_logs": [],
            "steps_taken": 0
        }

        env = SimulationEnvironment(task_type=task_type)
        available_actions = env.get_available_actions()
        available_skills = self.skill_registry.get_available_skills()

        logger.info(f"  可用动作: {available_actions}")
        logger.info(f"  已注册技能: {[s['name'] for s in available_skills]}")

        for step_idx in range(self.inner_max_iterations):
            state = env.get_state()

            if env.done:
                result["completed"] = True
                result["success"] = env.total_reward >= env.goal.reward_threshold if env.goal else False
                result["new_state"] = state
                logger.info(
                    f"  Inner Loop完成: {'成功' if result['success'] else '失败'}, "
                    f"奖励={env.total_reward:.2f}"
                )
                self._emit_event(OrchestratorEvent.INNER_STEP_COMPLETED, {
                    "step": step_idx + 1,
                    "success": result["success"],
                    "reward": env.total_reward
                })
                break

            action = self._select_action(state, goal, available_actions, available_skills)

            if action is None:
                logger.warning("  无法选择动作，跳过")
                continue

            sim_result = env.execute_action(action)
            result["steps_taken"] += 1

            execution_log = ExecutionLog(
                pre_state=state,
                action=action,
                expected_outcome=f"执行{action.skill_name}",
                actual_feedback=sim_result,
                post_state=env.get_state(),
                success=sim_result.get("success", False),
                error_delta=sim_result.get("error") if not sim_result.get("success") else None
            )

            self.memory.store_log(execution_log)

            if not sim_result.get("success"):
                result["failed_logs"].append(execution_log)
                logger.info(f"  步骤{step_idx + 1}: {action.skill_name} 失败 - {sim_result.get('error', '未知')}")
            else:
                logger.info(f"  步骤{step_idx + 1}: {action.skill_name} 成功")

        if not result["completed"]:
            result["new_state"] = env.get_state()
            logger.info(f"  Inner Loop达到最大迭代次数，奖励={env.total_reward:.2f}")

        return result

    def _select_action(
        self,
        state: State,
        goal: str,
        available_actions: List[str],
        available_skills: List[Dict[str, Any]]
    ) -> Optional[Action]:
        features = state.features
        objects = features.get("objects", {})

        for skill_info in available_skills:
            skill_name = skill_info["name"]
            if skill_name.startswith("auto_") and skill_name in self.skill_registry.skills:
                try:
                    skill_func = self.skill_registry.skills[skill_name]
                    skill_result = skill_func(
                        state=features,
                        goal=goal,
                        available_actions=available_actions
                    )
                    if isinstance(skill_result, dict) and skill_result.get("action"):
                        return Action(
                            skill_name=skill_result["action"],
                            parameters=skill_result.get("params", {})
                        )
                except Exception as e:
                    logger.debug(f"  自动技能 {skill_name} 执行失败: {e}")

        return self._heuristic_select_action(state, available_actions)

    def _heuristic_select_action(
        self,
        state: State,
        available_actions: List[str]
    ) -> Optional[Action]:
        features = state.features
        objects = features.get("objects", {})
        task_type = features.get("task_type", "")

        if task_type == "sorting":
            return self._sorting_heuristic(objects, available_actions)
        elif task_type == "navigation":
            return self._navigation_heuristic(objects, available_actions)
        elif task_type == "assembly":
            return self._assembly_heuristic(objects, available_actions)
        elif task_type == "data_processing":
            return self._data_processing_heuristic(objects, available_actions)
        elif task_type == "object_manipulation":
            return self._manipulation_heuristic(objects, available_actions)

        if "observe" in available_actions:
            return Action(skill_name="observe", parameters={"target": "all"})

        return None

    def _sorting_heuristic(self, objects: Dict, available_actions: List[str]) -> Optional[Action]:
        unsorted = {
            oid: obj for oid, obj in objects.items()
            if not obj.get("attributes", {}).get("sorted", False)
        }
        if not unsorted:
            return None

        target_id = next(iter(unsorted))
        target = unsorted[target_id]
        attrs = target.get("attributes", {})

        if target.get("state") != "grasped":
            if "grab" in available_actions:
                return Action(skill_name="grab", parameters={"target_id": target_id})
        else:
            zone = attrs.get("target_zone", "red")
            if "sort" in available_actions:
                return Action(skill_name="sort", parameters={"target_id": target_id, "zone": zone})

        return Action(skill_name="observe", parameters={"target": "all"})

    def _navigation_heuristic(self, objects: Dict, available_actions: List[str]) -> Optional[Action]:
        unvisited = {
            oid: obj for oid, obj in objects.items()
            if not obj.get("attributes", {}).get("visited", False)
        }
        if not unvisited:
            return None

        visited_count = sum(1 for obj in objects.values() if obj.get("attributes", {}).get("visited", False))
        for oid, obj in objects.items():
            if obj.get("attributes", {}).get("order") == visited_count:
                if "navigate" in available_actions:
                    return Action(skill_name="navigate", parameters={"waypoint_id": oid})

        return Action(skill_name="observe", parameters={"target": "all"})

    def _assembly_heuristic(self, objects: Dict, available_actions: List[str]) -> Optional[Action]:
        assembled_count = sum(1 for obj in objects.values() if obj.get("attributes", {}).get("assembled", False))
        for oid, obj in objects.items():
            if obj.get("attributes", {}).get("assembly_order") == assembled_count:
                if "assemble" in available_actions:
                    return Action(skill_name="assemble", parameters={"part_id": oid})

        return Action(skill_name="observe", parameters={"target": "all"})

    def _data_processing_heuristic(self, objects: Dict, available_actions: List[str]) -> Optional[Action]:
        unprocessed = {
            oid: obj for oid, obj in objects.items()
            if not obj.get("attributes", {}).get("processed", False)
        }
        if not unprocessed:
            return None

        target_id = next(iter(unprocessed))
        if "process_data" in available_actions:
            return Action(skill_name="process_data", parameters={"dataset_id": target_id})

        return Action(skill_name="observe", parameters={"target": "all"})

    def _manipulation_heuristic(self, objects: Dict, available_actions: List[str]) -> Optional[Action]:
        for oid, obj in objects.items():
            attrs = obj.get("attributes", {})
            if not attrs.get("grasped", False):
                if "grab" in available_actions:
                    return Action(skill_name="grab", parameters={"target_id": oid})
            elif not attrs.get("placed", False):
                if "place" in available_actions:
                    return Action(skill_name="place", parameters={"target_id": oid})

        return Action(skill_name="observe", parameters={"target": "all"})

    def _run_middle_loop(self, failed_logs: List[ExecutionLog]) -> Dict[str, Any]:
        result = {
            "hypotheses": [],
            "analysis_results": []
        }

        all_hypotheses = []

        for log in failed_logs:
            try:
                from ..loops.enhanced_middle_loop import EnhancedMiddleLoop
                middle = EnhancedMiddleLoop(
                    memory=self.memory,
                    llm_provider=self.llm_provider
                )
                hypotheses, analysis = middle.analyze_failure(log)
                all_hypotheses.extend(hypotheses)
                result["analysis_results"].append(analysis)

                for h in hypotheses:
                    self.memory.store_hypothesis(h)

                continue
            except Exception as e:
                logger.warning(f"增强版Middle Loop失败，使用基础版本: {e}")

            hypothesis = Hypothesis(
                source_log_ids=[log.log_id],
                problem_statement=f"技能 {log.action.skill_name} 执行失败: {log.error_delta}",
                proposed_solution=self._generate_solution_proposal(log),
                expected_improvement="修复执行失败问题",
                status="PENDING"
            )
            all_hypotheses.append(hypothesis)
            self.memory.store_hypothesis(hypothesis)

        result["hypotheses"] = all_hypotheses
        logger.info(f"  Middle Loop生成 {len(all_hypotheses)} 个假设")
        return result

    def _generate_solution_proposal(self, log: ExecutionLog) -> str:
        error = log.error_delta or ""
        skill = log.action.skill_name

        if "timeout" in error.lower() or "超时" in error:
            return f"增加{skill}的超时限制并添加重试机制"
        elif "parameter" in error.lower() or "参数" in error:
            return f"验证{skill}的参数格式和类型"
        elif "not found" in error.lower() or "未找到" in error:
            return f"在执行{skill}前检查目标是否存在"
        elif "distance" in error.lower() or "太远" in error:
            return f"在执行{skill}前先移动到目标附近"
        elif "state" in error.lower() or "状态" in error:
            return f"确保{skill}执行前的状态条件满足"
        else:
            return f"优化{skill}的执行逻辑，添加异常处理"

    def _run_outer_loop(
        self,
        hypotheses: List[Hypothesis],
        task_type: TaskType
    ) -> Dict[str, Any]:
        from ..loops.outer import EnhancedOuterLoop

        outer = EnhancedOuterLoop(
            memory_manager=self.memory,
            skill_executor=self.skill_executor,
            llm_provider=self.llm_provider,
            success_threshold=self.outer_success_threshold
        )

        outer_result = outer.run(hypotheses=hypotheses, task_type=task_type)

        return outer_result.to_dict()

    def _emit_event(self, event: OrchestratorEvent, data: Dict[str, Any]):
        self.event_log.append({
            "event": event.value,
            "data": data,
            "phase": self.current_phase.value,
            "cycle": self.cycle_count,
            "timestamp": datetime.utcnow().isoformat()
        })
        self._safe_publish(event.value, data)

    def _publish_session_end_event(self, result: Dict[str, Any]) -> None:
        self._safe_publish(EventType.GAME_SESSION_END, {
            "session_id": self._session_id,
            "app_name": self._app_name,
            "success": result.get("success", False)
        })

    def _publish_skill_learned_event(self, skill_name: str, goal: str) -> None:
        self._safe_publish(EventType.SKILL_LEARNED, {
            "skill_name": skill_name,
            "goal": goal,
            "session_id": self._session_id,
            "cycle": self.cycle_count
        })
        logger.info(f"Published skill.learned event for skill {skill_name}")

    def get_status(self) -> Dict[str, Any]:
        return {
            "current_phase": self.current_phase.value,
            "cycle_count": self.cycle_count,
            "skills_learned": self.skills_learned.copy(),
            "total_errors": self.total_errors_encountered,
            "total_hypotheses": self.total_hypotheses_generated,
            "available_skills": self.skill_registry.list_skills(),
            "event_count": len(self.event_log)
        }

    def get_event_log(self) -> List[Dict[str, Any]]:
        return self.event_log.copy()
