"""
UCB-Skill 选择器

在 UnifiedSkillExecutor 中，当一个 action 有多个 skill 变体时自动选择最优。
"""
from __future__ import annotations

import math
import random
import logging
from dataclasses import dataclass
from typing import Any, Optional, Sequence

from ..foundation.schemas import Action, ExecutionLog, FailureMode
from ..skills.bandit_models import BanditStat
from ..skills.failure_classifier import FailureClassifier
from ..core.protocols import MemoryProtocol
from ..core.event_bus import UnifiedEventBus, get_event_bus

logger = logging.getLogger(__name__)


@dataclass
class UCBSkillConfig:
    """UCB-Skill 配置参数"""
    exploration_c: float = 1.0
    min_visits_before_exploit: int = 3
    sandbox_prior_weight: float = 0.3
    epsilon_exploration: float = 0.05
    reward_alpha_success: float = 0.5
    reward_beta_speed: float = 0.2
    reward_gamma_progress: float = 0.3
    enabled: bool = True
    mode: str = "opportunistic"  # "opportunistic" | "disabled"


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
        self, action: Action, candidates: Sequence[Any]
    ) -> tuple[Any, dict]:
        """
        选择技能变体

        Args:
            action: 要执行的动作
            candidates: 候选技能列表 [(skill_func, skill_id, version), ...]

        Returns:
            (选中的技能, 选择元数据)
        """
        if not self.config.enabled or self.config.mode == "disabled":
            return candidates[0], {"reason": "ucb_disabled"}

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
                scores.append(float("inf"))
            else:
                exploit = stat.mean_reward
                explore = self.config.exploration_c * math.sqrt(
                    math.log(total_visits) / max(stat.visit_count, 1e-10)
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
                    math.log(total_visits) / max(stats[best_idx].visit_count, 1e-10)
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

        # 失败归因过滤：环境随机性/外部干扰/前置条件不满足不更新统计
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
        """计算 reward，MVP 阶段退化为二值 reward"""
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
        if isinstance(candidate, (list, tuple)) and len(candidate) >= 3:
            return str(candidate[1]), str(candidate[2])
        if hasattr(candidate, "__name__"):
            return candidate.__name__, "v1"
        return str(candidate), "v1"

    def _skill_key(self, candidate: Any) -> str:
        skill_id, version = self._extract_skill_info(candidate)
        return f"{skill_id}@{version}"

    def _emit(self, event_name: str, data: dict) -> None:
        try:
            self.bus.publish_nowait(event_name, data)
        except Exception as e:
            logger.debug("UCB event publish failed: %s", e)