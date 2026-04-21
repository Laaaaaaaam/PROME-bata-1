import pytest
from unittest.mock import MagicMock
from datetime import datetime
from uuid import uuid4

from prome.core.unified_memory import UnifiedMemorySystem
from prome.core.schemas import State, Action, ExecutionLog, Hypothesis
from prome.memory.manager import MemoryManagerImpl


class TestUnifiedMemorySystem:
    def setup_method(self):
        self.memory = UnifiedMemorySystem()

    def test_init_default(self):
        assert isinstance(self.memory.core, MemoryManagerImpl)
        assert self.memory.state_manager is None

    def test_init_with_core(self):
        core = MemoryManagerImpl()
        memory = UnifiedMemorySystem(core_memory=core)
        assert memory.core is core

    def test_state_manager_setter(self):
        mock_sm = MagicMock()
        self.memory.state_manager = mock_sm
        assert self.memory.state_manager is mock_sm

    def test_store_and_retrieve_log(self):
        state = State(features={"test": True})
        action = Action(skill_name="test_skill", parameters={})
        log = ExecutionLog(
            pre_state=state,
            action=action,
            expected_outcome="test",
            actual_feedback={"success": True},
            post_state=state,
            success=True,
        )
        self.memory.store_log(log)
        result = self.memory.retrieve_context(state)
        assert "recent_logs" in result

    def test_get_short_term_memory(self):
        state = State(features={"test": True})
        action = Action(skill_name="test_skill", parameters={})
        for i in range(3):
            log = ExecutionLog(
                pre_state=state,
                action=action,
                expected_outcome=f"test_{i}",
                actual_feedback={"success": True},
                post_state=state,
                success=True,
            )
            self.memory.store_log(log)

        recent = self.memory.get_short_term_memory(limit=2)
        assert len(recent) <= 2

    def test_get_long_term_memory(self):
        result = self.memory.get_long_term_memory("test query", limit=5)
        assert isinstance(result, list)

    def test_store_hypothesis(self):
        hypothesis = Hypothesis(
            source_log_ids=[uuid4()],
            problem_statement="test problem",
            proposed_solution="test solution",
            expected_improvement="test improvement",
        )
        hyp_id = self.memory.store_hypothesis(hypothesis)
        assert hyp_id is not None

    def test_retrieve_hypotheses(self):
        hypotheses = self.memory.retrieve_hypotheses()
        assert isinstance(hypotheses, list)

    def test_update_hypothesis_status(self):
        hypothesis = Hypothesis(
            source_log_ids=[uuid4()],
            problem_statement="test problem",
            proposed_solution="test solution",
            expected_improvement="test improvement",
        )
        self.memory.store_hypothesis(hypothesis)
        result = self.memory.update_hypothesis_status(str(hypothesis.hypothesis_id), "TESTING")
        assert isinstance(result, bool)

    def test_query_graph_attribution(self):
        result = self.memory.query_graph_attribution("test error")
        assert isinstance(result, dict)

    def test_store_execution_log_compat(self):
        state = State(features={"test": True})
        action = Action(skill_name="test_skill", parameters={})
        log = ExecutionLog(
            pre_state=state,
            action=action,
            expected_outcome="test",
            actual_feedback={"success": True},
            post_state=state,
            success=True,
        )
        log_id = self.memory.store_execution_log(log)
        assert log_id is not None

    def test_retrieve_execution_logs_compat(self):
        result = self.memory.retrieve_execution_logs("test", limit=5)
        assert isinstance(result, list)

    def test_get_state_no_state_manager(self):
        result = self.memory.get_state("nonexistent")
        assert result is None

    def test_get_state_with_state_manager(self):
        mock_sm = MagicMock()
        mock_sm.get_state.return_value = {"status": "running"}
        self.memory.state_manager = mock_sm
        result = self.memory.get_state("task_123")
        assert result == {"status": "running"}

    def test_save_checkpoint_no_state_manager(self):
        result = self.memory.save_checkpoint("task_123")
        assert result is False

    def test_save_checkpoint_with_state_manager(self):
        mock_sm = MagicMock()
        self.memory.state_manager = mock_sm
        result = self.memory.save_checkpoint("task_123")
        assert result is True
        mock_sm.save_checkpoint.assert_called_once_with("task_123")

    def test_load_checkpoint_no_state_manager(self):
        result = self.memory.load_checkpoint("task_123")
        assert result is None

    def test_load_checkpoint_with_state_manager(self):
        mock_sm = MagicMock()
        mock_sm.load_checkpoint.return_value = {"status": "paused"}
        self.memory.state_manager = mock_sm
        result = self.memory.load_checkpoint("task_123")
        assert result == {"status": "paused"}

    def test_get_memory_stats(self):
        stats = self.memory.get_memory_stats()
        assert "short_term" in stats
        assert "vector_db" in stats
        assert "graph_db" in stats
        assert "execution_logs" in stats["short_term"]
        assert "capacity" in stats["short_term"]

    def test_get_memory_stats_with_state_manager(self):
        mock_sm = MagicMock()
        mock_sm._states = {"task_1": {}, "task_2": {}}
        mock_sm.get_tracked_task_count.return_value = 2
        self.memory.state_manager = mock_sm
        stats = self.memory.get_memory_stats()
        assert "state_manager" in stats
        assert stats["state_manager"]["tracked_tasks"] == 2

    def test_clear_short_term_memory(self):
        state = State(features={"test": True})
        action = Action(skill_name="test_skill", parameters={})
        log = ExecutionLog(
            pre_state=state,
            action=action,
            expected_outcome="test",
            actual_feedback={"success": True},
            post_state=state,
            success=True,
        )
        self.memory.store_log(log)
        assert len(self.memory.get_short_term_memory()) > 0

        self.memory.clear_short_term_memory()
        assert len(self.memory.get_short_term_memory()) == 0
