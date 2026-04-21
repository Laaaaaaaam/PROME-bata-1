import time
import logging
from typing import Any, Callable, Dict, List, Optional
from uuid import uuid4

from ..foundation.schemas import Action, ExecutionLog, State, FailureMode, RewardComponents, SelectionMeta
from .protocols import ActorProtocol, SkillRegistryProtocol

logger = logging.getLogger(__name__)


class SkillRegistry:
    """
    技能注册表，支持运行时扩展

    使用类变量存储注册信息，支持运行时注册和注销技能，
    消除硬编码的 if/elif 分支，符合 OCP（开闭原则）。
    """
    _primitives: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {}
    _special_steps: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {}
    _initialized: bool = False

    @classmethod
    def register_primitive(cls, name: str, handler: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
        """注册底层操作"""
        cls._primitives[name] = handler

    @classmethod
    def unregister_primitive(cls, name: str) -> bool:
        """注销底层操作"""
        if name in cls._primitives:
            del cls._primitives[name]
            return True
        return False

    @classmethod
    def is_primitive(cls, name: str) -> bool:
        """检查是否为已注册的底层操作"""
        return name in cls._primitives

    @classmethod
    def build_action_dict(cls, skill_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """构建动作字典"""
        if skill_name in cls._primitives:
            return cls._primitives[skill_name](params)
        return {"type": skill_name, **params}

    @classmethod
    def register_special_step(cls, name: str, handler: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
        """注册特殊步骤"""
        cls._special_steps[name] = handler

    @classmethod
    def unregister_special_step(cls, name: str) -> bool:
        """注销特殊步骤"""
        if name in cls._special_steps:
            del cls._special_steps[name]
            return True
        return False

    @classmethod
    def is_special_step(cls, name: str) -> bool:
        """检查是否为已注册的特殊步骤"""
        return name in cls._special_steps

    @classmethod
    def get_registered_primitives(cls) -> List[str]:
        """获取所有已注册的底层操作"""
        return list(cls._primitives.keys())

    @classmethod
    def get_registered_special_steps(cls) -> List[str]:
        """获取所有已注册的特殊步骤"""
        return list(cls._special_steps.keys())

    @classmethod
    def _initialize_defaults(cls) -> None:
        """初始化默认的底层操作和特殊步骤"""
        if cls._initialized:
            return

        cls.register_primitive("click", lambda p: {"type": "click", "x": p.get("x", 0), "y": p.get("y", 0)})
        cls.register_primitive("type", lambda p: {"type": "type", "text": p.get("text", "")})
        cls.register_primitive("scroll", lambda p: {"type": "scroll", "x": p.get("x", 0), "y": p.get("y", 0), "clicks": p.get("clicks", 0)})
        cls.register_primitive("wait", lambda p: {"type": "wait"})
        cls.register_primitive("grab", lambda p: {"type": "grab", **p})
        cls.register_primitive("observe", lambda p: {"type": "observe", **p})

        cls.register_special_step("capture", lambda p: {"success": True, "data": None, "message": "capture需要vision_client"})
        cls.register_special_step("analyze", lambda p: {"success": True, "data": None, "message": "analyze需要reasoning_client"})
        cls.register_special_step("report", lambda p: {"success": True, "message": "状态已报告"})

        cls._initialized = True


PRIMITIVE_SKILLS = ["click", "type", "scroll", "wait", "grab", "observe"]


class _SimpleActionEdge:
    __slots__ = ("from_state_id", "to_state_id", "action")

    def __init__(self, action: Action, from_state_id: str = "", to_state_id: Optional[str] = None):
        self.from_state_id = from_state_id
        self.to_state_id = to_state_id
        self.action: Dict[str, Any] = self._build_action_dict(action)

    @staticmethod
    def _build_action_dict(action: Action) -> Dict[str, Any]:
        return SkillRegistry.build_action_dict(action.skill_name, action.parameters)


class UnifiedSkillExecutor:
    """
    统一技能执行器

    所有技能执行统一走 Actor（底层操作）或 SkillRegistry（高级技能），
    消除 WorkflowEngine 和 InnerLoop 中的重复执行逻辑。

    依赖抽象协议 (ActorProtocol, SkillRegistryProtocol)，
    不直接依赖具体实现类，符合依赖倒置原则。
    """

    def __init__(
        self,
        actor: Optional[ActorProtocol] = None,
        skill_registry: Optional[SkillRegistryProtocol] = None,
        max_retry: int = 3,
        retry_delay: float = 0.5,
        ucb_selector=None,
        failure_classifier=None,
        ucb_config=None,
        memory=None,
        event_bus=None,
    ):
        self._actor = actor
        self._skill_registry = skill_registry
        self._max_retry = max_retry
        self._retry_delay = retry_delay
        self._ucb_selector = ucb_selector
        self._ucb_config = ucb_config
        self._ucb_memory = memory
        self._ucb_event_bus = event_bus
        self._classifier = failure_classifier
        self._classifier_memory = memory

    @property
    def actor(self) -> Optional[ActorProtocol]:
        return self._actor

    @actor.setter
    def actor(self, value: ActorProtocol) -> None:
        self._actor = value

    @property
    def skill_registry(self) -> Optional[SkillRegistryProtocol]:
        return self._skill_registry

    @skill_registry.setter
    def skill_registry(self, value: SkillRegistryProtocol) -> None:
        self._skill_registry = value

    def _ensure_registry(self) -> SkillRegistryProtocol:
        if self._skill_registry is None:
            from ..skills.registry import SkillRegistryImpl
            self._skill_registry = SkillRegistryImpl()
        return self._skill_registry

    async def execute(self, action: Action, from_state_id: str = "") -> Dict[str, Any]:
        """
        统一执行技能

        根据 action.skill_name 判断走 Actor（底层操作）还是 SkillRegistry（高级技能）。

        Args:
            action: 要执行的动作
            from_state_id: 起始状态ID（用于Actor）

        Returns:
            统一格式的执行结果字典
        """
        if self._is_primitive_action(action):
            return await self._execute_primitive(action, from_state_id)
        else:
            return await self._execute_skill(action)

    def execute_sync(self, action: Action, from_state_id: str = "") -> Dict[str, Any]:
        """同步版本的统一执行"""
        if self._is_primitive_action(action):
            return self._execute_primitive_sync(action, from_state_id)
        else:
            return self._execute_skill_sync(action)

    def execute_step(self, step_action_type: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        从 OperationStep 执行动作

        兼容 WorkflowEngine 的 _execute_step 接口，
        将 step.action_type 和 step.params 转换为统一的 Action 对象后执行。
        """
        SkillRegistry._initialize_defaults()
        if SkillRegistry.is_special_step(step_action_type):
            return SkillRegistry._special_steps[step_action_type](params)

        action = Action(skill_name=step_action_type, parameters=params)
        return self.execute_sync(action)

    def _is_primitive_action(self, action: Action) -> bool:
        """判断是否为底层操作（应由Actor执行）"""
        SkillRegistry._initialize_defaults()
        return SkillRegistry.is_primitive(action.skill_name)

    async def _execute_primitive(self, action: Action, from_state_id: str) -> Dict[str, Any]:
        """通过Actor执行底层操作"""
        if self._actor is None:
            logger.warning("Actor未初始化，底层操作将返回失败")
            return self._make_failure_result("Actor未初始化")

        edge = _SimpleActionEdge(action, from_state_id)
        start = time.perf_counter()

        result = await self._actor.execute(edge)

        return {
            "success": result.success,
            "message": result.message,
            "execution_time_ms": result.execution_time_ms,
            "retry_count": result.retry_count,
            "data": {
                "before_state_id": result.before_state_id,
                "after_state_id": result.after_state_id,
            },
        }

    async def _execute_skill(self, action: Action) -> Dict[str, Any]:
        """通过SkillRegistry执行高级技能"""
        start = time.perf_counter()

        try:
            registry = self._ensure_registry()
            result = registry.execute_skill(action)
            elapsed = (time.perf_counter() - start) * 1000

            return {
                "success": result.get("success", False),
                "message": result.get("error", result.get("message", "")),
                "execution_time_ms": elapsed,
                "retry_count": 0,
                "data": result.get("result", result),
            }
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            return self._make_failure_result(str(e), elapsed)

    def _execute_primitive_sync(self, action: Action, from_state_id: str) -> Dict[str, Any]:
        """同步执行底层操作（带重试）"""
        if self._actor is None:
            logger.warning("Actor未初始化，底层操作将返回失败")
            return self._make_failure_result("Actor未初始化")

        start = time.perf_counter()
        err = ""

        for attempt in range(self._max_retry + 1):
            try:
                action_dict = _SimpleActionEdge._build_action_dict(action)
                if hasattr(self._actor, 'execute_sync'):
                    ok = self._actor.execute_sync(action_dict)
                elif hasattr(self._actor, '_run'):
                    ok = self._actor._run(action_dict)
                else:
                    ok = False

                if ok:
                    elapsed = (time.perf_counter() - start) * 1000
                    return {
                        "success": True,
                        "message": "ok",
                        "execution_time_ms": elapsed,
                        "retry_count": attempt,
                        "data": {"from_state_id": from_state_id},
                    }
            except Exception as e:
                err = str(e)

            if attempt < self._max_retry:
                time.sleep(self._retry_delay)

        elapsed = (time.perf_counter() - start) * 1000
        return self._make_failure_result(f"failed: {err}" if err else "failed", elapsed, self._max_retry)

    def _execute_skill_sync(self, action: Action) -> Dict[str, Any]:
        """同步执行高级技能"""
        start = time.perf_counter()

        try:
            registry = self._ensure_registry()
            result = registry.execute_skill(action)
            elapsed = (time.perf_counter() - start) * 1000

            return {
                "success": result.get("success", False),
                "message": result.get("error", result.get("message", "")),
                "execution_time_ms": elapsed,
                "retry_count": 0,
                "data": result.get("result", result),
            }
        except Exception as e:
            elapsed = (time.perf_counter() - start) * 1000
            return self._make_failure_result(str(e), elapsed)

    def _execute_special_step(self, action_type: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """执行特殊步骤（capture/analyze/report），由调用方提供客户端

        注意：此方法已被 SkillRegistry.register_special_step 替代，
        现在特殊步骤通过注册表模式处理。
        """
        SkillRegistry._initialize_defaults()
        if SkillRegistry.is_special_step(action_type):
            return SkillRegistry._special_steps[action_type](params)
        return {"success": False, "error": f"未知特殊操作类型: {action_type}"}

    def register_skill(self, name: str, skill_func: Any) -> None:
        """注册新技能到SkillRegistry"""
        registry = self._ensure_registry()
        registry.register_skill(name, skill_func)

    def get_available_skills(self) -> List[Dict[str, Any]]:
        """获取所有可用技能"""
        registry = self._ensure_registry()
        return registry.get_available_skills()

    @staticmethod
    def _make_failure_result(
        message: str,
        elapsed_ms: float = 0,
        retry_count: int = 0,
    ) -> Dict[str, Any]:
        return {
            "success": False,
            "message": message,
            "execution_time_ms": elapsed_ms,
            "retry_count": retry_count,
            "data": None,
        }

    def _ensure_ucb_selector(self):
        if self._ucb_selector is None:
            if self._ucb_config and self._ucb_config.enabled:
                from ..skills.failure_classifier import FailureClassifier
                from ..skills.ucb_selector import UCBSkillSelector
                from ..core.event_bus import get_event_bus
                memory = self._ucb_memory
                if memory is None:
                    from ..core.unified_memory import UnifiedMemorySystem
                    memory = UnifiedMemorySystem()
                classifier = FailureClassifier(memory=memory)
                self._classifier = classifier
                self._ucb_selector = UCBSkillSelector(
                    memory=memory,
                    event_bus=self._ucb_event_bus or get_event_bus(),
                    classifier=classifier,
                    config=self._ucb_config,
                )
        return self._ucb_selector

    def _ensure_classifier(self):
        if self._classifier is None:
            memory = getattr(self, '_classifier_memory', None)
            if memory is None:
                from ..core.unified_memory import UnifiedMemorySystem
                memory = UnifiedMemorySystem()
            from ..skills.failure_classifier import FailureClassifier
            self._classifier = FailureClassifier(memory=memory)
        return self._classifier

    def execute_step_with_ucb(
        self,
        action: Action,
        state: Optional[State] = None,
        execution_mode: str = "real",
    ) -> ExecutionLog:
        registry = self._ensure_registry()

        candidates = registry.find_candidates_for(action)
        if not candidates:
            return self._execute_legacy(action, state, execution_mode)

        selector = self._ensure_ucb_selector()
        if selector is None or not selector.config.enabled:
            chosen = candidates[0]
            selection_meta = {"reason": "ucb_not_enabled"}
        else:
            chosen, selection_meta = selector.select(action, candidates)

        skill_func, skill_id, version = (
            chosen if isinstance(chosen, (list, tuple))
            else (chosen, getattr(chosen, '__name__', str(chosen)), "v1")
        )
        start_time = time.perf_counter()
        result = self._execute_skill_func(skill_func, action)
        duration_ms = (time.perf_counter() - start_time) * 1000

        classifier = self._ensure_classifier()
        failure_mode = None
        if not result.get("success"):
            log_temp = ExecutionLog(
                log_id=uuid4(),
                action=action,
                success=False,
                error_delta=result.get("error", ""),
                actual_feedback=result,
                skill_id=skill_id,
                skill_version=version,
                pre_state=state or State(features={}),
                expected_outcome="",
            )
            if classifier:
                failure_mode, _ = classifier.classify(log_temp)

        log = ExecutionLog(
            log_id=uuid4(),
            action=action,
            success=result.get("success", False),
            error_delta=result.get("error") if not result.get("success") else None,
            actual_feedback=result,
            pre_state=state or State(features={}),
            post_state=None,
            expected_outcome="",
            skill_id=skill_id,
            skill_version=version,
            execution_mode=execution_mode,
            failure_mode=failure_mode,
            reward_components=self._compute_reward_components(result, duration_ms),
            selection_metadata=self._build_selection_meta(selection_meta),
        )

        try:
            self._ensure_memory().store_log(log)
        except Exception:
            pass

        if selector:
            selector.update(log)

        return log

    def _execute_skill_func(self, skill_func, action: Action) -> Dict[str, Any]:
        try:
            result = skill_func(**action.parameters)
            if isinstance(result, dict):
                return result
            return {"success": True, "result": result}
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "exception_type": type(e).__name__,
            }

    def _execute_legacy(self, action: Action, state: Optional[State], execution_mode: str) -> ExecutionLog:
        start_time = time.perf_counter()
        result = self.execute_sync(action)
        duration_ms = (time.perf_counter() - start_time) * 1000

        log = ExecutionLog(
            log_id=uuid4(),
            action=action,
            success=result.get("success", False),
            error_delta=result.get("message") if not result.get("success") else None,
            actual_feedback=result,
            pre_state=state or State(features={}),
            expected_outcome="",
        )
        return log

    def _compute_reward_components(self, result: Dict[str, Any], duration_ms: float) -> RewardComponents:
        success_base = 1.0 if result.get("success") else 0.0
        speed_factor = max(0.0, 1.0 - duration_ms / 10000)
        return RewardComponents(
            success_base=success_base,
            speed_factor=speed_factor,
            progress_factor=0.0,
            penalty=0.0,
            final=0.5 * success_base + 0.2 * speed_factor,
        )

    def _build_selection_meta(self, meta: dict) -> Optional[SelectionMeta]:
        if meta.get("reason") == "ucb":
            return SelectionMeta(
                selected_from=meta.get("candidates", []),
                ucb_scores=meta.get("scores", []),
                chosen_index=meta.get("chosen_index", 0),
                reason="ucb",
                exploitation_value=meta.get("exploitation", 0.0),
                exploration_bonus=meta.get("exploration_bonus", 0.0),
            )
        return None

    def _ensure_memory(self):
        try:
            from ..core.unified_memory import UnifiedMemorySystem
            return UnifiedMemorySystem()
        except Exception:
            from ..memory.manager import MemoryManagerImpl
            return MemoryManagerImpl()
