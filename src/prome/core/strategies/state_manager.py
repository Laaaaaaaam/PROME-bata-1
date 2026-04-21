"""
状态管理策略实现
"""

from datetime import datetime
from typing import Any, Dict

from ..protocols import StateManagerProtocol
from ...foundation.schemas import State


class StateManager:
    def __init__(self, manager: StateManagerProtocol):
        self._manager = manager

    def get_state(self, task_id: str) -> Any:
        return self._manager.get_state(task_id)

    def update_state(self, task_id: str, **kwargs: Any) -> None:
        return self._manager.update_state(task_id, **kwargs)

    def save_checkpoint(self, task_id: str) -> None:
        if hasattr(self._manager, 'save_checkpoint'):
            self._manager.save_checkpoint(task_id)

    def load_checkpoint(self, task_id: str) -> Any:
        if hasattr(self._manager, 'load_checkpoint'):
            return self._manager.load_checkpoint(task_id)
        return None


class SimpleStateManager:
    def get_state(self, task_id: str) -> Any:
        return None

    def update_state(self, task_id: str, **kwargs: Any) -> None:
        pass

    def save_checkpoint(self, task_id: str) -> None:
        pass

    def load_checkpoint(self, task_id: str) -> Any:
        return None

    @staticmethod
    def update_state_from_execution(
        old_state: State,
        action: Any,
        execution_result: Dict[str, Any],
    ) -> State:
        new_features = old_state.features.copy()
        new_features["last_action"] = action.skill_name if hasattr(action, 'skill_name') else str(action)
        new_features["last_result"] = execution_result.get("success", False)
        new_features["last_updated"] = datetime.utcnow().isoformat()

        return State(
            state_id=str(old_state.state_id) + "_updated",
            timestamp=datetime.utcnow(),
            features=new_features,
            raw_context=old_state.raw_context,
        )
