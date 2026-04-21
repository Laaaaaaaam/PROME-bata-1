"""
目标检查策略实现
"""

from typing import List

from ..protocols import GoalCheckerProtocol
from ...foundation.schemas import State


class GoalChecker:
    def __init__(self, checker: GoalCheckerProtocol):
        self._checker = checker

    def is_achieved(self, goal: str, state: State) -> bool:
        return self._checker.is_achieved(goal, state)

    def __repr__(self) -> str:
        return f"GoalChecker({self._checker.__class__.__name__})"


class SimpleGoalChecker:
    def is_achieved(self, goal: str, state: State) -> bool:
        return state.features.get("last_result", False) is True


class CompositeGoalChecker:
    def __init__(self, checkers: List[GoalCheckerProtocol]):
        self._checkers = checkers

    def is_achieved(self, goal: str, state: State) -> bool:
        return all(c.is_achieved(goal, state) for c in self._checkers)
