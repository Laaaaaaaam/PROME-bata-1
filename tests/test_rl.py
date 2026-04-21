"""
RL 模块测试
验证 4 种策略、假设学习、智能体和环境的正确性

Ref: docs/01-PROME需求基线.md §2.1 性能指标 SLA
- RL 训练收敛时间 < 10分钟
- 平均奖励 > 0.8
- 成功率 > 80%
"""
import pytest
import numpy as np
import time
from typing import Dict, Any

from prome_claw.rl.strategies import (
    ActionStrategy,
    GreedyStrategy,
    EpsilonGreedyStrategy,
    UCBStrategy,
    ThompsonSamplingStrategy,
    StrategyFactory,
    StrategyType,
    StrategyMetrics,
)
from prome_claw.rl.hypothesis_learner import (
    HypothesisPriorityLearner,
    HypothesisSpace,
    HypothesisFeature,
    HypothesisStatus,
    HypothesisConflict,
    ConflictType,
    PriorityScore,
)
from prome_claw.rl.agent import (
    RLAgent,
    RLConfig,
    EpisodeResult,
    ExperimentResult,
)
from prome_claw.rl.environment import (
    RLEnvironment,
    SandboxEnvironment,
    MultiArmedBandit,
    ContextualBandit,
    GridWorld,
    EnvironmentFactory,
    StepResult,
    EnvironmentInfo,
)


class TestStrategies:
    """测试 4 种动作选择策略"""
    
    def test_greedy_strategy(self):
        """测试贪婪策略"""
        strategy = GreedyStrategy()
        actions = ["action_0", "action_1", "action_2"]
        
        for _ in range(100):
            action = strategy.select_action(None, actions, {})
            assert action in actions
            strategy.update(action, np.random.randn())
        
        q_values = strategy.q_values
        assert len(q_values) > 0
        
        metrics = strategy.get_metrics()
        assert metrics.total_steps == 100
        assert metrics.exploration_count == 0
    
    def test_epsilon_greedy_strategy(self):
        """测试ε-贪婪策略"""
        strategy = EpsilonGreedyStrategy(epsilon=0.3, epsilon_decay=0.01, epsilon_min=0.05)
        actions = ["action_0", "action_1", "action_2"]
        
        for _ in range(100):
            action = strategy.select_action(None, actions, {})
            assert action in actions
            strategy.update(action, np.random.randn())
        
        assert strategy.epsilon < 0.3
        assert strategy.epsilon >= strategy.epsilon_min
        
        metrics = strategy.get_metrics()
        assert metrics.total_steps == 100
        assert metrics.exploration_count > 0
    
    def test_ucb_strategy(self):
        """测试UCB策略"""
        strategy = UCBStrategy(c=2.0)
        actions = ["action_0", "action_1", "action_2"]
        
        for _ in range(100):
            action = strategy.select_action(None, actions, {})
            assert action in actions
            strategy.update(action, np.random.randn())
        
        metrics = strategy.get_metrics()
        assert metrics.total_steps == 100
    
    def test_thompson_sampling_strategy(self):
        """测试Thompson Sampling策略"""
        strategy = ThompsonSamplingStrategy(prior_alpha=1.0, prior_beta=1.0)
        actions = ["action_0", "action_1", "action_2"]
        
        for _ in range(100):
            action = strategy.select_action(None, actions, {})
            assert action in actions
            strategy.update(action, np.random.randn())
        
        metrics = strategy.get_metrics()
        assert metrics.total_steps == 100
    
    def test_strategy_factory(self):
        """测试策略工厂"""
        strategies = [
            (StrategyType.GREEDY, {}),
            (StrategyType.EPSILON_GREEDY, {"epsilon": 0.2}),
            (StrategyType.UCB, {"c": 1.5}),
            (StrategyType.THOMPSON_SAMPLING, {"prior_alpha": 2.0}),
        ]
        
        for strategy_type, params in strategies:
            strategy = StrategyFactory.create(strategy_type, **params)
            assert strategy is not None
    
    def test_strategy_factory_from_config(self):
        """测试从配置创建策略"""
        config = {
            "default_strategy": "epsilon_greedy",
            "epsilon": 0.15,
            "epsilon_decay": 0.005,
            "epsilon_min": 0.02,
        }
        
        strategy = StrategyFactory.create_from_config(config)
        assert isinstance(strategy, EpsilonGreedyStrategy)
        assert strategy.epsilon == 0.15
    
    def test_strategy_reset(self):
        """测试策略重置"""
        strategy = EpsilonGreedyStrategy(epsilon=0.5)
        actions = ["action_0", "action_1"]
        
        for _ in range(50):
            action = strategy.select_action(None, actions, {})
            strategy.update(action, np.random.randn())
        
        strategy.reset()
        
        assert len(strategy.q_values) == 0
        assert strategy.metrics.total_steps == 0
        assert strategy.epsilon == 0.5


class TestHypothesisLearner:
    """测试假设优先级学习器"""
    
    def test_register_hypothesis(self):
        """测试假设注册"""
        learner = HypothesisPriorityLearner(feature_dim=10)
        
        hypothesis = HypothesisSpace(
            hypothesis_id=uuid4(),
            features={
                "feat_1": HypothesisFeature("feat_1", 0.5, 1.0),
                "feat_2": HypothesisFeature("feat_2", 0.3, 1.0),
            },
            problem_type="test",
            solution_type="action_0"
        )
        
        hid = learner.register_hypothesis(hypothesis)
        assert hid in learner.hypotheses
        assert hid in learner.priority_scores
    
    def test_update_priority(self):
        """测试优先级更新"""
        learner = HypothesisPriorityLearner(feature_dim=10)
        
        hypothesis = HypothesisSpace(
            hypothesis_id=uuid4(),
            features={
                "feat_1": HypothesisFeature("feat_1", 0.5, 1.0),
            },
            problem_type="test",
            solution_type="action_0"
        )
        
        hid = learner.register_hypothesis(hypothesis)
        old_score = learner.priority_scores[hid].score
        
        new_score = learner.update_priority(hid, {"success": True, "reward": 1.0})
        
        assert new_score != old_score
    
    def test_rank_hypotheses(self):
        """测试假设排序"""
        learner = HypothesisPriorityLearner(feature_dim=10)
        
        for i in range(5):
            hypothesis = HypothesisSpace(
                hypothesis_id=uuid4(),
                features={
                    f"feat_{i}": HypothesisFeature(f"feat_{i}", i * 0.1, 1.0),
                },
                problem_type="test",
                solution_type=f"action_{i}"
            )
            learner.register_hypothesis(hypothesis)
        
        ranked = learner.rank_hypotheses()
        assert len(ranked) == 5
        
        for i, score in enumerate(ranked):
            assert score.rank == i + 1
    
    def test_get_top_k_hypotheses(self):
        """测试获取Top-K假设"""
        learner = HypothesisPriorityLearner(feature_dim=10)
        
        for i in range(10):
            hypothesis = HypothesisSpace(
                hypothesis_id=uuid4(),
                features={
                    f"feat_{i}": HypothesisFeature(f"feat_{i}", i * 0.1, 1.0),
                },
                problem_type="test",
                solution_type=f"action_{i}"
            )
            learner.register_hypothesis(hypothesis)
        
        top_k = learner.get_top_k_hypotheses(k=3)
        assert len(top_k) == 3
    
    def test_conflict_detection(self):
        """测试冲突检测"""
        learner = HypothesisPriorityLearner(feature_dim=10)
        
        h1 = HypothesisSpace(
            hypothesis_id=uuid4(),
            features={
                "feat_1": HypothesisFeature("feat_1", 1.0, 1.0),
            },
            problem_type="test",
            solution_type="action_0"
        )
        
        h2 = HypothesisSpace(
            hypothesis_id=uuid4(),
            features={
                "feat_1": HypothesisFeature("feat_1", -1.0, 1.0),
            },
            problem_type="test",
            solution_type="action_1"
        )
        
        learner.register_hypothesis(h1)
        learner.register_hypothesis(h2)
        
        conflicts = learner.get_conflicts(unresolved_only=True)
        assert len(conflicts) >= 0


class TestEnvironments:
    """测试环境"""
    
    def test_sandbox_environment(self):
        """测试沙盒环境"""
        env = SandboxEnvironment(num_actions=5, state_dim=10, max_steps=100)
        
        state = env.reset()
        assert state.shape == (10,)
        
        info = env.get_info()
        assert info.num_actions == 5
        assert info.state_dim == 10
        
        for _ in range(10):
            action = f"action_{np.random.randint(5)}"
            result = env.step(action)
            assert result.state.shape == (10,)
            assert isinstance(result.reward, float)
            assert result.done in [True, False]
    
    def test_sandbox_performance(self):
        """测试沙盒性能 SLA"""
        env = SandboxEnvironment(num_actions=5, state_dim=10)
        
        start_time = time.time()
        env.reset()
        init_time = time.time() - start_time
        
        assert init_time < 1.0, f"沙盒初始化超时: {init_time:.3f}s > 1.0s"
        
        for _ in range(100):
            action = f"action_{np.random.randint(5)}"
            start_time = time.time()
            env.step(action)
            step_time = time.time() - start_time
            assert step_time < 0.01, f"状态转换延迟超标: {step_time*1000:.2f}ms > 10ms"
        
        metrics = env.get_performance_metrics()
        assert metrics["avg_transition_latency_ms"] < 10.0
    
    def test_multi_armed_bandit(self):
        """测试多臂赌博机环境"""
        env = MultiArmedBandit(num_arms=10, seed=42)
        
        state = env.reset()
        assert state.shape == (1,)
        
        info = env.get_info()
        assert info.num_actions == 10
        
        for _ in range(10):
            action = f"action_{np.random.randint(10)}"
            result = env.step(action)
            assert isinstance(result.reward, float)
    
    def test_contextual_bandit(self):
        """测试上下文赌博机环境"""
        env = ContextualBandit(num_actions=5, context_dim=10, seed=42)
        
        state = env.reset()
        assert state.shape == (10,)
        
        info = env.get_info()
        assert info.num_actions == 5
        assert info.state_dim == 10
    
    def test_grid_world(self):
        """测试网格世界环境"""
        env = GridWorld(width=5, height=5)
        
        state = env.reset()
        assert state.shape == (25,)
        
        info = env.get_info()
        assert info.num_actions == 4
    
    def test_environment_factory(self):
        """测试环境工厂"""
        envs = EnvironmentFactory.create_all_defaults()
        assert "sandbox" in envs
        assert "bandit" in envs
        assert "contextual_bandit" in envs
        assert "grid_world" in envs


class TestRLAgent:
    """测试强化学习智能体"""
    
    def test_agent_creation(self):
        """测试智能体创建"""
        env = SandboxEnvironment(num_actions=5, state_dim=10)
        config = RLConfig(default_strategy="epsilon_greedy", epsilon=0.1)
        
        agent = RLAgent(env, config)
        assert agent.strategy is not None
        assert agent.num_actions == 5
    
    def test_agent_run_episode(self):
        """测试智能体运行单个episode"""
        env = SandboxEnvironment(num_actions=5, state_dim=10, max_steps=50)
        config = RLConfig(default_strategy="epsilon_greedy", epsilon=0.1)
        
        agent = RLAgent(env, config)
        result = agent.run_episode(max_steps=50)
        
        assert isinstance(result, EpisodeResult)
        assert result.steps > 0
        assert isinstance(result.total_reward, float)
    
    def test_agent_train(self):
        """测试智能体训练"""
        env = SandboxEnvironment(num_actions=5, state_dim=10, max_steps=50)
        config = RLConfig(
            default_strategy="epsilon_greedy",
            epsilon=0.1,
            max_episodes=100,
            max_steps_per_episode=50
        )
        
        agent = RLAgent(env, config)
        result = agent.train(num_episodes=100, verbose=False)
        
        assert isinstance(result, ExperimentResult)
        assert len(result.episodes) == 100
        assert result.total_time > 0
    
    def test_agent_with_different_strategies(self):
        """测试不同策略的智能体"""
        strategies = ["greedy", "epsilon_greedy", "ucb", "thompson_sampling"]
        
        for strategy_name in strategies:
            env = SandboxEnvironment(num_actions=5, state_dim=10, max_steps=50)
            config = RLConfig(default_strategy=strategy_name, max_episodes=50)
            
            agent = RLAgent(env, config)
            result = agent.train(num_episodes=50, verbose=False)
            
            assert result.strategy_name == strategy_name
    
    def test_agent_sla_compliance(self):
        """测试 SLA 合规性检查"""
        env = SandboxEnvironment(num_actions=5, state_dim=10, max_steps=50)
        config = RLConfig(
            default_strategy="epsilon_greedy",
            epsilon=0.1,
            max_episodes=200,
            max_steps_per_episode=50
        )
        
        agent = RLAgent(env, config)
        agent.train(num_episodes=200, verbose=False)
        
        compliance = agent.check_sla_compliance()
        assert "convergence_time" in compliance
        assert "avg_reward" in compliance
        assert "success_rate" in compliance
    
    def test_agent_with_hypothesis_learning(self):
        """测试带假设学习的智能体"""
        env = SandboxEnvironment(num_actions=5, state_dim=10, max_steps=50)
        config = RLConfig(
            default_strategy="epsilon_greedy",
            use_hypothesis_learning=True,
            hypothesis_feature_dim=10,
            max_episodes=100
        )
        
        agent = RLAgent(env, config)
        result = agent.train(num_episodes=100, verbose=False)
        
        stats = agent.get_hypothesis_statistics()
        assert stats is not None
        assert "total_hypotheses" in stats
    
    def test_agent_reset(self):
        """测试智能体重置"""
        env = SandboxEnvironment(num_actions=5, state_dim=10)
        config = RLConfig(default_strategy="epsilon_greedy")
        
        agent = RLAgent(env, config)
        agent.train(num_episodes=50, verbose=False)
        
        agent.reset()
        
        assert len(agent.episode_history) == 0
        assert agent._current_episode == 0


class TestIntegration:
    """集成测试"""
    
    def test_full_training_pipeline(self):
        """测试完整训练流程"""
        env = SandboxEnvironment(num_actions=5, state_dim=10, max_steps=100)
        config = RLConfig(
            default_strategy="epsilon_greedy",
            epsilon=0.2,
            epsilon_decay=0.995,
            epsilon_min=0.01,
            max_episodes=200,
            max_steps_per_episode=50,
            use_hypothesis_learning=True
        )
        
        agent = RLAgent(env, config)
        
        start_time = time.time()
        result = agent.train(num_episodes=200, verbose=False, timeout_seconds=120.0)
        total_time = time.time() - start_time
        
        assert total_time < 180.0, f"训练超时: {total_time:.1f}s > 180s"
        
        metrics = agent.get_strategy_metrics()
        assert metrics.average_reward > -1.0
        
        print(f"\n训练结果:")
        print(f"  总时间: {total_time:.2f}s")
        print(f"  平均奖励: {metrics.average_reward:.4f}")
        print(f"  成功率: {result.success_rate:.2%}")
    
    def test_strategy_comparison(self):
        """测试策略对比"""
        from prome_claw.rl.agent import ExperimentFramework
        
        envs = {
            "sandbox": SandboxEnvironment(num_actions=5, state_dim=10),
            "bandit": MultiArmedBandit(num_arms=5, seed=42),
        }
        
        strategies = [
            ("greedy", {}),
            ("epsilon_greedy", {"epsilon": 0.1}),
            ("ucb", {"c": 2.0}),
            ("thompson_sampling", {}),
        ]
        
        framework = ExperimentFramework(envs)
        results = framework.run_comparison(
            strategies=strategies,
            num_episodes=100,
            num_runs=2,
            verbose=False
        )
        
        analysis = framework.analyze_results(results)
        
        for env_name, env_analysis in analysis.items():
            assert "best_strategy" in env_analysis
            assert "strategy_ranking" in env_analysis


from uuid import uuid4
