import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class RLState:
    state_id: str
    features: Dict[str, Any]
    timestamp: float = 0.0


@dataclass
class RLAction:
    action_id: str
    action_type: str
    parameters: Dict[str, Any]


@dataclass
class RLReward:
    value: float
    info: Dict[str, Any]


class RLAgentBase(ABC):
    @abstractmethod
    async def select_action(self, state: RLState) -> RLAction:
        pass

    @abstractmethod
    async def update(self, state: RLState, action: RLAction, reward: RLReward) -> None:
        pass


class RLStub(RLAgentBase):
    def __init__(self, exploration_rate: float = 0.1):
        self.exploration_rate = exploration_rate
        self._q_table: Dict[str, Dict[str, float]] = {}
        self._action_count: Dict[str, int] = {}
        self._total_updates = 0

    async def select_action(self, state: RLState) -> RLAction:
        import random

        if random.random() < self.exploration_rate:
            return RLAction(
                action_id=f"explore_{self._total_updates}",
                action_type="explore",
                parameters={},
            )

        state_actions = self._q_table.get(state.state_id, {})
        if not state_actions:
            return RLAction(
                action_id="default",
                action_type="wait",
                parameters={},
            )

        best_action = max(state_actions.items(), key=lambda x: x[1])
        return RLAction(
            action_id=best_action[0],
            action_type="learned",
            parameters={},
        )

    async def update(self, state: RLState, action: RLAction, reward: RLReward) -> None:
        self._total_updates += 1

        if state.state_id not in self._q_table:
            self._q_table[state.state_id] = {}

        if action.action_id not in self._q_table[state.state_id]:
            self._q_table[state.state_id][action.action_id] = 0.0

        learning_rate = 0.1
        discount_factor = 0.95

        current_q = self._q_table[state.state_id][action.action_id]
        max_future_q = max(self._q_table[state.state_id].values(), default=0.0)

        new_q = current_q + learning_rate * (
            reward.value + discount_factor * max_future_q - current_q
        )
        self._q_table[state.state_id][action.action_id] = new_q

        action_key = f"{state.state_id}:{action.action_id}"
        self._action_count[action_key] = self._action_count.get(action_key, 0) + 1

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_updates": self._total_updates,
            "states_known": len(self._q_table),
            "total_actions": sum(len(actions) for actions in self._q_table.values()),
            "exploration_rate": self.exploration_rate,
        }

    def reset(self) -> None:
        self._q_table.clear()
        self._action_count.clear()
        self._total_updates = 0


class RLEnvironmentStub:
    def __init__(self):
        self._current_state: Optional[RLState] = None
        self._step_count = 0
        self._max_steps = 100

    async def reset(self) -> RLState:
        self._step_count = 0
        self._current_state = RLState(
            state_id="initial",
            features={},
        )
        return self._current_state

    async def step(self, action: RLAction) -> tuple:
        self._step_count += 1

        if self._current_state is None:
            self._current_state = await self.reset()

        new_state = RLState(
            state_id=f"state_{self._step_count}",
            features={"step": self._step_count},
        )

        reward = RLReward(
            value=1.0 if self._step_count < self._max_steps else 0.0,
            info={"step": self._step_count},
        )

        done = self._step_count >= self._max_steps

        self._current_state = new_state
        return new_state, reward, done


async def run_rl_episode(
    agent: RLAgentBase,
    env: RLEnvironmentStub,
    max_steps: int = 100,
) -> Dict[str, Any]:
    state = await env.reset()
    total_reward = 0.0
    steps = 0

    for _ in range(max_steps):
        action = await agent.select_action(state)
        new_state, reward, done = await env.step(action)
        await agent.update(state, action, reward)

        total_reward += reward.value
        steps += 1
        state = new_state

        if done:
            break

    return {
        "total_reward": total_reward,
        "steps": steps,
    }
