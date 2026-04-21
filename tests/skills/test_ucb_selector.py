import pytest
import math
from unittest.mock import MagicMock
from uuid import uuid4

from prome.skills.ucb_selector import (
    UCBSkillSelector, UCBSkillConfig, NoCandidateSkillError,
)
from prome.skills.bandit_models import BanditStat
from prome.foundation.schemas import Action, ExecutionLog, FailureMode, RewardComponents, State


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
        config = UCBSkillConfig(epsilon_exploration=0.0)
        return UCBSkillSelector(memory=memory, config=config)

    @pytest.fixture
    def action(self):
        return Action(skill_name="click_button", parameters={"x": 100, "y": 200})

    def test_single_candidate_passthrough(self, selector, action):
        skill = lambda **kw: {"success": True}
        result, meta = selector.select(action, [(skill, "s1", "v1")])
        assert result == (skill, "s1", "v1")
        assert meta["reason"] == "single_candidate"

    def test_empty_candidates_raises(self, selector, action):
        with pytest.raises(NoCandidateSkillError):
            selector.select(action, [])

    def test_cold_start_explores_all_arms(self, selector, action):
        skills = [
            (lambda **kw: {"success": True}, "s1", "v1"),
            (lambda **kw: {"success": True}, "s2", "v2"),
            (lambda **kw: {"success": True}, "s3", "v3"),
        ]
        for i in range(3):
            result, meta = selector.select(action, skills)
            assert meta["reason"] == "ucb"
            assert meta["scores"][0] == float("inf")

    def test_ucb_converges_to_best_arm(self, selector, action):
        memory = selector.memory
        config = selector.config

        for sid, success_rate in [("s1", 0.9), ("s2", 0.4), ("s3", 0.2)]:
            stat = BanditStat(skill_id=sid, skill_version="v1")
            stat.visit_count = config.min_visits_before_exploit + 10
            stat.total_reward = success_rate * stat.visit_count
            stat.squared_reward = success_rate * stat.visit_count
            memory.store_bandit_stat(stat)

        skills = [
            (lambda **kw: {"success": True}, "s1", "v1"),
            (lambda **kw: {"success": True}, "s2", "v1"),
            (lambda **kw: {"success": True}, "s3", "v1"),
        ]

        choices = []
        for _ in range(20):
            result, _ = selector.select(action, skills)
            choices.append(result[1])

        s1_count = choices.count("s1")
        assert s1_count >= 10, f"未收敛到最优臂，s1选择次数={s1_count}/20"

    def test_update_success(self, selector, action):
        log = ExecutionLog(
            log_id=uuid4(),
            action=action,
            success=True,
            actual_feedback={"success": True},
            expected_outcome="",
            pre_state=State(features={}),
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
        log = ExecutionLog(
            log_id=uuid4(),
            action=action,
            success=False,
            actual_feedback={"success": False},
            expected_outcome="",
            pre_state=State(features={}),
            skill_id="s1",
            skill_version="v1",
            execution_mode="real",
            failure_mode=FailureMode.ENV_VARIANCE,
        )
        selector.update(log)
        stat = selector.memory.retrieve_bandit_stat("s1@v1")
        assert stat is None
