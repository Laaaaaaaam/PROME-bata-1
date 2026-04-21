import pytest
from unittest.mock import MagicMock, AsyncMock
from datetime import datetime

from prome.core.unified_engine import UnifiedExecutionEngine, ExecutionMode, ExecutionStatus
from prome.core.schemas import State, Action
from prome.core.event_bus import reset_event_bus


class TestExecutionMode:
    def test_mode_values(self):
        assert ExecutionMode.INTERACTIVE.value == "interactive"
        assert ExecutionMode.AUTONOMOUS.value == "autonomous"
        assert ExecutionMode.SANDBOX.value == "sandbox"


class TestExecutionStatus:
    def test_status_values(self):
        assert ExecutionStatus.IDLE.value == "idle"
        assert ExecutionStatus.RUNNING.value == "running"
        assert ExecutionStatus.PAUSED.value == "paused"
        assert ExecutionStatus.COMPLETED.value == "completed"
        assert ExecutionStatus.FAILED.value == "failed"
        assert ExecutionStatus.CANCELLED.value == "cancelled"


class TestUnifiedExecutionEngine:
    def setup_method(self):
        reset_event_bus()

    def test_init_default(self):
        engine = UnifiedExecutionEngine()
        assert engine.status == ExecutionStatus.IDLE
        assert engine.mode == ExecutionMode.AUTONOMOUS

    def test_init_with_mode(self):
        engine = UnifiedExecutionEngine(mode=ExecutionMode.SANDBOX)
        assert engine.mode == ExecutionMode.SANDBOX

    def test_mode_setter(self):
        engine = UnifiedExecutionEngine()
        engine.mode = ExecutionMode.INTERACTIVE
        assert engine.mode == ExecutionMode.INTERACTIVE

    def test_executor_property(self):
        from prome.core.unified_executor import UnifiedSkillExecutor
        engine = UnifiedExecutionEngine()
        assert isinstance(engine.executor, UnifiedSkillExecutor)

    def test_perception_property(self):
        from prome.core.unified_perception import UnifiedPerceptionSystem
        engine = UnifiedExecutionEngine()
        assert isinstance(engine.perception, UnifiedPerceptionSystem)

    def test_memory_property(self):
        from prome.core.unified_memory import UnifiedMemorySystem
        engine = UnifiedExecutionEngine()
        assert isinstance(engine.memory, UnifiedMemorySystem)

    def test_cancel(self):
        engine = UnifiedExecutionEngine()
        engine._status = ExecutionStatus.RUNNING
        engine.cancel()
        assert engine.status == ExecutionStatus.CANCELLED

    def test_get_execution_history(self):
        engine = UnifiedExecutionEngine()
        history = engine.get_execution_history()
        assert isinstance(history, list)

    def test_get_stats(self):
        engine = UnifiedExecutionEngine()
        stats = engine.get_stats()
        assert "status" in stats
        assert "mode" in stats
        assert "current_iteration" in stats
        assert "total_executions" in stats
        assert "memory_stats" in stats

    def test_default_decide_with_elements(self):
        engine = UnifiedExecutionEngine()
        from prome.core.unified_perception import PerceptionResult

        mock_element = MagicMock()
        mock_element.position = (100, 200)
        result = PerceptionResult(elements=[mock_element])

        action = engine._default_decide(State(features={}), result)
        assert action.skill_name == "click"
        assert action.parameters["x"] == 100
        assert action.parameters["y"] == 200

    def test_default_decide_no_elements(self):
        engine = UnifiedExecutionEngine()
        from prome.core.unified_perception import PerceptionResult

        result = PerceptionResult(elements=[])
        action = engine._default_decide(State(features={}), result)
        assert action.skill_name == "observe"

    def test_update_state(self):
        engine = UnifiedExecutionEngine()
        old_state = State(features={"test": True})
        action = Action(skill_name="click", parameters={"x": 100, "y": 200})
        result = {"success": True}

        new_state = engine._update_state(old_state, action, result)
        assert new_state.features["last_action"] == "click"
        assert new_state.features["last_result"] is True

    def test_is_goal_achieved(self):
        engine = UnifiedExecutionEngine()
        state = State(features={"last_result": True})
        assert engine._is_goal_achieved("test", state) is True

        state2 = State(features={"last_result": False})
        assert engine._is_goal_achieved("test", state2) is False


@pytest.mark.asyncio
class TestUnifiedExecutionEngineAsync:
    def setup_method(self):
        reset_event_bus()

    async def test_run_basic(self):
        engine = UnifiedExecutionEngine(max_iterations=1)
        state = State(features={"goal": "test"})
        result = await engine.run("test goal", initial_state=state, max_iterations=1)
        assert "success" in result
        assert "iterations" in result
        assert result["iterations"] == 1

    async def test_run_with_mock_executor(self):
        from prome.core.unified_executor import UnifiedSkillExecutor
        from prome.core.unified_perception import PerceptionResult, PerceptionMode

        mock_executor = MagicMock(spec=UnifiedSkillExecutor)
        mock_executor.execute = AsyncMock(return_value={
            "success": True,
            "message": "ok",
            "execution_time_ms": 10,
            "retry_count": 0,
            "data": None,
        })
        mock_executor.get_available_skills = MagicMock(return_value=[
            {"name": "click", "schema": "click action"},
        ])

        mock_perception = MagicMock()
        mock_perception.perceive = AsyncMock(return_value=PerceptionResult(
            elements=[],
            state_id="test",
            mode=PerceptionMode.YOLO_OCR.value,
        ))
        mock_perception._mode = PerceptionMode.YOLO_OCR
        mock_perception._llm_provider = None

        engine = UnifiedExecutionEngine(
            executor=mock_executor,
            perception=mock_perception,
            max_iterations=1,
        )

        result = await engine.run("test goal", max_iterations=1)
        assert "success" in result

    async def test_run_cancel(self):
        engine = UnifiedExecutionEngine(max_iterations=1)
        result = await engine.run("test goal", max_iterations=1)
        engine.cancel()
        assert engine.status == ExecutionStatus.CANCELLED
