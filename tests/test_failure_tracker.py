"""
失败追踪器单元测试
"""
import pytest
from unittest.mock import Mock, AsyncMock
from datetime import datetime, timedelta

from src.prome.brains.failure_tracker import FailureTracker


class TestFailureTracker:
    """测试 FailureTracker 类"""
    
    @pytest.fixture
    def tracker(self):
        """创建失败追踪器实例"""
        return FailureTracker()
    
    @pytest.fixture
    def tracker_with_memory(self):
        """创建带记忆系统的失败追踪器实例"""
        memory = Mock()
        memory.store_failure = AsyncMock()
        return FailureTracker(memory=memory)
    
    def test_init(self, tracker):
        """测试初始化"""
        assert tracker.failure_counts == {}
        assert tracker.failure_reasons == {}
        assert tracker.failure_timestamps == {}
        assert tracker.success_tasks == set()
    
    def test_record_failure(self, tracker):
        """测试记录失败"""
        task_id = "task_123"
        reason = "API timeout"
        
        count = tracker.record_failure(task_id, reason)
        
        assert count == 1
        assert tracker.get_count(task_id) == 1
        assert tracker.get_reasons(task_id) == ["API timeout"]
    
    def test_record_multiple_failures(self, tracker):
        """测试多次记录失败"""
        task_id = "task_123"
        
        tracker.record_failure(task_id, "Error 1")
        tracker.record_failure(task_id, "Error 2")
        tracker.record_failure(task_id, "Error 3")
        
        assert tracker.get_count(task_id) == 3
        assert len(tracker.get_reasons(task_id)) == 3
        assert "Error 1" in tracker.get_reasons(task_id)
        assert "Error 2" in tracker.get_reasons(task_id)
        assert "Error 3" in tracker.get_reasons(task_id)
    
    def test_record_success_resets_count(self, tracker):
        """测试记录成功重置失败计数"""
        task_id = "task_123"
        
        tracker.record_failure(task_id, "Error 1")
        tracker.record_failure(task_id, "Error 2")
        assert tracker.get_count(task_id) == 2
        
        tracker.record_success(task_id)
        
        assert tracker.get_count(task_id) == 0
        assert tracker.get_reasons(task_id) == []
        assert task_id in tracker.success_tasks
    
    def test_get_count_nonexistent_task(self, tracker):
        """测试获取不存在任务的失败次数"""
        count = tracker.get_count("nonexistent_task")
        assert count == 0
    
    def test_get_reasons_nonexistent_task(self, tracker):
        """测试获取不存在任务的失败原因"""
        reasons = tracker.get_reasons("nonexistent_task")
        assert reasons == []
    
    def test_has_failed(self, tracker):
        """测试检查是否失败过"""
        task_id = "task_123"
        
        assert tracker.has_failed(task_id) is False
        
        tracker.record_failure(task_id, "Error")
        assert tracker.has_failed(task_id) is True
        
        tracker.record_success(task_id)
        assert tracker.has_failed(task_id) is False
    
    def test_should_trigger_learning(self, tracker):
        """测试是否应触发学习"""
        task_id = "task_123"
        
        # 失败 1 次，不应触发
        tracker.record_failure(task_id, "Error 1")
        assert tracker.should_trigger_learning(task_id, threshold=3) is False
        
        # 失败 2 次，不应触发
        tracker.record_failure(task_id, "Error 2")
        assert tracker.should_trigger_learning(task_id, threshold=3) is False
        
        # 失败 3 次，应触发
        tracker.record_failure(task_id, "Error 3")
        assert tracker.should_trigger_learning(task_id, threshold=3) is True
    
    def test_should_trigger_learning_custom_threshold(self, tracker):
        """测试自定义阈值触发学习"""
        task_id = "task_123"
        
        tracker.record_failure(task_id, "Error 1")
        tracker.record_failure(task_id, "Error 2")
        
        # 阈值为 2，应触发
        assert tracker.should_trigger_learning(task_id, threshold=2) is True
    
    def test_get_failure_patterns(self, tracker):
        """测试获取失败模式"""
        task_id = "task_123"
        
        # 记录多次失败
        tracker.record_failure(task_id, "Error A")
        tracker.record_failure(task_id, "Error A")
        tracker.record_failure(task_id, "Error B")
        
        patterns = tracker.get_failure_patterns(task_id)
        
        assert patterns["has_failures"] is True
        assert patterns["failure_count"] == 3
        assert len(patterns["common_reasons"]) > 0
        assert patterns["common_reasons"][0]["reason"] == "Error A"
        assert patterns["common_reasons"][0]["count"] == 2
    
    def test_get_failure_patterns_no_failures(self, tracker):
        """测试没有失败时的模式"""
        task_id = "task_123"
        
        patterns = tracker.get_failure_patterns(task_id)
        
        assert patterns["has_failures"] is False
        assert patterns["failure_count"] == 0
        assert patterns["common_reasons"] == []
    
    def test_get_statistics(self, tracker):
        """测试获取统计信息"""
        # 记录多个任务的失败
        tracker.record_failure("task_1", "Error A")
        tracker.record_failure("task_1", "Error A")
        tracker.record_failure("task_2", "Error B")
        tracker.record_failure("task_3", "Error A")
        
        # 记录成功
        tracker.record_success("task_success")
        
        stats = tracker.get_statistics()
        
        assert stats["total_failures"] == 4
        assert stats["total_failed_tasks"] == 3
        assert stats["total_successes"] == 1
        assert stats["average_failures_per_task"] > 0
        assert len(stats["top_failure_reasons"]) > 0
    
    def test_get_statistics_empty(self, tracker):
        """测试空统计信息"""
        stats = tracker.get_statistics()
        
        assert stats["total_failures"] == 0
        assert stats["total_failed_tasks"] == 0
        assert stats["total_successes"] == 0
        assert stats["average_failures_per_task"] == 0
    
    def test_reset(self, tracker):
        """测试重置追踪器"""
        tracker.record_failure("task_1", "Error")
        tracker.record_success("task_success")
        
        tracker.reset()
        
        assert tracker.get_count("task_1") == 0
        assert len(tracker.get_reasons("task_1")) == 0
        assert len(tracker.success_tasks) == 0
    
    @pytest.mark.asyncio
    async def test_record_failure_with_memory(self, tracker_with_memory):
        """测试带记忆系统时记录失败"""
        task_id = "task_123"
        reason = "API timeout"
        
        count = tracker_with_memory.record_failure(task_id, reason)
        
        assert count == 1
        tracker_with_memory.memory.store_failure.assert_called_once()
        
        # 验证存储的数据
        call_args = tracker_with_memory.memory.store_failure.call_args[0][0]
        assert call_args["task_id"] == task_id
        assert call_args["reason"] == reason
        assert call_args["failure_count"] == 1
    
    @pytest.mark.asyncio
    async def test_record_failure_memory_error_handling(self, tracker_with_memory):
        """测试记忆系统异常处理"""
        tracker_with_memory.memory.store_failure = AsyncMock(side_effect=Exception("Memory error"))
        
        # 不应该因为记忆系统异常而失败
        count = tracker_with_memory.record_failure("task_123", "Error")
        
        assert count == 1  # 内存中的计数仍然正确
    
    def test_record_failure_with_metadata(self, tracker):
        """测试记录失败时带元数据"""
        task_id = "task_123"
        reason = "API timeout"
        metadata = {"error_code": 500, "retry_count": 2}
        
        count = tracker.record_failure(task_id, reason, metadata)
        
        assert count == 1
        # 元数据在当前实现中未存储，但不应该报错
    
    def test_get_timestamps(self, tracker):
        """测试获取失败时间戳"""
        task_id = "task_123"
        
        before = datetime.now()
        tracker.record_failure(task_id, "Error 1")
        tracker.record_failure(task_id, "Error 2")
        after = datetime.now()
        
        timestamps = tracker.get_timestamps(task_id)
        
        assert len(timestamps) == 2
        assert all(before <= ts <= after for ts in timestamps)
    
    def test_multiple_tasks_independent(self, tracker):
        """测试多个任务独立追踪"""
        tracker.record_failure("task_1", "Error A")
        tracker.record_failure("task_1", "Error A")
        
        tracker.record_failure("task_2", "Error B")
        
        assert tracker.get_count("task_1") == 2
        assert tracker.get_count("task_2") == 1
        
        tracker.record_success("task_1")
        
        assert tracker.get_count("task_1") == 0
        assert tracker.get_count("task_2") == 1  # task_2 不受影响


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
