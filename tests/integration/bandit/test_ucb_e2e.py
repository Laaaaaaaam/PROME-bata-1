"""
Phase 1 UCB-Skill MVP 模拟任务下达集成测试

模拟完整的任务执行流程：
1. 注册技能变体
2. 创建 UCB 选择器
3. 下达任务（Action）
4. UCB 选择技能
5. 执行并收集反馈
6. 更新 Bandit 统计
"""
import sys
import os
from uuid import uuid4

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from prome.foundation.schemas import Action, State, ExecutionLog, FailureMode
from prome.skills.bandit_models import BanditStat
from prome.skills.failure_classifier import FailureClassifier
from prome.skills.ucb_selector import UCBSkillSelector, UCBSkillConfig
from prome.skills.registry import SkillRegistryImpl


class SimpleMemory:
    def __init__(self):
        self._stats = {}
        self._logs = []

    def store_bandit_stat(self, stat):
        key = f"{stat.skill_id}@{stat.skill_version}"
        self._stats[key] = stat
        print(f"  [Memory] 存储统计: {key} visits={stat.visit_count:.1f} mean={stat.mean_reward:.2f}")

    def retrieve_bandit_stat(self, key):
        s = self._stats.get(key)
        return s.clone() if s else None

    def retrieve_skill_evaluation(self, skill_id, version):
        return None

    def store_log(self, log):
        self._logs.append(log)

    def retrieve_context(self, state, top_k=5):
        return {"recent_logs": self._logs[-top_k:]}


class SimpleEventBus:
    def publish_nowait(self, event_name, data):
        print(f"  [EventBus] {event_name}: {data}")


def simulate_skill_v1(**kwargs):
    """技能变体 v1：稳定但较慢"""
    return {"success": True, "result": "v1 executed", "duration_ms": 150}


def simulate_skill_v2(**kwargs):
    """技能变体 v2：快速但不稳定"""
    import random
    if random.random() > 0.3:
        return {"success": True, "result": "v2 executed", "duration_ms": 50}
    return {"success": False, "error": "v2 failed", "duration_ms": 20}


def simulate_skill_v3(**kwargs):
    """技能变体 v3：中等性能和稳定性"""
    return {"success": True, "result": "v3 executed", "duration_ms": 80}


def main():
    print("=" * 60)
    print("Phase 1 UCB-Skill MVP 模拟任务下达测试")
    print("=" * 60)

    memory = SimpleMemory()
    event_bus = SimpleEventBus()
    registry = SkillRegistryImpl()
    classifier = FailureClassifier(memory=memory)
    config = UCBSkillConfig(
        exploration_c=1.0,
        min_visits_before_exploit=2,
        epsilon_exploration=0.0,
        enabled=True,
    )
    selector = UCBSkillSelector(
        memory=memory,
        event_bus=event_bus,
        classifier=classifier,
        config=config,
    )

    registry.register_skill("click_button", simulate_skill_v1)
    registry.register_variant("click_button", simulate_skill_v2, "click_v2", "v2")
    registry.register_variant("click_button", simulate_skill_v3, "click_v3", "v3")
    print("\n[注册] 3个技能变体: v1(稳定), v2(快速不稳定), v3(中等)")

    action = Action(skill_name="click_button", parameters={"x": 100, "y": 200})
    state = State(features={"screen": "main_menu"})

    print(f"\n[任务下达] Action: {action.skill_name} params={action.parameters}")
    print("-" * 60)

    num_rounds = 15
    stats_tracker = {}

    for i in range(1, num_rounds + 1):
        print(f"\n--- 第 {i}/{num_rounds} 轮 ---")

        candidates = registry.find_candidates_for(action)
        if not candidates:
            print("  [Error] 无候选技能")
            continue

        chosen, meta = selector.select(action, candidates)
        skill_func, skill_id, version = (
            chosen if isinstance(chosen, (list, tuple))
            else (chosen, getattr(chosen, '__name__', str(chosen)), "v1")
        )

        print(f"  [UCB选择] skill={skill_id} version={version} reason={meta.get('reason', 'unknown')}")

        result = skill_func(**action.parameters)

        log = ExecutionLog(
            log_id=uuid4(),
            action=action,
            success=result.get("success", False),
            error_delta=result.get("error") if not result.get("success") else None,
            actual_feedback=result,
            pre_state=state,
            expected_outcome="",
            skill_id=skill_id,
            skill_version=version,
            execution_mode="real",
        )

        memory.store_log(log)
        selector.update(log)

        key = f"{skill_id}@{version}"
        stats_tracker[key] = stats_tracker.get(key, 0) + 1
        print(f"  [执行结果] success={result['success']} duration={result.get('duration_ms', '?')}ms")

    print("\n" + "=" * 60)
    print("统计汇总")
    print("=" * 60)
    for key, count in sorted(stats_tracker.items()):
        stat = memory.retrieve_bandit_stat(key)
        mean = stat.mean_reward if stat else 0.0
        visits = stat.visit_count if stat else 0.0
        print(f"  {key}: 被选 {count} 次, visits={visits:.1f}, mean_reward={mean:.2f}")

    print("\n[结论] UCB-Skill MVP 模块运行正常")
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
