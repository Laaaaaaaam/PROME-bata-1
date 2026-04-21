"""
强化学习集成模块
实现动作选择与假设学习的协同工作流程
"""
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4
import logging
import json

from .action_strategies import (
    ActionSelectionStrategy, StrategyFactory, StrategyType, StrategyMetrics
)
from .hypothesis_learner import (
    HypothesisPriorityLearner, HypothesisSpace, HypothesisFeature, HypothesisStatus
)
from .environment import RLEnvironment, StepResult

logger = logging.getLogger(__name__)


@dataclass
class AgentConfig:
    strategy_type: str = "epsilon_greedy"
    strategy_params: Dict[str, Any] = field(default_factory=lambda: {"epsilon": 0.1})
    hypothesis_feature_dim: int = 10
    hypothesis_learning_rate: float = 0.01
    use_hypothesis_learning: bool = True
    max_episodes: int = 1000
    max_steps_per_episode: int = 100


@dataclass
class EpisodeResult:
    episode: int
    total_reward: float
    steps: int
    exploration_rate: float
    avg_reward: float
    hypothesis_updates: int = 0
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()


@dataclass
class ExperimentResult:
    experiment_id: str
    strategy_name: str
    environment_name: str
    episodes: List[EpisodeResult] = field(default_factory=list)
    final_metrics: Dict[str, Any] = field(default_factory=dict)
    convergence_episode: int = -1
    total_time: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "strategy_name": self.strategy_name,
            "environment_name": self.environment_name,
            "episodes": [
                {
                    "episode": e.episode,
                    "total_reward": e.total_reward,
                    "steps": e.steps,
                    "exploration_rate": e.exploration_rate,
                    "avg_reward": e.avg_reward
                }
                for e in self.episodes
            ],
            "final_metrics": self.final_metrics,
            "convergence_episode": self.convergence_episode,
            "total_time": self.total_time
        }


class RLAgent:
    """
    强化学习智能体
    集成动作选择策略和假设学习
    """
    
    def __init__(
        self,
        env: RLEnvironment,
        config: Optional[AgentConfig] = None
    ):
        self.env = env
        self.config = config or AgentConfig()
        
        env_info = env.get_info()
        self.num_actions = env_info.num_actions
        
        self.strategy = self._create_strategy()
        
        if self.config.use_hypothesis_learning:
            self.hypothesis_learner = HypothesisPriorityLearner(
                feature_dim=self.config.hypothesis_feature_dim,
                learning_rate=self.config.hypothesis_learning_rate
            )
        else:
            self.hypothesis_learner = None
        
        self.episode_history: List[EpisodeResult] = []
        self._current_episode = 0
    
    def _create_strategy(self) -> ActionSelectionStrategy:
        strategy_type = StrategyType(self.config.strategy_type)
        return StrategyFactory.create(
            strategy_type=strategy_type,
            num_actions=self.num_actions,
            **self.config.strategy_params
        )
    
    def run_episode(
        self,
        max_steps: Optional[int] = None,
        render: bool = False
    ) -> EpisodeResult:
        max_steps = max_steps or self.config.max_steps_per_episode
        
        state = self.env.reset()
        total_reward = 0.0
        steps = 0
        hypothesis_updates = 0
        
        for step in range(max_steps):
            action = self._select_action(state)
            
            step_result = self.env.step(action)
            
            self.strategy.update(action, step_result.reward)
            
            if self.hypothesis_learner and step_result.info:
                self._update_hypothesis(action, step_result)
                hypothesis_updates += 1
            
            total_reward += step_result.reward
            steps += 1
            state = step_result.state
            
            if render:
                self.env.render()
            
            if step_result.done:
                break
        
        metrics = self.strategy.get_metrics()
        
        result = EpisodeResult(
            episode=self._current_episode,
            total_reward=total_reward,
            steps=steps,
            exploration_rate=metrics.exploration_rate,
            avg_reward=metrics.average_reward,
            hypothesis_updates=hypothesis_updates
        )
        
        self.episode_history.append(result)
        self._current_episode += 1
        
        return result
    
    def _select_action(self, state: np.ndarray) -> int:
        if self.hypothesis_learner:
            top_hypotheses = self.hypothesis_learner.get_top_k_hypotheses(k=3)
            if top_hypotheses:
                hypothesis_biases = np.zeros(self.num_actions)
                for hypothesis, score in top_hypotheses:
                    feature_dict = hypothesis.get_feature_dict()
                    for feat_id, value in feature_dict.items():
                        if feat_id.startswith("action_"):
                            try:
                                action_idx = int(feat_id.split("_")[1])
                                if 0 <= action_idx < self.num_actions:
                                    hypothesis_biases[action_idx] += value * score.score
                            except (ValueError, IndexError):
                                pass
                
                action = self.strategy.select_action(state)
                biased_action = np.argmax(hypothesis_biases) if np.any(hypothesis_biases) else action
                
                if np.random.random() < 0.3:
                    return biased_action
                return action
        
        return self.strategy.select_action(state)
    
    def _update_hypothesis(self, action: int, step_result: StepResult):
        hypothesis = HypothesisSpace(
            hypothesis_id=uuid4(),
            features={
                f"action_{action}": HypothesisFeature(
                    feature_id=f"action_{action}",
                    value=step_result.reward,
                    weight=1.0
                ),
                "reward": HypothesisFeature(
                    feature_id="reward",
                    value=step_result.reward,
                    weight=1.0
                )
            },
            problem_type="action_selection",
            solution_type=f"action_{action}",
            context={
                "action": action,
                "info": step_result.info
            }
        )
        
        self.hypothesis_learner.register_hypothesis(hypothesis)
        
        self.hypothesis_learner.update_priority(
            hypothesis.hypothesis_id,
            {
                "success": step_result.reward > 0,
                "reward": step_result.reward,
                "feedback": step_result.info
            }
        )
    
    def train(
        self,
        num_episodes: Optional[int] = None,
        verbose: bool = True
    ) -> ExperimentResult:
        num_episodes = num_episodes or self.config.max_episodes
        
        import time
        start_time = time.time()
        
        experiment_id = str(uuid4())[:8]
        
        if verbose:
            logger.info(f"开始训练: {num_episodes} episodes")
        
        for episode in range(num_episodes):
            result = self.run_episode()
            
            if verbose and (episode + 1) % 100 == 0:
                logger.info(
                    f"Episode {episode + 1}/{num_episodes}: "
                    f"reward={result.total_reward:.2f}, "
                    f"steps={result.steps}, "
                    f"exp_rate={result.exploration_rate:.2%}"
                )
        
        metrics = self.strategy.get_metrics()
        convergence_episode = self._find_convergence()
        
        total_time = time.time() - start_time
        
        result = ExperimentResult(
            experiment_id=experiment_id,
            strategy_name=self.strategy.name,
            environment_name=self.env.name,
            episodes=self.episode_history.copy(),
            final_metrics=metrics.to_dict(),
            convergence_episode=convergence_episode,
            total_time=total_time
        )
        
        if verbose:
            logger.info(f"训练完成: 总时间={total_time:.2f}s, 收敛episode={convergence_episode}")
        
        return result
    
    def _find_convergence(self, window: int = 50, threshold: float = 0.05) -> int:
        if len(self.episode_history) < window * 2:
            return -1
        
        rewards = [e.total_reward for e in self.episode_history]
        
        for i in range(window, len(rewards) - window):
            before = np.mean(rewards[i-window:i])
            after = np.mean(rewards[i:i+window])
            
            if abs(after - before) / (abs(before) + 1e-6) < threshold:
                return i
        
        return -1
    
    def get_strategy_metrics(self) -> StrategyMetrics:
        return self.strategy.get_metrics()
    
    def get_hypothesis_statistics(self) -> Optional[Dict[str, Any]]:
        if self.hypothesis_learner:
            return self.hypothesis_learner.get_statistics()
        return None
    
    def reset(self):
        self.strategy.reset()
        self.episode_history.clear()
        self._current_episode = 0
        if self.hypothesis_learner:
            self.hypothesis_learner = HypothesisPriorityLearner(
                feature_dim=self.config.hypothesis_feature_dim,
                learning_rate=self.config.hypothesis_learning_rate
            )


class ExperimentFramework:
    """
    实验对比框架
    比较不同策略组合的性能
    """
    
    def __init__(self, environments: Dict[str, RLEnvironment]):
        self.environments = environments
        self.results: Dict[str, List[ExperimentResult]] = {}
    
    def run_comparison(
        self,
        strategies: List[Tuple[str, Dict[str, Any]]],
        num_episodes: int = 500,
        num_runs: int = 3,
        use_hypothesis_learning: bool = True,
        verbose: bool = True
    ) -> Dict[str, Any]:
        all_results = {}
        
        for env_name, env in self.environments.items():
            env_results = []
            
            for strategy_name, strategy_params in strategies:
                run_results = []
                
                for run in range(num_runs):
                    config = AgentConfig(
                        strategy_type=strategy_name,
                        strategy_params=strategy_params,
                        use_hypothesis_learning=use_hypothesis_learning,
                        max_episodes=num_episodes
                    )
                    
                    env.reset()
                    agent = RLAgent(env, config)
                    result = agent.train(num_episodes, verbose=False)
                    run_results.append(result)
                
                avg_reward = np.mean([r.episodes[-1].total_reward for r in run_results])
                avg_convergence = np.mean([r.convergence_episode for r in run_results if r.convergence_episode > 0])
                
                env_results.append({
                    "strategy": strategy_name,
                    "params": strategy_params,
                    "avg_final_reward": avg_reward,
                    "avg_convergence": avg_convergence if not np.isnan(avg_convergence) else -1,
                    "runs": run_results
                })
                
                if verbose:
                    logger.info(
                        f"环境: {env_name}, 策略: {strategy_name}, "
                        f"平均奖励: {avg_reward:.2f}, "
                        f"平均收敛: {avg_convergence:.0f}"
                    )
            
            all_results[env_name] = env_results
        
        return all_results
    
    def analyze_results(
        self,
        results: Dict[str, Any]
    ) -> Dict[str, Any]:
        analysis = {}
        
        for env_name, env_results in results.items():
            best_strategy = max(env_results, key=lambda x: x["avg_final_reward"])
            
            rewards = [r["avg_final_reward"] for r in env_results]
            convergences = [r["avg_convergence"] for r in env_results]
            
            analysis[env_name] = {
                "best_strategy": best_strategy["strategy"],
                "best_reward": best_strategy["avg_final_reward"],
                "reward_std": np.std(rewards),
                "reward_range": (min(rewards), max(rewards)),
                "avg_convergence": np.mean([c for c in convergences if c > 0]) if any(c > 0 for c in convergences) else -1,
                "strategy_ranking": sorted(
                    [(r["strategy"], r["avg_final_reward"]) for r in env_results],
                    key=lambda x: x[1],
                    reverse=True
                )
            }
        
        return analysis
    
    def export_results(
        self,
        results: Dict[str, Any],
        filepath: str
    ) -> None:
        exportable = {}
        for env_name, env_results in results.items():
            exportable[env_name] = []
            for r in env_results:
                exportable[env_name].append({
                    "strategy": r["strategy"],
                    "params": r["params"],
                    "avg_final_reward": r["avg_final_reward"],
                    "avg_convergence": r["avg_convergence"]
                })
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(exportable, f, indent=2, ensure_ascii=False)
        
        logger.info(f"结果已导出到: {filepath}")
