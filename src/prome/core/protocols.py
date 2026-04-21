import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable

from ..skills.bandit_models import BanditStat
from ..foundation.schemas import Action, State, ExecutionLog, Hypothesis

logger = logging.getLogger(__name__)


@dataclass
class FallbackInfo:
    """兜底信息记录"""
    
    task_id: str = ""
    """任务ID"""
    
    goal: str = ""
    """任务目标"""
    
    actual_iterations: int = 0
    """实际执行迭代次数"""
    
    stuck_skill: str = ""
    """卡点技能名称"""
    
    failure_reason: str = ""
    """失败原因摘要"""
    
    suggested_action: str = ""
    """建议操作"""
    
    retry_attempts: int = 0
    """已重试次数"""
    
    last_actions: List[Dict[str, Any]] = field(default_factory=list)
    """最近执行的动作记录"""


@runtime_checkable
class UserNotificationProtocol(Protocol):
    """用户通知协议——异步回调接口"""
    
    async def notify(self, fallback_info: FallbackInfo) -> None:
        ...


class StdoutNotifier:
    """标准输出通知器——默认实现"""
    
    async def notify(self, fallback_info: FallbackInfo) -> None:
        print("\n" + "=" * 60)
        print("⚠️ 迭代超限兜底触发")
        print("=" * 60)
        print(f"实际迭代次数: {fallback_info.actual_iterations}")
        print(f"卡点技能: {fallback_info.stuck_skill or '未知'}")
        print(f"失败原因: {fallback_info.failure_reason or '未知'}")
        print(f"建议操作: {fallback_info.suggested_action or '建议用户干预'}")
        print(f"已重试次数: {fallback_info.retry_attempts}")
        print("=" * 60 + "\n")


@runtime_checkable
class ActorProtocol(Protocol):
    """底层操作执行器协议"""

    async def execute(self, edge: Any) -> Any:
        ...

    def _run(self, action_dict: Dict[str, Any]) -> bool:
        ...


@runtime_checkable
class SkillRegistryProtocol(Protocol):
    """技能注册表协议"""

    def execute_skill(self, action: Action) -> Dict[str, Any]:
        ...

    def get_available_skills(self) -> List[Dict[str, Any]]:
        ...

    def register_skill(self, name: str, skill_func: Any) -> None:
        ...

    def register_new_skill(self, skill_name: str, code_impl: str, schema_doc: str) -> bool:
        ...


@runtime_checkable
class MemoryProtocol(Protocol):
    """记忆系统协议"""

    def store_log(self, log: ExecutionLog) -> None:
        ...

    def retrieve_context(self, current_state: State, top_k: int = 5) -> Dict[str, Any]:
        ...

    def store_hypothesis(self, hypothesis: Hypothesis) -> str:
        ...

    def retrieve_hypotheses(self, status: Optional[str] = None) -> List[Hypothesis]:
        ...

    def update_hypothesis_status(self, hypothesis_id: str, status: str) -> bool:
        ...

    def query_graph_attribution(self, node_id: str) -> Dict[str, Any]:
        ...

    def store_bandit_stat(self, stat: BanditStat) -> str:
        ...

    def retrieve_bandit_stat(self, key: str) -> Optional[BanditStat]:
        ...

    def retrieve_skill_evaluation(self, skill_id: str, version: str) -> Optional[dict]:
        ...


@runtime_checkable
class PerceptionProtocol(Protocol):
    """感知系统协议"""

    async def perceive(self, region: Optional[Dict[str, int]] = None) -> Any:
        ...

    def capture(self, region: Optional[Dict[str, int]] = None) -> Optional[Any]:
        ...


@runtime_checkable
class LLMProviderProtocol(Protocol):
    """LLM 提供者协议"""

    def generate(self, prompt: str) -> Any:
        ...
    
    async def async_generate(self, prompt: str) -> Any:
        ...
    
    def generate_with_usage(self, prompt: str) -> tuple[Any, Any]:
        """生成文本并返回 (内容, TokenUsage)"""
        ...
    
    async def async_generate_with_usage(self, prompt: str) -> tuple[Any, Any]:
        """异步生成文本并返回 (内容, TokenUsage)"""
        ...


@runtime_checkable
class StateManagerProtocol(Protocol):
    """状态管理器协议"""

    def get_state(self, task_id: str) -> Optional[Any]:
        ...

    def update_state(self, task_id: str, **kwargs: Any) -> None:
        ...

    def save_checkpoint(self, task_id: str) -> None:
        ...

    def load_checkpoint(self, task_id: str) -> Optional[Any]:
        ...


@runtime_checkable
class DecisionStrategyProtocol(Protocol):
    """决策策略协议"""

    async def decide(
        self,
        goal: str,
        state: State,
        perception_result: Any,
        memory: MemoryProtocol,
        executor: SkillRegistryProtocol,
    ) -> Action:
        ...


@runtime_checkable
class GoalCheckerProtocol(Protocol):
    """目标达成检查协议"""

    def is_achieved(self, goal: str, state: State) -> bool:
        ...
