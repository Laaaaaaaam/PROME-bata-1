"""
Bandit 统计模型与 UCB-Skill 基础数据结构
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, ConfigDict


class BanditStat(BaseModel):
    """
    某个 (skill_id, version) 的 Bandit 统计。
    记录每个技能变体的执行统计，供 UCB1 算法使用。
    """

    skill_id: str
    skill_version: str
    visit_count: float = 0.0
    total_reward: float = 0.0
    squared_reward: float = 0.0
    last_reward: float = 0.0
    last_updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = ConfigDict(extra="forbid")

    @property
    def mean_reward(self) -> float:
        """加权平均 reward"""
        if self.visit_count <= 0:
            return 0.0
        return self.total_reward / self.visit_count

    @property
    def variance(self) -> float:
        """方差（UCB-Tuned 用），visit_count < 2 时返回高不确定值"""
        if self.visit_count < 2:
            return 1.0
        mean = self.mean_reward
        var = (self.squared_reward / self.visit_count) - mean * mean
        return max(0.0, var)

    def clone(self) -> "BanditStat":
        """返回不可变副本，防止外部意外修改"""
        return BanditStat(
            skill_id=self.skill_id,
            skill_version=self.skill_version,
            visit_count=self.visit_count,
            total_reward=self.total_reward,
            squared_reward=self.squared_reward,
            last_reward=self.last_reward,
            last_updated_at=self.last_updated_at,
        )


class SkillCandidate(BaseModel):
    """
    统一技能候选数据结构。
    消除 _extract_skill_info 的歧义，为 UCB 选臂提供标准化的臂描述。
    """

    skill_id: str
    skill_version: str
    skill_name: str
    action_type: Optional[str] = Field(
        default=None,
        description="关联到 Action 的类型（可选，用于按 action_type 过滤候选）",
    )
    func: Any = Field(exclude=True, description="技能可调用对象")

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    @property
    def key(self) -> str:
        """唯一键，用于 BanditStat 查找"""
        return f"{self.skill_id}@{self.skill_version}"

    def __repr__(self) -> str:
        return f"SkillCandidate({self.skill_name}@{self.skill_version})"
