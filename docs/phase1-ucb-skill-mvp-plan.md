# Phase 1: UCB-Skill MVP 实施计划

**文档版本**: v1.0  
**创建时间**: 2026-04-18  
**预估周期**: 2 周 (14 人天)  
**核心目标**: 在 `UnifiedSkillExecutor` 中接入 UCB-Skill 选择逻辑，实现多变体技能自动选择

---

## 〇、前置验证清单（MVP 启动前 2 天完成）

| # | 验证项 | 验证方式 | 通过标准 | 阻塞MVP? |
|---|--------|----------|----------|----------|
| V1 | 多变体技能真实存在 | 查询 `SkillRegistryImpl.skills` 字典，按 skill_name 分组统计变体数 | TOP 10 skill_name 平均变体数 ≥ 2.0 | 否（但影响收益） |
| V2 | SkillEvaluator 数据结构 | 检查 `EvaluationResult` 是否包含 `trial_count`、`success_count` 或等价字段 | 有 trial 级别统计信息 | 否（MVP可降级为无prior） |
| V3 | ExecutionLog 可扩展性 | 确认 Pydantic `Field(default=...)` 可添加新可选字段 | Pydantic v2 兼容 | 否 |

> **注意**：以上三项均为"了解现状"型验证，不阻塞 MVP 启动。验证结果仅影响 MVP 的初始配置和降级策略。

---

## 一、依赖顺序（拓扑排序）

```
Layer 0: Schema 扩展 (schemas.py)
    ↓
Layer 1: 数据模型 (bandit_models.py) + 失败分类器 (failure_classifier.py)
    ↓
Layer 2: 记忆系统扩展 (unified_memory.py + context_ram.py + manager.py)
    ↓
Layer 3: UCB 选择器 (ucb_selector.py)
    ↓
Layer 4: 注册表扩展 (registry.py)
    ↓
Layer 5: 执行器改造 (unified_executor.py)
    ↓
Layer 6: 事件定义 (event_bus.py)
    ↓
Layer 7: 配置扩展 (unified_config.py)
    ↓
Layer 8: 测试 (tests/)
```

**关键约束**：
- Layer 0 必须在所有其他层之前完成（schema 变更影响所有层）
- Layer 1 和 Layer 2 可并行开发
- Layer 3 依赖 Layer 1 的 BanditStat 和 Layer 2 的存储接口
- Layer 5（执行器改造）是集成点，必须在 Layer 3 和 Layer 4 之后
- Layer 7（配置）可在任意阶段完成，但建议在 Layer 5 之前

---

## 二、文件级修改清单

### Layer 0: Schema 扩展

#### 2.1 `src/prome/foundation/schemas.py` — 扩展 ExecutionLog

**操作类型**: 修改（向后兼容）  
**预估工时**: 0.5 人天  
**风险等级**: 低（仅新增 Optional 字段）

```python
# 新增 import
from enum import Enum
from typing import Literal

# ========== 新增枚举和模型（追加到文件末尾）==========

class FailureMode(str, Enum):
    """失败模式枚举"""
    SKILL_BUG = "skill_bug"
    ENV_VARIANCE = "env_variance"
    PRECONDITION_UNMET = "precondition_unmet"
    EXTERNAL_DISTURBANCE = "external_disturbance"
    UNKNOWN = "unknown"


class RewardComponents(BaseModel):
    """结构化 reward 分解"""
    success_base: float = 0.0          # 0.0 / 0.5 / 1.0
    speed_factor: float = 0.0          # 归一化速度奖励 [0,1]
    progress_factor: float = 0.0       # 目标推进度 [-1,1]
    penalty: float = 0.0               # 负向惩罚 [0,1]
    final: float = 0.0                 # 加权合成后的最终 reward

    model_config = {"extra": "forbid"}


class SelectionMeta(BaseModel):
    """UCB 选择时的元数据"""
    selected_from: list = []           # [(skill_id, version), ...]
    ucb_scores: list = []              # 各候选的 UCB 分数
    chosen_index: int = 0              # 被选中的候选索引
    reason: str = ""                   # 选择原因: "ucb" / "single_candidate" / "epsilon"
    exploitation_value: float = 0.0    # 利用项（mean_reward）
    exploration_bonus: float = 0.0     # 探索项

    model_config = {"extra": "forbid"}


# ========== 修改 ExecutionLog 模型 ==========

class ExecutionLog(BaseModel):
    # ... 保留所有现有字段不变 ...
    log_id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    pre_state: State = Field(...)
    action: Action = Field(...)
    expected_outcome: Union[str, Dict[str, Any]] = Field(...)
    actual_feedback: Dict[str, Any] = Field(...)
    post_state: Optional[State] = Field(None)
    success: bool = Field(...)
    error_delta: Optional[str] = Field(None)
    inquiry_context: Optional[Dict[str, Any]] = Field(None)
    guidance_source: GuidanceSource = Field(default=GuidanceSource.AUTONOMOUS)
    user_guidance: Optional[Dict[str, Any]] = Field(None)
    guidance_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    comparative_analysis: Optional[Dict[str, Any]] = Field(None)

    # ========== 新增字段（全部 Optional，向后兼容）==========

    skill_id: Optional[str] = Field(
        default=None,
        description="实际执行的技能 ID"
    )
    skill_version: Optional[str] = Field(
        default=None,
        description="技能版本号（区分 SkillSelfWriter 产出的变体）"
    )
    execution_mode: Optional[Literal["sandbox", "real", "dry_run"]] = Field(
        default=None,
        description="执行环境类型"
    )
    failure_mode: Optional[FailureMode] = Field(
        default=None,
        description="失败模式分类（由 FailureClassifier 填充）"
    )
    reward_components: Optional[RewardComponents] = Field(
        default=None,
        description="结构化奖励分解"
    )
    selection_metadata: Optional[SelectionMeta] = Field(
        default=None,
        description="UCB 选择时的元数据"
    )
```

**向后兼容策略**：
- 所有新字段均为 `Optional` + `default=None`
- 旧代码创建的 ExecutionLog 不受影响（新字段自动填充 None）
- Pydantic v2 的 `extra="forbid"` 在 RewardComponents 和 SelectionMeta 上启用，防止字段膨胀

---

### Layer 1: 数据模型 + 失败分类器

#### 2.2 `src/prome/skills/bandit_models.py` — 新建

**操作类型**: 新建文件  
**预估工时**: 0.5 人天  
**风险等级**: 极低

```python
"""
Bandit 统计模型
UCB-Skill 的核心数据结构，记录每个技能变体的执行统计。
"""
from pydantic import BaseModel, Field
from datetime import datetime


class BanditStat(BaseModel):
    """某个 (skill_id, version) 的 Bandit 统计"""
    skill_id: str
    skill_version: str
    visit_count: float = 0.0               # N(s,a)，加权计数（沙盒数据权重低）
    total_reward: float = 0.0              # 加权 reward 总和
    squared_reward: float = 0.0            # 加权 reward² 总和（UCB-Tuned 用）
    last_reward: float = 0.0
    last_updated_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def mean_reward(self) -> float:
        if self.visit_count <= 0:
            return 0.0
        return self.total_reward / self.visit_count

    @property
    def variance(self) -> float:
        if self.visit_count < 2:
            return 1.0  # 高方差表示不确定
        mean = self.mean_reward
        var = (self.squared_reward / self.visit_count) - mean * mean
        return max(0.0, var)  # 防止浮点误差导致负值

    def clone(self) -> "BanditStat":
        return BanditStat(
            skill_id=self.skill_id,
            skill_version=self.skill_version,
            visit_count=self.visit_count,
            total_reward=self.total_reward,
            squared_reward=self.squared_reward,
            last_reward=self.last_reward,
            last_updated_at=self.last_updated_at,
        )
```

#### 2.3 `src/prome/skills/failure_classifier.py` — 新建

**操作类型**: 新建文件  
**预估工时**: 1.5 人天  
**风险等级**: 中（分类准确率需要实验调优）

```python
"""
快速失败分类器
在 Middle Loop 深度归因之前，对技能执行失败做毫秒级快速分类。
决定 Bandit 统计是否需要更新。
"""
import logging
from typing import Optional
from ..foundation.schemas import ExecutionLog, FailureMode
from .bandit_models import BanditStat
from ..core.protocols import MemoryProtocol

logger = logging.getLogger(__name__)


class FailureClassifier:
    """
    快速失败分类器

    分类优先级（从高到低）:
    1. 前置条件不满足
    2. 异常类型判断
    3. 后置条件不满足 + 历史成功率检查
    4. 未知
    """

    # 技能自身 bug 的异常类型
    SKILL_BUG_EXCEPTIONS = frozenset({
        "AttributeError", "KeyError", "TypeError",
        "ValueError", "IndexError", "NameError",
    })

    # 外部干扰的异常类型
    EXTERNAL_EXCEPTIONS = frozenset({
        "TimeoutError", "ConnectionError", "OSError",
        "ConnectionRefusedError", "ConnectionResetError",
    })

    # 分类置信度阈值：低于此值时跳过 UCB 更新（保守策略）
    MIN_CONFIDENCE: float = 0.7

    def __init__(self, memory: Optional[MemoryProtocol] = None):
        self.memory = memory

    def classify(self, log: ExecutionLog) -> tuple[FailureMode, float]:
        """
        分类失败模式

        Returns:
            (failure_mode, confidence) 置信度 [0,1]
        """
        error = log.error_delta or ""
        actual_feedback = log.actual_feedback or {}
        exception_type = actual_feedback.get("exception_type", "")

        # 优先级 1: 前置条件检查
        if self._is_precondition_failure(error, actual_feedback):
            return FailureMode.PRECONDITION_UNMET, 0.9

        # 优先级 2: 异常类型判断
        if exception_type or self._has_exception_info(error):
            exc = exception_type or self._extract_exception_type(error)
            if exc in self.SKILL_BUG_EXCEPTIONS:
                return FailureMode.SKILL_BUG, 0.85
            if exc in self.EXTERNAL_EXCEPTIONS:
                return FailureMode.EXTERNAL_DISTURBANCE, 0.8

        # 优先级 3: 后置条件不满足
        if not actual_feedback.get("success", True):
            # 检查历史成功率（如果有记忆系统）
            if self.memory and log.skill_id and log.skill_version:
                hist_success = self._query_historical_success(
                    log.skill_id, log.skill_version
                )
                if hist_success > 0.6:
                    return FailureMode.ENV_VARIANCE, 0.75
            return FailureMode.SKILL_BUG, 0.6

        # 优先级 4: 未知
        return FailureMode.UNKNOWN, 0.3

    def _is_precondition_failure(
        self, error: str, feedback: dict
    ) -> bool:
        indicators = [
            "not found", "不存在", "missing", "未找到",
            "prerequisite", "前置", "precondition",
            "not available", "不可用",
        ]
        error_lower = error.lower()
        return any(ind in error_lower for ind in indicators)

    def _has_exception_info(self, error: str) -> bool:
        return any(
            exc in error
            for exc in list(self.SKILL_BUG_EXCEPTIONS) + list(self.EXTERNAL_EXCEPTIONS)
        )

    def _extract_exception_type(self, error: str) -> Optional[str]:
        for exc in list(self.SKILL_BUG_EXCEPTIONS) + list(self.EXTERNAL_EXCEPTIONS):
            if exc in error:
                return exc
        return None

    def _query_historical_success(
        self, skill_id: str, version: str
    ) -> float:
        """查询同技能在记忆系统中的历史成功率"""
        if self.memory is None:
            return 0.0
        try:
            stat = self.memory.retrieve_bandit_stat(
                f"{skill_id}@{version}"
            )
            if stat and stat.visit_count >= 5:
                return stat.mean_reward
        except Exception:
            pass
        return 0.0
```

---

### Layer 2: 记忆系统扩展

#### 2.4 `src/prome/memory/context_ram.py` — 扩展

**操作类型**: 修改（新增方法）  
**预估工时**: 0.5 人天  
**风险等级**: 低

```python
# 在 ContextRAM 类中新增:

from ..skills.bandit_models import BanditStat

class ContextRAM:
    # ... 现有代码不变 ...

    def __init__(self, capacity: int = 100):
        # ... 现有代码 ...
        self._bandit_stats: Dict[str, BanditStat] = {}  # key = "skill_id@version"

    def store_bandit_stat(self, stat: BanditStat) -> str:
        key = f"{stat.skill_id}@{stat.skill_version}"
        with self._lock:
            self._bandit_stats[key] = stat
        return key

    def retrieve_bandit_stat(self, key: str) -> Optional[BanditStat]:
        with self._lock:
            stat = self._bandit_stats.get(key)
            if stat is not None:
                return stat.clone()
        return None

    def retrieve_all_bandit_stats(self) -> Dict[str, BanditStat]:
        with self._lock:
            return {k: v.clone() for k, v in self._bandit_stats.items()}

    def clear_bandit_stats(self) -> None:
        with self._lock:
            self._bandit_stats.clear()
```

#### 2.5 `src/prome/memory/manager.py` — 扩展

**操作类型**: 修改（委托方法）  
**预估工时**: 0.5 人天

```python
# 在 MemoryManagerImpl 类中新增:

from ..skills.bandit_models import BanditStat

class MemoryManagerImpl(MemoryManager):
    # ... 现有代码不变 ...

    def store_bandit_stat(self, stat: BanditStat) -> str:
        """存储 Bandit 统计到短期记忆"""
        return self.context.store_bandit_stat(stat)

    def retrieve_bandit_stat(self, key: str) -> Optional[BanditStat]:
        """从短期记忆检索 Bandit 统计"""
        return self.context.retrieve_bandit_stat(key)

    def retrieve_skill_evaluation(
        self, skill_id: str, version: str
    ) -> Optional[dict]:
        """
        检索 SkillEvaluator 的沙盒评估结果（用作 UCB prior）。
        MVP 阶段返回 None（Phase 2 实现）。
        """
        return None
```

#### 2.6 `src/prome/core/unified_memory.py` — 扩展

**操作类型**: 修改（协议方法转发）  
**预估工时**: 0.5 人天

```python
# 在 UnifiedMemorySystem 类中新增:

from ..skills.bandit_models import BanditStat

class UnifiedMemorySystem:
    # ... 现有代码不变 ...

    def store_bandit_stat(self, stat: BanditStat) -> str:
        """存储 Bandit 统计"""
        return self.core.store_bandit_stat(stat)

    def retrieve_bandit_stat(self, key: str) -> Optional[BanditStat]:
        """检索 Bandit 统计"""
        return self.core.retrieve_bandit_stat(key)

    def retrieve_skill_evaluation(
        self, skill_id: str, version: str
    ) -> Optional[dict]:
        """检索 SkillEvaluator 评估结果（UCB prior 来源）"""
        return self.core.retrieve_skill_evaluation(skill_id, version)
```

#### 2.7 `src/prome/core/protocols.py` — 扩展

**操作类型**: 修改（协议方法新增）  
**预估工时**: 0.25 人天

```python
# 在 MemoryProtocol 中新增:

from ..skills.bandit_models import BanditStat

@runtime_checkable
class MemoryProtocol(Protocol):
    # ... 现有方法不变 ...

    def store_bandit_stat(self, stat: BanditStat) -> str: ...
    def retrieve_bandit_stat(self, key: str) -> Optional[BanditStat]: ...
    def retrieve_skill_evaluation(self, skill_id: str, version: str) -> Optional[dict]: ...
```

---

### Layer 3: UCB 选择器

#### 2.8 `src/prome/skills/ucb_selector.py` — 新建

**操作类型**: 新建文件（MVP 核心模块）  
**预估工时**: 2 人天  
**风险等级**: 中（UCB 算法正确性需要验证）

```python
"""
UCB-Skill 选择器
在 UnifiedSkillExecutor 中，当一个 action 有多个 skill 变体时自动选择最优。
"""
import math
import random
import logging
from dataclasses import dataclass
from typing import Optional, Any

from ..foundation.schemas import Action, ExecutionLog, FailureMode
from ..skills.bandit_models import BanditStat
from ..skills.failure_classifier import FailureClassifier
from ..core.protocols import MemoryProtocol
from ..core.event_bus import UnifiedEventBus, get_event_bus

logger = logging.getLogger(__name__)


@dataclass
class UCBSkillConfig:
    """UCB-Skill 配置参数"""
    # UCB 算法参数
    exploration_c: float = 1.0               # 探索系数 c
    min_visits_before_exploit: int = 3       # 每个臂至少探索次数

    # 冷启动策略
    sandbox_prior_weight: float = 0.3        # 沙盒数据权重（相对真实数据）

    # 探索保底
    epsilon_exploration: float = 0.05        # 保底随机探索概率

    # Reward 权重（MVP 阶段二值 reward 时可忽略）
    reward_alpha_success: float = 0.5
    reward_beta_speed: float = 0.2
    reward_gamma_progress: float = 0.3

    # 开关
    enabled: bool = True                     # UCB 总开关
    mode: str = "opportunistic"              # "opportunistic" | "disabled"


class NoCandidateSkillError(Exception):
    def __init__(self, action_id: str):
        super().__init__(f"No candidate skill found for action: {action_id}")


class UCBSkillSelector:
    """
    UCB 技能选择器

    核心职责:
    1. 在多个 skill 变体中用 UCB1 算法选择最优
    2. 执行后更新 Bandit 统计（排除环境问题导致的失败）
    3. 发布决策事件到 EventBus
    """

    def __init__(
        self,
        memory: MemoryProtocol,
        event_bus: Optional[UnifiedEventBus] = None,
        classifier: Optional[FailureClassifier] = None,
        config: Optional[UCBSkillConfig] = None,
    ):
        self.memory = memory
        self.bus = event_bus or get_event_bus()
        self.classifier = classifier
        self.config = config or UCBSkillConfig()

    def select(
        self, action: Action, candidates: list
    ) -> tuple[Any, dict]:
        """
        选择技能变体

        Args:
            action: 要执行的动作
            candidates: 候选技能列表 [(skill_func, skill_id, version), ...]

        Returns:
            (选中的技能, 选择元数据)
        """
        # 开关检查
        if not self.config.enabled or self.config.mode == "disabled":
            return candidates[0], {"reason": "ucb_disabled"}

        # 边界条件
        if len(candidates) == 0:
            raise NoCandidateSkillError(str(action.action_id))
        if len(candidates) == 1:
            return candidates[0], {"reason": "single_candidate"}

        # 保底随机探索
        if random.random() < self.config.epsilon_exploration:
            chosen = random.choice(candidates)
            self._emit("bandit.epsilon_exploration", {
                "action_id": str(action.action_id),
                "chosen": self._skill_key(chosen),
            })
            return chosen, {"reason": "epsilon_exploration"}

        # 加载 Bandit 统计
        stats = [self._load_stat(c) for c in candidates]
        total_visits = sum(s.visit_count for s in stats) + 1

        # UCB 分数计算
        scores = []
        for skill, stat in zip(candidates, stats):
            if stat.visit_count < self.config.min_visits_before_exploit:
                scores.append(float("inf"))  # 强制探索
            else:
                exploit = stat.mean_reward
                explore = self.config.exploration_c * math.sqrt(
                    math.log(total_visits) / stat.visit_count
                )
                scores.append(exploit + explore)

        # 选最高分
        best_idx = scores.index(max(scores))
        chosen = candidates[best_idx]

        meta = {
            "reason": "ucb",
            "scores": scores,
            "chosen_index": best_idx,
            "candidates_count": len(candidates),
            "total_visits": total_visits,
            "exploitation": stats[best_idx].mean_reward,
            "exploration_bonus": (
                self.config.exploration_c * math.sqrt(
                    math.log(total_visits) / stats[best_idx].visit_count
                ) if stats[best_idx].visit_count > 0 else float("inf")
            ),
            "candidates": [self._skill_key(c) for c in candidates],
        }
        self._emit("bandit.skill_selected", meta)
        return chosen, meta

    def update(self, log: ExecutionLog) -> None:
        """执行后更新 Bandit 统计"""
        if not log.skill_id or not log.skill_version:
            return

        # 失败归因过滤
        if log.failure_mode in {
            FailureMode.ENV_VARIANCE,
            FailureMode.EXTERNAL_DISTURBANCE,
            FailureMode.PRECONDITION_UNMET,
        }:
            self._emit("bandit.update_skipped", {
                "skill_id": log.skill_id,
                "version": log.skill_version,
                "reason": log.failure_mode.value,
            })
            return

        stat = self._load_stat_by_id(log.skill_id, log.skill_version)
        reward = self._compute_reward(log)

        # 沙盒数据权重降低
        weight = 1.0 if log.execution_mode == "real" else self.config.sandbox_prior_weight

        stat.visit_count += weight
        stat.total_reward += reward * weight
        stat.squared_reward += (reward ** 2) * weight
        stat.last_reward = reward
        stat.last_updated_at = log.timestamp

        self.memory.store_bandit_stat(stat)
        self._emit("bandit.reward_updated", {
            "skill_id": log.skill_id,
            "version": log.skill_version,
            "reward": reward,
            "new_mean": stat.mean_reward,
            "visit_count": stat.visit_count,
        })

    def _load_stat(self, candidate: Any) -> BanditStat:
        skill_id, version = self._extract_skill_info(candidate)
        return self._load_stat_by_id(skill_id, version)

    def _load_stat_by_id(self, skill_id: str, version: str) -> BanditStat:
        key = f"{skill_id}@{version}"
        stat = self.memory.retrieve_bandit_stat(key)
        if stat is None:
            stat = self._bootstrap_prior(skill_id, version)
        return stat

    def _bootstrap_prior(self, skill_id: str, version: str) -> BanditStat:
        """从 SkillEvaluator 沙盒评估结果 bootstrap prior"""
        eval_result = self.memory.retrieve_skill_evaluation(skill_id, version)
        stat = BanditStat(skill_id=skill_id, skill_version=version)
        if eval_result:
            prior_w = self.config.sandbox_prior_weight
            stat.visit_count = eval_result.get("trial_count", 0) * prior_w
            stat.total_reward = eval_result.get("success_count", 0) * prior_w
            stat.squared_reward = eval_result.get("success_count", 0) * prior_w
        return stat

    def _compute_reward(self, log: ExecutionLog) -> float:
        if log.reward_components:
            rc = log.reward_components
            return (
                self.config.reward_alpha_success * rc.success_base
                + self.config.reward_beta_speed * rc.speed_factor
                + self.config.reward_gamma_progress * rc.progress_factor
                - rc.penalty
            )
        # MVP 退化逻辑：二值 reward
        return 1.0 if log.success else 0.0

    def _extract_skill_info(self, candidate: Any) -> tuple[str, str]:
        """从候选技能中提取 (skill_id, version)"""
        # MVP 阶段假设 candidate 是 callable，用函数名作为 skill_id
        if hasattr(candidate, '__name__'):
            return candidate.__name__, "v1"
        if isinstance(candidate, (list, tuple)) and len(candidate) >= 3:
            return str(candidate[1]), str(candidate[2])
        return str(candidate), "v1"

    def _skill_key(self, candidate: Any) -> str:
        skill_id, version = self._extract_skill_info(candidate)
        return f"{skill_id}@{version}"

    def _emit(self, event_name: str, data: dict) -> None:
        try:
            self.bus.publish_nowait(event_name, data)
        except Exception as e:
            logger.debug(f"UCB event publish failed: {e}")
```

---

### Layer 4: 注册表扩展

#### 2.9 `src/prome/skills/registry.py` — 扩展

**操作类型**: 修改（新增方法）  
**预估工时**: 1 人天  
**风险等级**: 低

```python
# 在 SkillRegistryImpl 类中新增:

from ..foundation.schemas import Action
from typing import Optional, List, Dict

class SkillRegistryImpl(SkillRegistry):
    # ... 现有代码不变 ...

    def __init__(self):
        # ... 现有代码 ...
        # 新增: 技能变体索引
        self._skill_variants: Dict[str, List[Dict[str, Any]]] = {}
        # key = action_type/skill_name, value = [
        #   {"func": callable, "id": str, "version": str, "is_active": bool},
        #   ...
        # ]

    def find_candidates_for(self, action: Action) -> list:
        """
        找出所有能完成该 action 的技能变体。
        这是 UCB-Skill 的臂集合来源。

        Returns:
            [(skill_func, skill_id, version), ...]
        """
        # MVP 实现：按 skill_name 查找所有变体
        skill_name = action.skill_name

        # 检查是否有变体注册
        if skill_name in self._skill_variants:
            variants = [
                (v["func"], v["id"], v["version"])
                for v in self._skill_variants[skill_name]
                if v["is_active"]
            ]
            if variants:
                return variants

        # 回退：使用现有单技能路径
        func = self.skills.get(skill_name)
        if func:
            return [(func, skill_name, "v1")]
        return []

    def register_variant(
        self,
        skill_name: str,
        skill_func: callable,
        skill_id: str,
        version: str,
        is_active: bool = True,
    ) -> None:
        """注册技能变体（供 SkillSelfWriter 调用）"""
        self._skill_variants.setdefault(skill_name, []).append({
            "func": skill_func,
            "id": skill_id,
            "version": version,
            "is_active": is_active,
        })

    def deactivate_variant(self, skill_name: str, version: str) -> bool:
        """停用指定版本"""
        if skill_name not in self._skill_variants:
            return False
        for v in self._skill_variants[skill_name]:
            if v["version"] == version:
                v["is_active"] = False
                return True
        return False
```

---

### Layer 5: 执行器改造（集成点）

#### 2.10 `src/prome/core/unified_executor.py` — 改造

**操作类型**: 修改（核心集成）  
**预估工时**: 2 人天  
**风险等级**: 高（影响所有技能执行路径）

```python
# 修改 UnifiedSkillExecutor 类:

import time
import logging
from typing import Any, Callable, Dict, List, Optional

from ..foundation.schemas import Action, ExecutionLog, State, FailureMode
from ..skills.bandit_models import BanditStat
from ..skills.failure_classifier import FailureClassifier
from ..skills.ucb_selector import UCBSkillSelector, UCBSkillConfig
from .protocols import ActorProtocol, SkillRegistryProtocol

class UnifiedSkillExecutor:
    def __init__(
        self,
        actor: Optional[ActorProtocol] = None,
        skill_registry: Optional[SkillRegistryProtocol] = None,
        max_retry: int = 3,
        retry_delay: float = 0.5,
        # === 新增参数 ===
        ucb_selector: Optional[UCBSkillSelector] = None,
        failure_classifier: Optional[FailureClassifier] = None,
        ucb_config: Optional[UCBSkillConfig] = None,
        memory: Optional[Any] = None,  # MemoryProtocol
        event_bus: Optional[Any] = None,  # UnifiedEventBus
    ):
        self._actor = actor
        self._skill_registry = skill_registry
        self._max_retry = max_retry
        self._retry_delay = retry_delay

        # UCB 初始化
        if ucb_selector is not None:
            self._ucb_selector = ucb_selector
        else:
            # 延迟初始化
            self._ucb_selector = None
            self._ucb_config = ucb_config
            self._ucb_memory = memory
            self._ucb_event_bus = event_bus

        if failure_classifier is not None:
            self._classifier = failure_classifier
        else:
            self._classifier = None
            self._classifier_memory = memory

    def _ensure_ucb_selector(self) -> Optional[UCBSkillSelector]:
        """延迟初始化 UCB 选择器"""
        if self._ucb_selector is None:
            if self._ucb_config and self._ucb_config.enabled:
                from ..skills.failure_classifier import FailureClassifier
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

    def _ensure_classifier(self) -> Optional[FailureClassifier]:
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
        """
        带 UCB 选择的执行入口（MVP 核心方法）

        流程:
        1. 查找候选技能
        2. UCB 选择
        3. 执行
        4. 失败归因
        5. 更新 Bandit 统计
        6. 返回 ExecutionLog
        """
        registry = self._ensure_registry()

        # Step 1: 找候选技能
        candidates = registry.find_candidates_for(action)
        if not candidates:
            # 回退到旧路径
            return self._execute_legacy(action, state, execution_mode)

        # Step 2: UCB 选择
        selector = self._ensure_ucb_selector()
        if selector is None or not selector.config.enabled:
            # UCB 未启用，选第一个候选
            chosen = candidates[0]
            selection_meta = {"reason": "ucb_not_enabled"}
        else:
            chosen, selection_meta = selector.select(action, candidates)

        # Step 3: 执行
        skill_func, skill_id, version = (
            chosen if isinstance(chosen, (list, tuple))
            else (chosen, chosen.__name__, "v1")
        )
        start_time = time.perf_counter()
        result = self._execute_skill_func(skill_func, action, state)
        duration_ms = (time.perf_counter() - start_time) * 1000

        # Step 4: 失败归因
        classifier = self._ensure_classifier()
        failure_mode = None
        if not result.get("success"):
            log_temp = ExecutionLog(
                log_id=ExecutionLog.__fields__["log_id"].type_(),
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

        # Step 5: 构造 ExecutionLog
        log = ExecutionLog(
            log_id=ExecutionLog.__fields__["log_id"].type_(),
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

        # Step 6: 存储到记忆 + 更新 UCB
        try:
            self._ensure_memory().store_log(log)
        except Exception:
            pass

        if selector:
            selector.update(log)

        return log

    def _execute_skill_func(
        self, skill_func: callable, action: Action, state: Optional[State]
    ) -> Dict[str, Any]:
        """执行单个技能函数"""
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

    def _execute_legacy(
        self, action: Action, state: Optional[State], execution_mode: str
    ) -> ExecutionLog:
        """旧执行路径（UCB 未启用时的回退）"""
        start_time = time.perf_counter()
        result = self.execute_sync(action)
        duration_ms = (time.perf_counter() - start_time) * 1000

        log = ExecutionLog(
            log_id=ExecutionLog.__fields__["log_id"].type_(),
            action=action,
            success=result.get("success", False),
            error_delta=result.get("message") if not result.get("success") else None,
            actual_feedback=result,
            pre_state=state or State(features={}),
            expected_outcome="",
        )
        return log

    def _compute_reward_components(
        self, result: Dict[str, Any], duration_ms: float
    ) -> Any:
        """MVP 阶段：简单 reward components"""
        from ..foundation.schemas import RewardComponents
        success_base = 1.0 if result.get("success") else 0.0
        speed_factor = max(0.0, 1.0 - duration_ms / 10000)
        return RewardComponents(
            success_base=success_base,
            speed_factor=speed_factor,
            progress_factor=0.0,  # MVP 阶段无目标推进度
            penalty=0.0,
            final=0.5 * success_base + 0.2 * speed_factor,
        )

    def _build_selection_meta(self, meta: dict) -> Optional[Any]:
        from ..foundation.schemas import SelectionMeta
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

    def _ensure_memory(self) -> Any:
        """确保记忆系统可用"""
        try:
            from ..core.unified_memory import UnifiedMemorySystem
            return UnifiedMemorySystem()
        except Exception:
            from ..memory.manager import MemoryManagerImpl
            return MemoryManagerImpl()
```

---

### Layer 6: 事件定义

#### 2.11 `src/prome/core/event_bus.py` — 扩展

**操作类型**: 修改（新增事件类型）  
**预估工时**: 0.25 人天  
**风险等级**: 极低

```python
# 在 EventType 枚举中新增:

class EventType(str, Enum):
    # ... 现有事件类型不变 ...

    # === Bandit / UCB 事件 ===
    BANDIT_SKILL_SELECTED = "bandit.skill_selected"
    BANDIT_REWARD_UPDATED = "bandit.reward_updated"
    BANDIT_EPSILON_EXPLORATION = "bandit.epsilon_exploration"
    BANDIT_UPDATE_SKIPPED = "bandit.update_skipped"
    BANDIT_SHADOW_EVALUATION = "bandit.shadow_evaluation"
```

---

### Layer 7: 配置扩展

#### 2.12 `src/prome/core/unified_config.py` — 扩展

**操作类型**: 修改（新增配置类）  
**预估工时**: 0.25 人天

```python
# 在文件末尾新增:

@dataclass
class UCBSkillConfigData:
    """UCB-Skill 配置数据结构"""
    enabled: bool = True
    mode: str = "opportunistic"       # "opportunistic" | "disabled"
    exploration_c: float = 1.0
    min_visits_before_exploit: int = 3
    sandbox_prior_weight: float = 0.3
    epsilon_exploration: float = 0.05
    reward_alpha_success: float = 0.5
    reward_beta_speed: float = 0.2
    reward_gamma_progress: float = 0.3

    # Shadow Mode
    shadow_mode: bool = False          # True=并行不生效, False=正式生效
    shadow_log_rate: float = 1.0       # shadow 日志采样率


def get_ucb_skill_config(
    unified_config: Optional[UnifiedConfig] = None
) -> UCBSkillConfigData:
    """获取 UCB-Skill 配置"""
    config = UCBSkillConfigData()
    if unified_config is None:
        unified_config = get_unified_config()

    config.enabled = unified_config.get("ucb_skill_enabled", config.enabled)
    config.mode = unified_config.get("ucb_skill_mode", config.mode)
    config.exploration_c = unified_config.get("ucb_exploration_c", config.exploration_c)
    config.min_visits_before_exploit = unified_config.get(
        "ucb_min_visits", config.min_visits_before_exploit
    )
    config.sandbox_prior_weight = unified_config.get(
        "ucb_sandbox_weight", config.sandbox_prior_weight
    )
    config.epsilon_exploration = unified_config.get(
        "ucb_epsilon", config.epsilon_exploration
    )
    config.shadow_mode = unified_config.get("ucb_shadow_mode", config.shadow_mode)
    return config
```

---

### Layer 8: 测试

#### 2.13 `tests/unit/skills/test_ucb_selector.py` — 新建

**操作类型**: 新建文件  
**预估工时**: 1 人天

```python
"""UCB-Skill 选择器单元测试"""
import pytest
import math
from unittest.mock import MagicMock

from prome.skills.ucb_selector import (
    UCBSkillSelector, UCBSkillConfig, NoCandidateSkillError,
)
from prome.skills.bandit_models import BanditStat
from prome.foundation.schemas import Action, ExecutionLog, FailureMode, RewardComponents
from uuid import uuid4


class MockMemory:
    def __init__(self):
        self._stats = {}

    def store_bandit_stat(self, stat):
        self._stats[f"{stat.skill_id}@{stat.skill_version}"] = stat

    def retrieve_bandit_stat(self, key):
        s = self._stats.get(key)
        return s.clone() if s else None

    def retrieve_skill_evaluation(self, skill_id, version):
        return None


class TestUCBSkillSelector:
    @pytest.fixture
    def selector(self):
        memory = MockMemory()
        config = UCBSkillConfig(
            epsilon_exploration=0.0,  # 关闭随机，确保确定性
        )
        return UCBSkillSelector(memory=memory, config=config)

    @pytest.fixture
    def action(self):
        return Action(skill_name="click_button", parameters={"x": 100, "y": 200})

    def test_single_candidate_passthrough(self, selector, action):
        """只有一个候选时直接返回"""
        skill = lambda **kw: {"success": True}
        result, meta = selector.select(action, [(skill, "s1", "v1")])
        assert result == (skill, "s1", "v1")
        assert meta["reason"] == "single_candidate"

    def test_empty_candidates_raises(self, selector, action):
        """无候选时抛异常"""
        with pytest.raises(NoCandidateSkillError):
            selector.select(action, [])

    def test_cold_start_explores_all_arms(self, selector, action):
        """冷启动时所有未充分探索的臂得分=inf"""
        skills = [
            (lambda **kw: {"success": True}, "s1", "v1"),
            (lambda **kw: {"success": True}, "s2", "v2"),
            (lambda **kw: {"success": True}, "s3", "v3"),
        ]
        # 连续选 3 次，应覆盖所有候选（因为都是 inf，按索引顺序选）
        chosen_versions = set()
        for _ in range(3):
            result, _ = selector.select(action, skills)
            chosen_versions.add(result[2])
        assert len(chosen_versions) == 3

    def test_ucb_converges_to_best_arm(self, selector, action):
        """有足够数据后收敛到最优臂"""
        memory = selector.memory
        config = selector.config

        # 预填充统计：s1=90%成功, s2=40%成功, s3=20%成功
        for sid, success_rate in [("s1", 0.9), ("s2", 0.4), ("s3", 0.2)]:
            stat = BanditStat(skill_id=sid, skill_version="v1")
            stat.visit_count = config.min_visits_before_exploit + 10
            stat.total_reward = success_rate * stat.visit_count
            stat.squared_reward = success_rate * stat.visit_count
            memory.store_bandit_stat(stat)

        skills = [
            (lambda **kw: {"success": True}, "s1", "v1"),
            (lambda **kw: {"success": True}, "s2", "v2"),
            (lambda **kw: {"success": True}, "s3", "v3"),
        ]

        # 连续选 10 次，应该 > 80% 选 s1
        choices = []
        for _ in range(10):
            result, _ = selector.select(action, skills)
            choices.append(result[2])

        s1_rate = choices.count("v1") / len(choices)
        assert s1_rate > 0.8, f"未收敛到最优臂，s1选择率={s1_rate}"

    def test_update_success(self, selector, action):
        """成功执行后更新统计"""
        log = ExecutionLog(
            log_id=uuid4(),
            action=action,
            success=True,
            actual_feedback={"success": True},
            expected_outcome="",
            pre_state=MagicMock(),
            skill_id="s1",
            skill_version="v1",
            execution_mode="real",
        )
        selector.update(log)
        stat = selector.memory.retrieve_bandit_stat("s1@v1")
        assert stat is not None
        assert stat.visit_count > 0
        assert stat.mean_reward > 0.5

    def test_update_env_variance_skipped(self, selector, action):
        """环境随机性失败不应更新统计"""
        log = ExecutionLog(
            log_id=uuid4(),
            action=action,
            success=False,
            actual_feedback={"success": False},
            expected_outcome="",
            pre_state=MagicMock(),
            skill_id="s1",
            skill_version="v1",
            execution_mode="real",
            failure_mode=FailureMode.ENV_VARIANCE,
        )
        selector.update(log)
        stat = selector.memory.retrieve_bandit_stat("s1@v1")
        assert stat is None  # 不应创建统计
```

#### 2.14 `tests/unit/skills/test_failure_classifier.py` — 新建

**操作类型**: 新建文件  
**预估工时**: 0.5 人天

```python
"""失败分类器单元测试"""
import pytest
from uuid import uuid4

from prome.skills.failure_classifier import FailureClassifier
from prome.foundation.schemas import ExecutionLog, Action, FailureMode, State


class TestFailureClassifier:
    @pytest.fixture
    def classifier(self):
        return FailureClassifier(memory=None)

    def test_precondition_failure(self, classifier):
        error = "Target not found: button_submit"
        log = ExecutionLog(
            log_id=uuid4(),
            action=Action(skill_name="click"),
            success=False,
            error_delta=error,
            actual_feedback={"success": False},
            expected_outcome="",
            pre_state=State(features={}),
        )
        mode, conf = classifier.classify(log)
        assert mode == FailureMode.PRECONDITION_UNMET
        assert conf >= 0.8

    def test_skill_bug_attribute_error(self, classifier):
        log = ExecutionLog(
            log_id=uuid4(),
            action=Action(skill_name="click"),
            success=False,
            error_delta="AttributeError: 'NoneType' object has no attribute 'click'",
            actual_feedback={"success": False, "exception_type": "AttributeError"},
            expected_outcome="",
            pre_state=State(features={}),
        )
        mode, conf = classifier.classify(log)
        assert mode == FailureMode.SKILL_BUG

    def test_external_disturbance_timeout(self, classifier):
        log = ExecutionLog(
            log_id=uuid4(),
            action=Action(skill_name="click"),
            success=False,
            error_delta="TimeoutError: connection timed out",
            actual_feedback={"success": False, "exception_type": "TimeoutError"},
            expected_outcome="",
            pre_state=State(features={}),
        )
        mode, conf = classifier.classify(log)
        assert mode == FailureMode.EXTERNAL_DISTURBANCE
```

#### 2.15 `tests/integration/bandit/test_ucb_e2e.py` — 新建

**操作类型**: 新建文件  
**预估工时**: 0.5 人天

```python
"""UCB-Skill 端到端集成测试"""
import pytest
import asyncio

from prome.skills.ucb_selector import UCBSkillSelector, UCBSkillConfig
from prome.skills.failure_classifier import FailureClassifier
from prome.skills.registry import SkillRegistryImpl
from prome.core.unified_executor import UnifiedSkillExecutor
from prome.core.unified_memory import UnifiedMemorySystem
from prome.foundation.schemas import Action, State


@pytest.mark.bandit
class TestUCBE2E:
    @pytest.fixture
    def executor_with_ucb(self):
        memory = UnifiedMemorySystem()
        config = UCBSkillConfig(
            epsilon_exploration=0.0,
            enabled=True,
        )
        classifier = FailureClassifier(memory=memory)
        selector = UCBSkillSelector(memory=memory, config=config)
        registry = SkillRegistryImpl()
        executor = UnifiedSkillExecutor(
            skill_registry=registry,
            ucb_selector=selector,
            failure_classifier=classifier,
            memory=memory,
        )
        return executor, registry, memory, selector

    def test_full_pipeline_single_skill(self, executor_with_ucb):
        """单技能端到端流程"""
        executor, registry, memory, selector = executor_with_ucb

        # 注册一个简单技能
        def test_skill(**kwargs):
            return {"success": True, "result": "ok"}

        registry.register_skill("test_click", test_skill)

        action = Action(skill_name="test_click", parameters={})
        log = executor.execute_step_with_ucb(action, execution_mode="real")

        assert log.success is True
        assert log.skill_id == "test_click"
        assert log.skill_version == "v1"
        assert log.execution_mode == "real"

    def test_full_pipeline_multi_variant(self, executor_with_ucb):
        """多变体技能端到端流程"""
        executor, registry, memory, selector = executor_with_ucb

        # 注册两个变体
        def skill_v1(**kwargs):
            return {"success": True, "result": "v1"}

        def skill_v2(**kwargs):
            return {"success": True, "result": "v2"}

        registry.register_skill("test_click", skill_v1)
        registry.register_variant("test_click", skill_v2, "test_click", "v2")

        action = Action(skill_name="test_click", parameters={})
        log = executor.execute_step_with_ucb(action, execution_mode="real")

        assert log.success is True
        assert log.skill_id in ("test_click",)
        assert log.skill_version in ("v1", "v2")
```

---

## 三、集成时序图

```
UnifiedExecutionEngine
    │
    │ 1. decide() → Action
    │
    ▼
UnifiedSkillExecutor.execute_step_with_ucb(action, state)
    │
    │ 2. registry.find_candidates_for(action)
    │    → [(func1, "s1", "v1"), (func2, "s1", "v2"), ...]
    ▼
SkillRegistryImpl
    │
    │ 3. ucb_selector.select(action, candidates)
    │    ├─ memory.retrieve_bandit_stat(key)
    │    ├─ UCB 分数计算
    │    └─ 返回 (chosen_func, meta)
    ▼
UCBSkillSelector
    │
    │ 4. chosen_func(**action.parameters)
    │    → {"success": bool, ...}
    ▼
Skill Execution
    │
    │ 5. failure_classifier.classify(log)
    │    → (FailureMode, confidence)
    ▼
FailureClassifier
    │
    │ 6. 构造 ExecutionLog（含所有新字段）
    │
    │ 7. memory.store_log(log)
    │
    │ 8. ucb_selector.update(log)
    │    ├─ 检查 failure_mode（过滤环境失败）
    │    ├─ 计算 reward
    │    ├─ memory.store_bandit_stat(stat)
    │    └─ event_bus.publish("bandit.reward_updated", ...)
    ▼
Memory + EventBus
```

---

## 四、风险矩阵

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| ExecutionLog 新字段导致旧代码序列化失败 | 低 | 高 | 全部 Optional + default=None；用 Pydantic `extra="ignore"` 模式 |
| UCB 选择器引入额外延迟 | 中 | 中 | 纯内存计算，目标 < 5ms；加性能监控 |
| FailureClassifier 分类准确率不足 | 高 | 中 | MVP 用高 confidence 阈值（0.7），低于阈值跳过更新 |
| SkillRegistry.find_candidates_for 返回空列表 | 中 | 高 | 回退到旧执行路径 |
| 技能变体数量不足导致 UCB 退化 | 高 | 低 | 配置 `mode=opportunistic`，单候选直通 |
| BanditStat 存储溢出（ContextRAM 容量有限） | 低 | 中 | Phase 1 限制 BanditStat 最大数量（1000），超限 LRU 淘汰 |

---

## 五、验收标准

### 功能验收
- [ ] 单候选技能直通（无 UCB 干预）
- [ ] 多候选技能 UCB 选择生效
- [ ] 冷启动阶段所有候选被探索至少 `min_visits_before_exploit` 次
- [ ] 环境随机性失败不更新 Bandit 统计
- [ ] ExecutionLog 新字段覆盖率 ≥ 95%
- [ ] `--ucb-disabled` 配置下行为与基线完全一致

### 性能验收
| 指标 | 目标 |
|------|------|
| UCB 决策延迟 | < 5ms |
| Bandit 存储开销 | < 1MB / 1000 技能 |
| 成功率变化 | ≥ 基线 - 3% |

### 架构验收
- [ ] Planner 逻辑 0 改动
- [ ] 所有 `bandit.*` 事件在 EventBus 中可订阅
- [ ] `UCBSkillSelector` 和 `FailureClassifier` 可独立替换
- [ ] 新增文件不依赖任何未使用的第三方库

---

## 六、文件变更汇总

| 操作 | 文件路径 | Layer | 工时 |
|------|----------|-------|------|
| **修改** | `src/prome/foundation/schemas.py` | 0 | 0.5d |
| **新建** | `src/prome/skills/bandit_models.py` | 1 | 0.5d |
| **新建** | `src/prome/skills/failure_classifier.py` | 1 | 1.5d |
| **修改** | `src/prome/memory/context_ram.py` | 2 | 0.5d |
| **修改** | `src/prome/memory/manager.py` | 2 | 0.5d |
| **修改** | `src/prome/core/unified_memory.py` | 2 | 0.5d |
| **修改** | `src/prome/core/protocols.py` | 2 | 0.25d |
| **新建** | `src/prome/skills/ucb_selector.py` | 3 | 2.0d |
| **修改** | `src/prome/skills/registry.py` | 4 | 1.0d |
| **修改** | `src/prome/core/unified_executor.py` | 5 | 2.0d |
| **修改** | `src/prome/core/event_bus.py` | 6 | 0.25d |
| **修改** | `src/prome/core/unified_config.py` | 7 | 0.25d |
| **新建** | `tests/unit/skills/test_ucb_selector.py` | 8 | 1.0d |
| **新建** | `tests/unit/skills/test_failure_classifier.py` | 8 | 0.5d |
| **新建** | `tests/integration/bandit/test_ucb_e2e.py` | 8 | 0.5d |
| **合计** | **8 修改 + 7 新建 = 15 文件** | | **12.0d** |

---

## 七、每日里程碑

| 日期 | 目标 | 交付物 |
|------|------|--------|
| Day 1 | Layer 0 + Layer 1 数据模型 | schemas.py 扩展完成, bandit_models.py 完成 |
| Day 2 | Layer 1 失败分类器 | failure_classifier.py 完成 + 单元测试 |
| Day 3 | Layer 2 记忆系统扩展 | context_ram.py, manager.py, unified_memory.py 扩展完成 |
| Day 4 | Layer 3 UCB 选择器 | ucb_selector.py 完成 |
| Day 5 | Layer 3 选择器测试 | test_ucb_selector.py 完成 + 通过 |
| Day 6 | Layer 4 注册表扩展 | registry.py find_candidates_for 完成 |
| Day 7 | Layer 5 执行器改造（上） | execute_step_with_ucb 核心流程 |
| Day 8 | Layer 5 执行器改造（下） | 回退路径、reward components 完成 |
| Day 9 | Layer 6 + 7 事件和配置 | event_bus.py, unified_config.py 扩展完成 |
| Day 10 | 集成调试 | 端到端流程跑通 |
| Day 11 | 集成测试 | test_ucb_e2e.py 完成 + 通过 |
| Day 12 | 回归测试 | 所有现有测试通过，无破坏 |
| Day 13 | Shadow Mode 验证 | Shadow mode 数据收集 + 对比报告 |
| Day 14 | Code Review + 文档 | CR 通过，README 更新 |
