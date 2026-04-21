"""
强化学习环境接口
定义标准环境接口和常用测试环境
"""
import numpy as np
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


@dataclass
class EnvironmentInfo:
    name: str
    num_actions: int
    state_dim: int
    description: str = ""
    max_steps: int = 1000
    has_terminal: bool = True


@dataclass
class StepResult:
    state: np.ndarray
    reward: float
    done: bool
    info: Dict[str, Any] = field(default_factory=dict)


class RLEnvironment(ABC):
    """
    强化学习环境基类
    定义所有环境必须实现的接口
    """
    
    def __init__(self, name: str = "base"):
        self.name = name
        self._step_count = 0
        self._total_reward = 0.0
        self._episode_count = 0
    
    @abstractmethod
    def reset(self) -> np.ndarray:
        pass
    
    @abstractmethod
    def step(self, action: int) -> StepResult:
        pass
    
    @abstractmethod
    def get_info(self) -> EnvironmentInfo:
        pass
    
    @abstractmethod
    def get_optimal_action(self, state: Optional[np.ndarray] = None) -> int:
        pass
    
    def render(self) -> Optional[np.ndarray]:
        return None
    
    def close(self) -> None:
        pass
    
    @property
    def step_count(self) -> int:
        return self._step_count
    
    @property
    def total_reward(self) -> float:
        return self._total_reward
    
    @property
    def episode_count(self) -> int:
        return self._episode_count


class MultiArmedBandit(RLEnvironment):
    """
    多臂赌博机环境
    经典的探索-利用权衡测试环境
    """
    
    def __init__(
        self,
        num_arms: int = 10,
        reward_std: float = 1.0,
        seed: Optional[int] = None,
        stationary: bool = True,
        drift_rate: float = 0.0
    ):
        super().__init__(name="multi_armed_bandit")
        self.num_arms = num_arms
        self.reward_std = reward_std
        self.stationary = stationary
        self.drift_rate = drift_rate
        
        if seed is not None:
            np.random.seed(seed)
        
        self.true_means = np.random.normal(0, 1, num_arms)
        self.optimal_arm = np.argmax(self.true_means)
        
        self._state = np.zeros(1)
        self._step_count = 0
        self._total_reward = 0.0
    
    def reset(self) -> np.ndarray:
        self._step_count = 0
        self._total_reward = 0.0
        return self._state.copy()
    
    def step(self, action: int) -> StepResult:
        self._step_count += 1
        
        if not self.stationary:
            self.true_means += np.random.normal(0, self.drift_rate, self.num_arms)
            self.optimal_arm = np.argmax(self.true_means)
        
        reward = np.random.normal(self.true_means[action], self.reward_std)
        self._total_reward += reward
        
        is_optimal = action == self.optimal_arm
        regret = self.true_means[self.optimal_arm] - self.true_means[action]
        
        return StepResult(
            state=self._state.copy(),
            reward=reward,
            done=False,
            info={
                "optimal_action": is_optimal,
                "regret": regret,
                "true_mean": self.true_means[action]
            }
        )
    
    def get_info(self) -> EnvironmentInfo:
        return EnvironmentInfo(
            name="multi_armed_bandit",
            num_actions=self.num_arms,
            state_dim=1,
            description=f"{self.num_arms}臂赌博机",
            max_steps=1000,
            has_terminal=False
        )
    
    def get_optimal_action(self, state: Optional[np.ndarray] = None) -> int:
        return int(self.optimal_arm)
    
    def get_true_means(self) -> np.ndarray:
        return self.true_means.copy()


class ContextualBandit(RLEnvironment):
    """
    上下文赌博机环境
    状态相关的动作选择
    """
    
    def __init__(
        self,
        num_actions: int = 5,
        context_dim: int = 10,
        seed: Optional[int] = None
    ):
        super().__init__(name="contextual_bandit")
        self.num_actions = num_actions
        self.context_dim = context_dim
        
        if seed is not None:
            np.random.seed(seed)
        
        self.weight_matrix = np.random.randn(context_dim, num_actions) * 0.5
        self._context = np.zeros(context_dim)
    
    def reset(self) -> np.ndarray:
        self._step_count = 0
        self._total_reward = 0.0
        self._context = np.random.randn(self.context_dim)
        return self._context.copy()
    
    def step(self, action: int) -> StepResult:
        self._step_count += 1
        
        expected_reward = np.dot(self._context, self.weight_matrix[:, action])
        reward = expected_reward + np.random.randn() * 0.1
        self._total_reward += reward
        
        optimal_action = np.argmax(np.dot(self._context, self.weight_matrix))
        is_optimal = action == optimal_action
        
        self._context = np.random.randn(self.context_dim)
        
        return StepResult(
            state=self._context.copy(),
            reward=reward,
            done=False,
            info={
                "optimal_action": is_optimal,
                "expected_reward": expected_reward
            }
        )
    
    def get_info(self) -> EnvironmentInfo:
        return EnvironmentInfo(
            name="contextual_bandit",
            num_actions=self.num_actions,
            state_dim=self.context_dim,
            description=f"上下文赌博机 (context_dim={self.context_dim})",
            max_steps=1000,
            has_terminal=False
        )
    
    def get_optimal_action(self, state: Optional[np.ndarray] = None) -> int:
        if state is None:
            state = self._context
        return int(np.argmax(np.dot(state, self.weight_matrix)))


class GridWorld(RLEnvironment):
    """
    网格世界环境
    经典的强化学习测试环境
    """
    
    def __init__(
        self,
        width: int = 5,
        height: int = 5,
        start_pos: Tuple[int, int] = (0, 0),
        goal_pos: Tuple[int, int] = (4, 4),
        obstacles: Optional[List[Tuple[int, int]]] = None,
        stochastic: bool = False,
        slip_prob: float = 0.2
    ):
        super().__init__(name="grid_world")
        self.width = width
        self.height = height
        self.start_pos = start_pos
        self.goal_pos = goal_pos
        self.obstacles = obstacles or []
        self.stochastic = stochastic
        self.slip_prob = slip_prob
        
        self.actions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        self.action_names = ["right", "down", "left", "up"]
        
        self._pos = start_pos
        self._step_count = 0
        self._total_reward = 0.0
        self.max_steps = width * height * 4
    
    def reset(self) -> np.ndarray:
        self._pos = self.start_pos
        self._step_count = 0
        self._total_reward = 0.0
        return self._get_state()
    
    def _get_state(self) -> np.ndarray:
        state = np.zeros(self.width * self.height)
        idx = self._pos[0] * self.width + self._pos[1]
        state[idx] = 1.0
        return state
    
    def _is_valid_pos(self, pos: Tuple[int, int]) -> bool:
        x, y = pos
        if x < 0 or x >= self.height or y < 0 or y >= self.width:
            return False
        if pos in self.obstacles:
            return False
        return True
    
    def step(self, action: int) -> StepResult:
        self._step_count += 1
        
        if self.stochastic and np.random.random() < self.slip_prob:
            action = np.random.randint(4)
        
        dx, dy = self.actions[action]
        new_pos = (self._pos[0] + dx, self._pos[1] + dy)
        
        if self._is_valid_pos(new_pos):
            self._pos = new_pos
        
        done = self._pos == self.goal_pos or self._step_count >= self.max_steps
        
        if self._pos == self.goal_pos:
            reward = 1.0
        elif self._pos in self.obstacles:
            reward = -1.0
        else:
            reward = -0.01
        
        self._total_reward += reward
        
        return StepResult(
            state=self._get_state(),
            reward=reward,
            done=done,
            info={
                "position": self._pos,
                "action_name": self.action_names[action]
            }
        )
    
    def get_info(self) -> EnvironmentInfo:
        return EnvironmentInfo(
            name="grid_world",
            num_actions=4,
            state_dim=self.width * self.height,
            description=f"{self.width}x{self.height}网格世界",
            max_steps=self.max_steps,
            has_terminal=True
        )
    
    def get_optimal_action(self, state: Optional[np.ndarray] = None) -> int:
        x, y = self._pos
        gx, gy = self.goal_pos
        
        dx = gx - x
        dy = gy - y
        
        if abs(dx) > abs(dy):
            return 1 if dx > 0 else 3
        else:
            return 0 if dy > 0 else 2
    
    def render(self) -> np.ndarray:
        grid = np.zeros((self.height, self.width))
        grid[self._pos] = 0.5
        grid[self.goal_pos] = 1.0
        for obs in self.obstacles:
            grid[obs] = -1.0
        return grid


class HypothesisTestEnvironment(RLEnvironment):
    """
    假设测试环境
    专门用于测试假设优先级学习
    """
    
    def __init__(
        self,
        num_hypotheses: int = 10,
        num_actions: int = 5,
        hypothesis_complexity: int = 3,
        seed: Optional[int] = None
    ):
        super().__init__(name="hypothesis_test")
        self.num_hypotheses = num_hypotheses
        self.num_actions = num_actions
        self.hypothesis_complexity = hypothesis_complexity
        
        if seed is not None:
            np.random.seed(seed)
        
        self.hypothesis_values = np.random.rand(num_hypotheses)
        self.action_effects = np.random.randn(num_hypotheses, num_actions)
        
        self._current_hypothesis = 0
        self._step_count = 0
        self._total_reward = 0.0
    
    def reset(self) -> np.ndarray:
        self._current_hypothesis = np.random.randint(self.num_hypotheses)
        self._step_count = 0
        self._total_reward = 0.0
        return self._get_state()
    
    def _get_state(self) -> np.ndarray:
        state = np.zeros(self.num_hypotheses)
        state[self._current_hypothesis] = 1.0
        return state
    
    def step(self, action: int) -> StepResult:
        self._step_count += 1
        
        base_value = self.hypothesis_values[self._current_hypothesis]
        action_effect = self.action_effects[self._current_hypothesis, action]
        
        reward = base_value + action_effect * 0.5 + np.random.randn() * 0.1
        self._total_reward += reward
        
        optimal_action = np.argmax(self.action_effects[self._current_hypothesis])
        is_optimal = action == optimal_action
        
        self._current_hypothesis = np.random.randint(self.num_hypotheses)
        
        return StepResult(
            state=self._get_state(),
            reward=reward,
            done=False,
            info={
                "hypothesis_id": self._current_hypothesis,
                "optimal_action": is_optimal,
                "base_value": base_value
            }
        )
    
    def get_info(self) -> EnvironmentInfo:
        return EnvironmentInfo(
            name="hypothesis_test",
            num_actions=self.num_actions,
            state_dim=self.num_hypotheses,
            description=f"假设测试环境 (hypotheses={self.num_hypotheses})",
            max_steps=1000,
            has_terminal=False
        )
    
    def get_optimal_action(self, state: Optional[np.ndarray] = None) -> int:
        return int(np.argmax(self.action_effects[self._current_hypothesis]))


class EnvironmentFactory:
    """
    环境工厂
    创建标准测试环境
    """
    
    @staticmethod
    def create(env_type: str, **kwargs) -> RLEnvironment:
        environments = {
            "bandit": MultiArmedBandit,
            "contextual_bandit": ContextualBandit,
            "grid_world": GridWorld,
            "hypothesis_test": HypothesisTestEnvironment
        }
        
        env_class = environments.get(env_type)
        if env_class is None:
            raise ValueError(f"Unknown environment type: {env_type}")
        
        return env_class(**kwargs)
    
    @staticmethod
    def create_all_defaults() -> Dict[str, RLEnvironment]:
        return {
            "bandit": MultiArmedBandit(num_arms=10, seed=42),
            "contextual_bandit": ContextualBandit(num_actions=5, context_dim=10, seed=42),
            "grid_world": GridWorld(width=5, height=5),
            "hypothesis_test": HypothesisTestEnvironment(num_hypotheses=10, num_actions=5, seed=42)
        }
