"""
强化学习动作选择策略模块
实现多种经典动作选择算法：ε-greedy、Softmax、UCB等
"""
import numpy as np
import math
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class StrategyType(Enum):
    EPSILON_GREEDY = "epsilon_greedy"
    SOFTMAX = "softmax"
    UCB = "ucb"
    THOMPSON_SAMPLING = "thompson_sampling"
    DECAYING_EPSILON = "decaying_epsilon"


@dataclass
class StrategyMetrics:
    cumulative_reward: float = 0.0
    total_steps: int = 0
    exploration_count: int = 0
    exploitation_count: int = 0
    action_counts: Dict[int, int] = field(default_factory=dict)
    action_rewards: Dict[int, float] = field(default_factory=dict)
    regret_history: List[float] = field(default_factory=list)
    reward_history: List[float] = field(default_factory=list)
    
    @property
    def exploration_rate(self) -> float:
        if self.total_steps == 0:
            return 0.0
        return self.exploration_count / self.total_steps
    
    @property
    def average_reward(self) -> float:
        if self.total_steps == 0:
            return 0.0
        return self.cumulative_reward / self.total_steps
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "cumulative_reward": self.cumulative_reward,
            "total_steps": self.total_steps,
            "exploration_rate": self.exploration_rate,
            "average_reward": self.average_reward,
            "action_counts": self.action_counts,
            "action_rewards": self.action_rewards
        }


class ActionSelectionStrategy(ABC):
    """
    动作选择策略基类
    定义所有策略必须实现的接口
    """
    
    def __init__(self, num_actions: int, name: str = "base"):
        self.num_actions = num_actions
        self.name = name
        self.q_values = np.zeros(num_actions)
        self.action_counts = np.zeros(num_actions)
        self.metrics = StrategyMetrics()
        self._step = 0
    
    @abstractmethod
    def select_action(self, state: Optional[np.ndarray] = None) -> int:
        pass
    
    @abstractmethod
    def update(self, action: int, reward: float) -> None:
        pass
    
    @abstractmethod
    def get_parameters(self) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def set_parameters(self, params: Dict[str, Any]) -> None:
        pass
    
    def reset(self) -> None:
        self.q_values = np.zeros(self.num_actions)
        self.action_counts = np.zeros(self.num_actions)
        self.metrics = StrategyMetrics()
        self._step = 0
    
    def _update_metrics(self, action: int, reward: float, is_exploration: bool):
        self.metrics.cumulative_reward += reward
        self.metrics.total_steps += 1
        self.metrics.reward_history.append(reward)
        
        if is_exploration:
            self.metrics.exploration_count += 1
        else:
            self.metrics.exploitation_count += 1
        
        self.metrics.action_counts[action] = self.metrics.action_counts.get(action, 0) + 1
        self.metrics.action_rewards[action] = self.metrics.action_rewards.get(action, 0) + reward
    
    def get_metrics(self) -> StrategyMetrics:
        return self.metrics


class EpsilonGreedyStrategy(ActionSelectionStrategy):
    """
    ε-贪婪策略
    以ε概率随机探索，以1-ε概率选择最优动作
    """
    
    def __init__(
        self, 
        num_actions: int, 
        epsilon: float = 0.1,
        epsilon_decay: float = 0.0,
        epsilon_min: float = 0.01
    ):
        super().__init__(num_actions, name="epsilon_greedy")
        self.epsilon = epsilon
        self.initial_epsilon = epsilon
        self.epsilon_decay = epsilon_decay
        self.epsilon_min = epsilon_min
    
    def select_action(self, state: Optional[np.ndarray] = None) -> int:
        is_exploration = np.random.random() < self.epsilon
        
        if is_exploration:
            action = np.random.randint(self.num_actions)
        else:
            max_q = np.max(self.q_values)
            best_actions = np.where(self.q_values == max_q)[0]
            action = np.random.choice(best_actions)
        
        self._last_action_exploration = is_exploration
        return action
    
    def update(self, action: int, reward: float) -> None:
        self._step += 1
        self.action_counts[action] += 1
        
        n = self.action_counts[action]
        self.q_values[action] += (reward - self.q_values[action]) / n
        
        if self.epsilon_decay > 0:
            self.epsilon = max(
                self.epsilon_min,
                self.epsilon * (1 - self.epsilon_decay)
            )
        
        self._update_metrics(action, reward, self._last_action_exploration)
    
    def get_parameters(self) -> Dict[str, Any]:
        return {
            "epsilon": self.epsilon,
            "epsilon_decay": self.epsilon_decay,
            "epsilon_min": self.epsilon_min
        }
    
    def set_parameters(self, params: Dict[str, Any]) -> None:
        self.epsilon = params.get("epsilon", self.epsilon)
        self.epsilon_decay = params.get("epsilon_decay", self.epsilon_decay)
        self.epsilon_min = params.get("epsilon_min", self.epsilon_min)
    
    def reset(self) -> None:
        super().reset()
        self.epsilon = self.initial_epsilon


class SoftmaxStrategy(ActionSelectionStrategy):
    """
    Softmax策略（Boltzmann探索）
    根据Q值的Boltzmann分布选择动作
    """
    
    def __init__(
        self, 
        num_actions: int, 
        temperature: float = 1.0,
        temperature_decay: float = 0.0,
        temperature_min: float = 0.1
    ):
        super().__init__(num_actions, name="softmax")
        self.temperature = temperature
        self.initial_temperature = temperature
        self.temperature_decay = temperature_decay
        self.temperature_min = temperature_min
    
    def select_action(self, state: Optional[np.ndarray] = None) -> int:
        exp_q = np.exp(self.q_values / self.temperature)
        probabilities = exp_q / np.sum(exp_q)
        
        action = np.random.choice(self.num_actions, p=probabilities)
        
        max_q = np.max(self.q_values)
        is_exploration = self.q_values[action] < max_q
        self._last_action_exploration = is_exploration
        
        return action
    
    def update(self, action: int, reward: float) -> None:
        self._step += 1
        self.action_counts[action] += 1
        
        n = self.action_counts[action]
        self.q_values[action] += (reward - self.q_values[action]) / n
        
        if self.temperature_decay > 0:
            self.temperature = max(
                self.temperature_min,
                self.temperature * (1 - self.temperature_decay)
            )
        
        self._update_metrics(action, reward, self._last_action_exploration)
    
    def get_parameters(self) -> Dict[str, Any]:
        return {
            "temperature": self.temperature,
            "temperature_decay": self.temperature_decay,
            "temperature_min": self.temperature_min
        }
    
    def set_parameters(self, params: Dict[str, Any]) -> None:
        self.temperature = params.get("temperature", self.temperature)
        self.temperature_decay = params.get("temperature_decay", self.temperature_decay)
        self.temperature_min = params.get("temperature_min", self.temperature_min)
    
    def reset(self) -> None:
        super().reset()
        self.temperature = self.initial_temperature
    
    def get_action_probabilities(self) -> np.ndarray:
        exp_q = np.exp(self.q_values / self.temperature)
        return exp_q / np.sum(exp_q)


class UCBStrategy(ActionSelectionStrategy):
    """
    上置信界策略（Upper Confidence Bound）
    平衡探索与利用，考虑不确定性
    """
    
    def __init__(
        self, 
        num_actions: int, 
        c: float = 2.0,
        c_decay: float = 0.0,
        c_min: float = 0.1
    ):
        super().__init__(num_actions, name="ucb")
        self.c = c
        self.initial_c = c
        self.c_decay = c_decay
        self.c_min = c_min
    
    def select_action(self, state: Optional[np.ndarray] = None) -> int:
        for a in range(self.num_actions):
            if self.action_counts[a] == 0:
                self._last_action_exploration = True
                return a
        
        ucb_values = self._compute_ucb_values()
        action = np.argmax(ucb_values)
        
        max_q = np.max(self.q_values)
        is_exploration = self.q_values[action] < max_q
        self._last_action_exploration = is_exploration
        
        return action
    
    def _compute_ucb_values(self) -> np.ndarray:
        total_counts = np.sum(self.action_counts)
        exploration_bonus = self.c * np.sqrt(
            np.log(total_counts) / self.action_counts
        )
        return self.q_values + exploration_bonus
    
    def update(self, action: int, reward: float) -> None:
        self._step += 1
        self.action_counts[action] += 1
        
        n = self.action_counts[action]
        self.q_values[action] += (reward - self.q_values[action]) / n
        
        if self.c_decay > 0:
            self.c = max(
                self.c_min,
                self.c * (1 - self.c_decay)
            )
        
        self._update_metrics(action, reward, self._last_action_exploration)
    
    def get_parameters(self) -> Dict[str, Any]:
        return {
            "c": self.c,
            "c_decay": self.c_decay,
            "c_min": self.c_min
        }
    
    def set_parameters(self, params: Dict[str, Any]) -> None:
        self.c = params.get("c", self.c)
        self.c_decay = params.get("c_decay", self.c_decay)
        self.c_min = params.get("c_min", self.c_min)
    
    def reset(self) -> None:
        super().reset()
        self.c = self.initial_c


class ThompsonSamplingStrategy(ActionSelectionStrategy):
    """
    Thompson Sampling策略
    基于贝叶斯推断的概率匹配策略
    """
    
    def __init__(
        self, 
        num_actions: int,
        prior_alpha: float = 1.0,
        prior_beta: float = 1.0
    ):
        super().__init__(num_actions, name="thompson_sampling")
        self.prior_alpha = prior_alpha
        self.prior_beta = prior_beta
        self.alphas = np.ones(num_actions) * prior_alpha
        self.betas = np.ones(num_actions) * prior_beta
        self.success_counts = np.zeros(num_actions)
        self.failure_counts = np.zeros(num_actions)
    
    def select_action(self, state: Optional[np.ndarray] = None) -> int:
        samples = np.array([
            np.random.beta(self.alphas[a], self.betas[a])
            for a in range(self.num_actions)
        ])
        action = np.argmax(samples)
        
        max_q = np.max(self.q_values)
        is_exploration = self.q_values[action] < max_q
        self._last_action_exploration = is_exploration
        
        return action
    
    def update(self, action: int, reward: float) -> None:
        self._step += 1
        self.action_counts[action] += 1
        
        n = self.action_counts[action]
        self.q_values[action] += (reward - self.q_values[action]) / n
        
        normalized_reward = (reward + 1) / 2
        if normalized_reward > 0.5:
            self.success_counts[action] += 1
            self.alphas[action] += 1
        else:
            self.failure_counts[action] += 1
            self.betas[action] += 1
        
        self._update_metrics(action, reward, self._last_action_exploration)
    
    def get_parameters(self) -> Dict[str, Any]:
        return {
            "prior_alpha": self.prior_alpha,
            "prior_beta": self.prior_beta,
            "alphas": self.alphas.copy(),
            "betas": self.betas.copy()
        }
    
    def set_parameters(self, params: Dict[str, Any]) -> None:
        self.prior_alpha = params.get("prior_alpha", self.prior_alpha)
        self.prior_beta = params.get("prior_beta", self.prior_beta)
        if "alphas" in params:
            self.alphas = params["alphas"].copy()
        if "betas" in params:
            self.betas = params["betas"].copy()
    
    def reset(self) -> None:
        super().reset()
        self.alphas = np.ones(self.num_actions) * self.prior_alpha
        self.betas = np.ones(self.num_actions) * self.prior_beta
        self.success_counts = np.zeros(self.num_actions)
        self.failure_counts = np.zeros(self.num_actions)


class DecayingEpsilonGreedyStrategy(EpsilonGreedyStrategy):
    """
    衰减ε-贪婪策略
    ε随时间步线性或指数衰减
    """
    
    def __init__(
        self,
        num_actions: int,
        epsilon_start: float = 1.0,
        epsilon_end: float = 0.01,
        decay_steps: int = 1000,
        decay_type: str = "exponential"
    ):
        super().__init__(num_actions, epsilon=epsilon_start)
        self.epsilon_start = epsilon_start
        self.epsilon_end = epsilon_end
        self.decay_steps = decay_steps
        self.decay_type = decay_type
        self.name = "decaying_epsilon"
    
    def _update_epsilon(self):
        if self.decay_type == "linear":
            progress = min(1.0, self._step / self.decay_steps)
            self.epsilon = self.epsilon_start - progress * (self.epsilon_start - self.epsilon_end)
        else:
            decay_rate = (self.epsilon_end / self.epsilon_start) ** (1 / self.decay_steps)
            self.epsilon = self.epsilon_start * (decay_rate ** self._step)
            self.epsilon = max(self.epsilon_end, self.epsilon)
    
    def select_action(self, state: Optional[np.ndarray] = None) -> int:
        self._update_epsilon()
        return super().select_action(state)
    
    def get_parameters(self) -> Dict[str, Any]:
        params = super().get_parameters()
        params.update({
            "epsilon_start": self.epsilon_start,
            "epsilon_end": self.epsilon_end,
            "decay_steps": self.decay_steps,
            "decay_type": self.decay_type
        })
        return params


class StrategyFactory:
    """
    策略工厂
    根据类型创建对应的策略实例
    """
    
    @staticmethod
    def create(
        strategy_type: StrategyType,
        num_actions: int,
        **kwargs
    ) -> ActionSelectionStrategy:
        strategies = {
            StrategyType.EPSILON_GREEDY: EpsilonGreedyStrategy,
            StrategyType.SOFTMAX: SoftmaxStrategy,
            StrategyType.UCB: UCBStrategy,
            StrategyType.THOMPSON_SAMPLING: ThompsonSamplingStrategy,
            StrategyType.DECAYING_EPSILON: DecayingEpsilonGreedyStrategy,
        }
        
        strategy_class = strategies.get(strategy_type)
        if strategy_class is None:
            raise ValueError(f"Unknown strategy type: {strategy_type}")
        
        return strategy_class(num_actions, **kwargs)
    
    @staticmethod
    def create_all(num_actions: int, default_params: bool = True) -> Dict[str, ActionSelectionStrategy]:
        if default_params:
            return {
                "epsilon_greedy": EpsilonGreedyStrategy(num_actions, epsilon=0.1),
                "softmax": SoftmaxStrategy(num_actions, temperature=1.0),
                "ucb": UCBStrategy(num_actions, c=2.0),
                "thompson_sampling": ThompsonSamplingStrategy(num_actions),
                "decaying_epsilon": DecayingEpsilonGreedyStrategy(num_actions)
            }
        return {
            "epsilon_greedy": EpsilonGreedyStrategy(num_actions),
            "softmax": SoftmaxStrategy(num_actions),
            "ucb": UCBStrategy(num_actions),
            "thompson_sampling": ThompsonSamplingStrategy(num_actions),
            "decaying_epsilon": DecayingEpsilonGreedyStrategy(num_actions)
        }
