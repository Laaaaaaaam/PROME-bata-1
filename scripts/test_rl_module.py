"""
强化学习模块完整测试
测试动作选择策略、假设学习、环境和集成组件
"""
import sys
import os

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'src'))

import numpy as np
import logging
from datetime import datetime
from uuid import uuid4

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from prome.rl.action_strategies import (
    EpsilonGreedyStrategy, SoftmaxStrategy, UCBStrategy,
    ThompsonSamplingStrategy, DecayingEpsilonGreedyStrategy,
    StrategyFactory, StrategyType
)
from prome.rl.hypothesis_learner import (
    HypothesisPriorityLearner, HypothesisSpace, HypothesisFeature,
    HypothesisStatus, ConflictType
)
from prome.rl.environment import (
    MultiArmedBandit, ContextualBandit, GridWorld,
    HypothesisTestEnvironment, EnvironmentFactory
)
from prome.rl.integration import (
    RLAgent, AgentConfig, ExperimentFramework
)
from prome.rl.visualization import Visualizer, MetricsTracker


def test_action_strategies():
    print("\n" + "=" * 60)
    print("测试1: 动作选择策略")
    print("=" * 60)

    num_actions = 5
    num_steps = 100

    strategies = {
        "ε-greedy (ε=0.1)": EpsilonGreedyStrategy(num_actions, epsilon=0.1),
        "ε-greedy (ε=0.3)": EpsilonGreedyStrategy(num_actions, epsilon=0.3),
        "Softmax (τ=1.0)": SoftmaxStrategy(num_actions, temperature=1.0),
        "Softmax (τ=0.5)": SoftmaxStrategy(num_actions, temperature=0.5),
        "UCB (c=1.0)": UCBStrategy(num_actions, c=1.0),
        "UCB (c=2.0)": UCBStrategy(num_actions, c=2.0),
        "Thompson Sampling": ThompsonSamplingStrategy(num_actions),
        "Decaying ε-greedy": DecayingEpsilonGreedyStrategy(num_actions, epsilon_start=1.0, epsilon_end=0.01)
    }

    true_rewards = np.array([0.1, 0.3, 0.5, 0.7, 0.9])
    optimal_action = 4

    results = {}

    for name, strategy in strategies.items():
        np.random.seed(42)
        total_reward = 0.0
        optimal_count = 0

        for step in range(num_steps):
            action = strategy.select_action()
            reward = true_rewards[action] + np.random.randn() * 0.1
            strategy.update(action, reward)

            total_reward += reward
            if action == optimal_action:
                optimal_count += 1

        metrics = strategy.get_metrics()
        results[name] = {
            "total_reward": total_reward,
            "optimal_rate": optimal_count / num_steps,
            "exploration_rate": metrics.exploration_rate,
            "average_reward": metrics.average_reward
        }

        print(f"\n{name}:")
        print(f"  总奖励: {total_reward:.2f}")
        print(f"  最优动作率: {optimal_count/num_steps:.1%}")
        print(f"  探索率: {metrics.exploration_rate:.1%}")
        print(f"  平均奖励: {metrics.average_reward:.4f}")

    print("\n✓ 动作选择策略测试完成")
    return True


def test_strategy_factory():
    print("\n" + "=" * 60)
    print("测试2: 策略工厂")
    print("=" * 60)

    num_actions = 10

    for strategy_type in StrategyType:
        strategy = StrategyFactory.create(strategy_type, num_actions)
        print(f"  创建策略: {strategy_type.value} -> {strategy.name}")

    all_strategies = StrategyFactory.create_all(num_actions)
    print(f"\n  批量创建策略: {len(all_strategies)} 个")

    print("\n✓ 策略工厂测试完成")
    return True


def test_hypothesis_learner():
    print("\n" + "=" * 60)
    print("测试3: 假设优先级学习")
    print("=" * 60)

    learner = HypothesisPriorityLearner(
        feature_dim=10,
        learning_rate=0.01,
        exploration_bonus=0.1
    )

    print("\n--- 注册假设 ---")
    for i in range(5):
        hypothesis = HypothesisSpace(
            hypothesis_id=uuid4(),
            features={
                f"feature_{j}": HypothesisFeature(
                    feature_id=f"feature_{j}",
                    value=np.random.rand(),
                    weight=1.0
                )
                for j in range(5)
            },
            problem_type=f"problem_{i % 2}",
            solution_type=f"solution_{i}"
        )
        hid = learner.register_hypothesis(hypothesis)
        print(f"  注册假设 {i+1}: {str(hid)[:8]}...")

    print("\n--- 更新优先级 ---")
    ranked = learner.rank_hypotheses()
    for score in ranked[:3]:
        print(f"  排名 {score.rank}: {str(score.hypothesis_id)[:8]}... 分数={score.score:.4f}")

    print("\n--- 验证更新 ---")
    for i, score in enumerate(ranked[:3]):
        verification = {
            "success": i == 0,
            "reward": 0.5 - i * 0.1,
            "feedback": {"test": True}
        }
        new_score = learner.update_priority(score.hypothesis_id, verification)
        print(f"  假设 {str(score.hypothesis_id)[:8]}... 更新后分数={new_score:.4f}")

    print("\n--- 冲突检测 ---")
    conflicts = learner.get_conflicts(unresolved_only=True)
    print(f"  检测到冲突: {len(conflicts)} 个")
    for conflict in conflicts:
        print(f"    类型: {conflict.conflict_type.value}")

    stats = learner.get_statistics()
    print(f"\n--- 统计信息 ---")
    print(f"  总假设数: {stats['total_hypotheses']}")
    print(f"  冲突数: {stats['total_conflicts']}")
    print(f"  验证次数: {stats['verification_count']}")

    print("\n✓ 假设优先级学习测试完成")
    return True


def test_environments():
    print("\n" + "=" * 60)
    print("测试4: 强化学习环境")
    print("=" * 60)

    print("\n--- 多臂赌博机 ---")
    bandit = MultiArmedBandit(num_arms=10, seed=42)
    state = bandit.reset()
    info = bandit.get_info()
    print(f"  臂数: {info.num_actions}")
    print(f"  最优臂: {bandit.get_optimal_action()}")

    total_reward = 0
    for _ in range(100):
        action = np.random.randint(10)
        result = bandit.step(action)
        total_reward += result.reward
    print(f"  100步总奖励: {total_reward:.2f}")

    print("\n--- 上下文赌博机 ---")
    ctx_bandit = ContextualBandit(num_actions=5, context_dim=10, seed=42)
    state = ctx_bandit.reset()
    info = ctx_bandit.get_info()
    print(f"  动作数: {info.num_actions}")
    print(f"  上下文维度: {info.state_dim}")
    print(f"  初始状态维度: {len(state)}")

    print("\n--- 网格世界 ---")
    grid = GridWorld(width=5, height=5, stochastic=False)
    state = grid.reset()
    info = grid.get_info()
    print(f"  网格大小: {info.state_dim} (5x5)")
    print(f"  动作数: {info.num_actions}")

    done = False
    steps = 0
    while not done and steps < 50:
        action = grid.get_optimal_action()
        result = grid.step(action)
        done = result.done
        steps += 1
    print(f"  到达目标步数: {steps}")

    print("\n--- 假设测试环境 ---")
    hyp_env = HypothesisTestEnvironment(num_hypotheses=10, num_actions=5, seed=42)
    state = hyp_env.reset()
    info = hyp_env.get_info()
    print(f"  假设数: {info.state_dim}")
    print(f"  动作数: {info.num_actions}")

    print("\n✓ 环境测试完成")
    return True


def test_rl_agent():
    print("\n" + "=" * 60)
    print("测试5: RL智能体集成")
    print("=" * 60)

    env = MultiArmedBandit(num_arms=10, seed=42)

    config = AgentConfig(
        strategy_type="epsilon_greedy",
        strategy_params={"epsilon": 0.1},
        use_hypothesis_learning=True,
        max_episodes=100,
        max_steps_per_episode=50
    )

    agent = RLAgent(env, config)

    print("\n--- 训练100个episode ---")
    result = agent.train(num_episodes=100, verbose=False)

    print(f"  实验ID: {result.experiment_id}")
    print(f"  策略: {result.strategy_name}")
    print(f"  环境: {result.environment_name}")
    print(f"  总时间: {result.total_time:.2f}s")
    print(f"  收敛episode: {result.convergence_episode}")

    metrics = agent.get_strategy_metrics()
    print(f"\n--- 最终指标 ---")
    print(f"  累积奖励: {metrics.cumulative_reward:.2f}")
    print(f"  平均奖励: {metrics.average_reward:.4f}")
    print(f"  探索率: {metrics.exploration_rate:.1%}")

    if agent.hypothesis_learner:
        hyp_stats = agent.get_hypothesis_statistics()
        print(f"\n--- 假设学习统计 ---")
        print(f"  总假设数: {hyp_stats['total_hypotheses']}")
        print(f"  验证次数: {hyp_stats['verification_count']}")

    print("\n✓ RL智能体测试完成")
    return True


def test_experiment_framework():
    print("\n" + "=" * 60)
    print("测试6: 实验对比框架")
    print("=" * 60)

    environments = {
        "bandit": MultiArmedBandit(num_arms=10, seed=42),
        "hypothesis_test": HypothesisTestEnvironment(num_hypotheses=10, num_actions=5, seed=42)
    }

    strategies = [
        ("epsilon_greedy", {"epsilon": 0.1}),
        ("softmax", {"temperature": 1.0}),
        ("ucb", {"c": 2.0}),
    ]

    framework = ExperimentFramework(environments)

    print("\n--- 运行策略对比 ---")
    results = framework.run_comparison(
        strategies=strategies,
        num_episodes=100,
        num_runs=2,
        use_hypothesis_learning=False,
        verbose=True
    )

    print("\n--- 分析结果 ---")
    analysis = framework.analyze_results(results)

    for env_name, env_analysis in analysis.items():
        print(f"\n环境: {env_name}")
        print(f"  最佳策略: {env_analysis['best_strategy']}")
        print(f"  最佳奖励: {env_analysis['best_reward']:.2f}")
        print(f"  策略排名:")
        for strategy, reward in env_analysis['strategy_ranking']:
            print(f"    {strategy}: {reward:.2f}")

    print("\n✓ 实验对比框架测试完成")
    return True


def test_visualization():
    print("\n" + "=" * 60)
    print("测试7: 可视化工具")
    print("=" * 60)

    np.random.seed(42)
    rewards = np.cumsum(np.random.randn(100) * 0.5 + 0.1)
    rewards = rewards - rewards.min() + 0.1

    print(Visualizer.plot_learning_curve(rewards.tolist(), "学习曲线测试"))

    comparison_data = {
        "ε-greedy": (np.cumsum(np.random.randn(100) * 0.3 + 0.2) + 5).tolist(),
        "Softmax": (np.cumsum(np.random.randn(100) * 0.3 + 0.15) + 4).tolist(),
        "UCB": (np.cumsum(np.random.randn(100) * 0.3 + 0.25) + 6).tolist()
    }
    print(Visualizer.plot_comparison(comparison_data, "策略对比测试"))

    action_counts = {0: 150, 1: 200, 2: 180, 3: 120, 4: 250}
    print(Visualizer.plot_action_distribution(action_counts, "动作分布测试"))

    exploration_rates = [1.0 - i * 0.008 for i in range(100)]
    print(Visualizer.plot_exploration_rate(exploration_rates, "探索率衰减测试"))

    print("\n✓ 可视化工具测试完成")
    return True


def test_metrics_tracker():
    print("\n" + "=" * 60)
    print("测试8: 指标追踪器")
    print("=" * 60)

    tracker = MetricsTracker()

    print("\n--- 记录100个episode ---")
    for i in range(100):
        reward = np.random.randn() * 0.5 + 0.1 * i / 100
        length = int(np.random.randint(10, 50))
        exp_rate = max(0.01, 1.0 - i * 0.01)
        tracker.record_episode(reward, length, exp_rate)

    summary = tracker.get_summary()
    print(f"\n--- 汇总统计 ---")
    print(f"  总episodes: {summary['total_episodes']}")
    print(f"  平均奖励: {summary['avg_reward']:.4f}")
    print(f"  最大奖励: {summary['max_reward']:.4f}")
    print(f"  平均长度: {summary['avg_length']:.1f}")
    print(f"  最终探索率: {summary['final_exploration_rate']:.2%}")

    recent = tracker.get_recent_performance(20)
    print(f"\n--- 最近20个episode ---")
    print(f"  平均奖励: {recent['recent_avg_reward']:.4f}")
    print(f"  趋势: {recent['trend']}")

    converged, episode = tracker.check_convergence(window=20, threshold=0.1)
    print(f"\n  收敛检测: {'是' if converged else '否'} (episode {episode})")

    print("\n✓ 指标追踪器测试完成")
    return True


def test_full_integration():
    print("\n" + "=" * 60)
    print("测试9: 完整集成测试")
    print("=" * 60)

    print("\n--- 在多臂赌博机上测试所有策略 ---")
    env = MultiArmedBandit(num_arms=10, seed=42)
    env_info = env.get_info()

    strategies = StrategyFactory.create_all(env_info.num_actions)

    results = {}
    for name, strategy in strategies.items():
        env.reset()
        strategy.reset()

        total_reward = 0
        optimal_count = 0
        optimal_action = env.get_optimal_action()

        for step in range(200):
            action = strategy.select_action()
            result = env.step(action)
            strategy.update(action, result.reward)

            total_reward += result.reward
            if action == optimal_action:
                optimal_count += 1

        metrics = strategy.get_metrics()
        results[name] = {
            "total_reward": total_reward,
            "optimal_rate": optimal_count / 200,
            "exploration_rate": metrics.exploration_rate
        }

        print(f"\n  {name}:")
        print(f"    总奖励: {total_reward:.2f}")
        print(f"    最优动作率: {optimal_count/200:.1%}")

    best_strategy = max(results.items(), key=lambda x: x[1]["total_reward"])
    print(f"\n  最佳策略: {best_strategy[0]} (奖励={best_strategy[1]['total_reward']:.2f})")

    print("\n✓ 完整集成测试完成")
    return True


def run_all_tests():
    print("\n" + "=" * 70)
    print(" 强化学习模块测试套件")
    print("=" * 70)

    tests = [
        ("动作选择策略", test_action_strategies),
        ("策略工厂", test_strategy_factory),
        ("假设优先级学习", test_hypothesis_learner),
        ("强化学习环境", test_environments),
        ("RL智能体集成", test_rl_agent),
        ("实验对比框架", test_experiment_framework),
        ("可视化工具", test_visualization),
        ("指标追踪器", test_metrics_tracker),
        ("完整集成", test_full_integration),
    ]

    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success, None))
        except Exception as e:
            import traceback
            results.append((name, False, str(e)))
            print(f"\n✗ {name} 测试失败: {e}")
            traceback.print_exc()

    print("\n" + "=" * 70)
    print(" 测试结果汇总")
    print("=" * 70)

    passed = 0
    failed = 0
    for name, success, error in results:
        status = "✓ 通过" if success else "✗ 失败"
        print(f"  {name}: {status}")
        if error:
            print(f"    错误: {error}")
        if success:
            passed += 1
        else:
            failed += 1

    print(f"\n总计: {passed} 通过, {failed} 失败")
    print("=" * 70)

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
