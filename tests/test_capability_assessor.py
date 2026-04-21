"""
能力评估器单元测试
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock, AsyncMock

from src.prome.brains.capability_assessor import (
    CapabilityAssessor,
    CapabilityAssessment
)
from src.prome.brains.failure_tracker import FailureTracker


class TestCapabilityAssessment:
    """测试 CapabilityAssessment 数据类"""
    
    def test_create_assessment(self):
        """测试创建能力评估结果"""
        assessment = CapabilityAssessment(
            task_id="task_123",
            task_type="API_CALL",
            skill_match=0.8,
            historical_success=0.7,
            knowledge_coverage=0.6,
            overall_score=0.72,
            should_learn=False,
            confidence_level="HIGH"
        )
        
        assert assessment.task_id == "task_123"
        assert assessment.task_type == "API_CALL"
        assert assessment.skill_match == 0.8
        assert assessment.historical_success == 0.7
        assert assessment.knowledge_coverage == 0.6
        assert assessment.overall_score == 0.72
        assert assessment.should_learn is False
        assert assessment.confidence_level == "HIGH"
    
    def test_assessment_to_dict(self):
        """测试评估结果转换为字典"""
        assessment = CapabilityAssessment(
            task_id="task_123",
            task_type="API_CALL",
            skill_match=0.8,
            historical_success=0.7,
            knowledge_coverage=0.6,
            overall_score=0.72,
            should_learn=False,
            confidence_level="HIGH"
        )
        
        result = assessment.to_dict()
        
        assert result["task_id"] == "task_123"
        assert result["task_type"] == "API_CALL"
        assert result["skill_match"] == 0.8
        assert result["historical_success"] == 0.7
        assert result["knowledge_coverage"] == 0.6
        assert result["overall_score"] == 0.72
        assert result["should_learn"] is False
        assert result["confidence_level"] == "HIGH"


class TestCapabilityAssessor:
    """测试 CapabilityAssessor 类"""
    
    @pytest.fixture
    def mock_memory(self):
        """创建模拟记忆系统"""
        memory = Mock()
        memory.retrieve_context = AsyncMock(return_value=[
            {"content": "relevant context 1"},
            {"content": "relevant context 2"},
            {"content": "relevant context 3"}
        ])
        memory.query_by_task_type = AsyncMock(return_value=[
            Mock(success=True),
            Mock(success=True),
            Mock(success=False),
            Mock(success=True)
        ])
        memory.query_count_by_type = Mock(return_value=10)
        return memory
    
    @pytest.fixture
    def mock_knowledge_base(self):
        """创建模拟知识库"""
        kb = Mock()
        kb.has_concept = AsyncMock(return_value=True)
        return kb
    
    @pytest.fixture
    def assessor(self, mock_memory, mock_knowledge_base):
        """创建能力评估器实例"""
        return CapabilityAssessor(
            memory=mock_memory,
            knowledge_base=mock_knowledge_base
        )
    
    def test_init(self, mock_memory, mock_knowledge_base):
        """测试初始化"""
        assessor = CapabilityAssessor(
            memory=mock_memory,
            knowledge_base=mock_knowledge_base
        )
        
        assert assessor.memory == mock_memory
        assert assessor.knowledge_base == mock_knowledge_base
        assert assessor.skill_match_weight == 0.4
        assert assessor.historical_success_weight == 0.4
        assert assessor.knowledge_coverage_weight == 0.2
    
    def test_init_custom_weights(self, mock_memory):
        """测试自定义权重初始化"""
        assessor = CapabilityAssessor(
            memory=mock_memory,
            skill_match_weight=0.5,
            historical_success_weight=0.3,
            knowledge_coverage_weight=0.2
        )
        
        assert assessor.skill_match_weight == 0.5
        assert assessor.historical_success_weight == 0.3
        assert assessor.knowledge_coverage_weight == 0.2
    
    @pytest.mark.asyncio
    async def test_assess_high_capability(self, assessor):
        """测试高能力评分任务评估"""
        task = Mock()
        task.id = "task_123"
        task.type = "API_CALL"
        task.description = "Call REST API endpoint"
        
        assessment = await assessor.assess(task)
        
        assert assessment.task_id == "task_123"
        assert assessment.task_type == "API_CALL"
        assert 0.0 <= assessment.skill_match <= 1.0
        assert 0.0 <= assessment.historical_success <= 1.0
        assert 0.0 <= assessment.knowledge_coverage <= 1.0
        assert 0.0 <= assessment.overall_score <= 1.0
        assert isinstance(assessment.confidence_level, str)
        assert assessment.confidence_level in ["HIGH", "MEDIUM", "LOW"]
    
    @pytest.mark.asyncio
    async def test_assess_low_capability_triggers_learning(self, assessor):
        """测试低能力评分触发学习"""
        # 模拟低能力评分
        assessor._calculate_skill_match = AsyncMock(return_value=0.3)
        assessor._calculate_historical_success = AsyncMock(return_value=0.2)
        assessor._calculate_knowledge_coverage = AsyncMock(return_value=0.3)
        
        task = Mock()
        task.id = "task_456"
        task.type = "NEW_TECHNOLOGY"
        task.description = "Unknown technology integration"
        
        assessment = await assessor.assess(task)
        
        assert assessment.overall_score < 0.6
        assert assessment.should_learn is True
        assert assessment.confidence_level == "LOW"
    
    @pytest.mark.asyncio
    async def test_calculate_skill_match(self, assessor, mock_memory):
        """测试技能匹配度计算"""
        task_description = "Call API endpoint"
        
        match_score = await assessor._calculate_skill_match(task_description)
        
        assert 0.0 <= match_score <= 1.0
        mock_memory.retrieve_context.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_calculate_historical_success(self, assessor, mock_memory):
        """测试历史成功率计算"""
        task_type = "API_CALL"
        
        success_rate = await assessor._calculate_historical_success(task_type)
        
        assert 0.0 <= success_rate <= 1.0
        mock_memory.query_by_task_type.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_calculate_knowledge_coverage(self, assessor, mock_knowledge_base):
        """测试知识覆盖度计算"""
        task_description = "Implement authentication with OAuth2"
        
        coverage = await assessor._calculate_knowledge_coverage(task_description)
        
        assert 0.0 <= coverage <= 1.0
    
    @pytest.mark.asyncio
    async def test_assess_without_memory(self):
        """测试没有记忆系统时的评估"""
        assessor = CapabilityAssessor(memory=None)
        
        task = Mock()
        task.id = "task_789"
        task.type = "GENERAL"
        task.description = "General task"
        
        assessment = await assessor.assess(task)
        
        assert assessment.overall_score == 0.5  # 默认中等评分
        assert assessment.should_learn is True  # 0.5 < 0.6
    
    @pytest.mark.asyncio
    async def test_assess_error_handling(self, assessor):
        """测试异常处理"""
        # 模拟记忆系统异常
        assessor.memory.retrieve_context = AsyncMock(side_effect=Exception("Memory error"))
        
        task = Mock()
        task.id = "task_error"
        task.type = "API_CALL"
        task.description = "Test error handling"
        
        # 应该不会因为异常而失败，而是返回默认值
        assessment = await assessor.assess(task)
        
        assert assessment is not None
        assert 0.0 <= assessment.overall_score <= 1.0
    
    def test_infer_task_type(self, assessor):
        """测试任务类型推断"""
        # API 调用 - 使用自定义类确保 str() 返回正确内容
        class MockTask:
            def __init__(self, desc):
                self.description = desc
            def __str__(self):
                return self.description
        
        task1 = MockTask("Call REST API")
        assert assessor._infer_task_type(task1) == "API_CALL"
        
        # 工作流
        task2 = MockTask("Business workflow processing")
        assert assessor._infer_task_type(task2) == "WORKFLOW"
        
        # UI 交互
        task3 = MockTask("Click the button on UI")
        assert assessor._infer_task_type(task3) == "UI_INTERACTION"
        
        # 新技术
        task4 = MockTask("Implement new unknown feature")
        assert assessor._infer_task_type(task4) == "NEW_TECHNOLOGY"
        
        # 通用任务
        task5 = MockTask("General task")
        assert assessor._infer_task_type(task5) == "GENERAL"
    
    def test_extract_keywords(self, assessor):
        """测试关键词提取"""
        text = "The quick brown fox jumps over the lazy dog is here"
        
        keywords = assessor._extract_keywords(text)
        
        assert "quick" in keywords
        assert "brown" in keywords
        assert "fox" in keywords
        assert "jumps" in keywords
        assert "the" not in keywords  # 停用词
        assert "is" not in keywords   # 停用词


class TestUncertaintyCalculation:
    """测试不确定性计算相关方法"""
    
    @pytest.fixture
    def assessor_no_memory(self):
        """创建无记忆系统的评估器"""
        return CapabilityAssessor(memory=None)
    
    def test_calculate_uncertainty_high_variance(self):
        """测试高方差情况下的不确定性计算"""
        assessor = CapabilityAssessor(memory=None)
        
        uncertainty = assessor._calculate_uncertainty(
            task_type="test",
            skill_match=0.9,
            historical_success=0.2,
            knowledge_coverage=0.8
        )
        
        assert uncertainty > 0.3
        assert 0.0 <= uncertainty <= 1.0
    
    def test_calculate_uncertainty_low_variance(self):
        """测试低方差情况下的不确定性计算"""
        assessor = CapabilityAssessor(memory=None)
        
        uncertainty = assessor._calculate_uncertainty(
            task_type="test",
            skill_match=0.7,
            historical_success=0.7,
            knowledge_coverage=0.7
        )
        
        assert uncertainty < 0.5
        assert 0.0 <= uncertainty <= 1.0
    
    def test_data_sufficiency_no_memory(self, assessor_no_memory):
        """测试无记忆系统时的数据充分性"""
        sufficiency = assessor_no_memory._calculate_data_sufficiency("test")
        
        assert sufficiency == 0.5
    
    def test_data_sufficiency_with_memory_zero_count(self):
        """测试记忆系统中计数为 0 时的数据充分性"""
        memory = Mock()
        memory.query_count_by_type = Mock(return_value=0)
        assessor = CapabilityAssessor(memory=memory)
        
        sufficiency = assessor._calculate_data_sufficiency("test")
        
        assert sufficiency == 0.0
    
    def test_data_sufficiency_with_memory_some_data(self):
        """测试记忆系统中有一定数据时的数据充分性"""
        memory = Mock()
        memory.query_count_by_type = Mock(return_value=10)
        assessor = CapabilityAssessor(memory=memory)
        
        sufficiency = assessor._calculate_data_sufficiency("test")
        
        assert 0.4 <= sufficiency <= 0.6
    
    def test_data_sufficiency_with_memory_enough_data(self):
        """测试记忆系统中有足够数据时的数据充分性"""
        memory = Mock()
        memory.query_count_by_type = Mock(return_value=100)
        assessor = CapabilityAssessor(memory=memory)
        
        sufficiency = assessor._calculate_data_sufficiency("test")
        
        assert sufficiency > 0.9
    
    def test_data_sufficiency_memory_exception(self):
        """测试记忆系统异常时的数据充分性"""
        memory = Mock()
        memory.query_count_by_type = Mock(side_effect=Exception("Memory error"))
        assessor = CapabilityAssessor(memory=memory)
        
        sufficiency = assessor._calculate_data_sufficiency("test")
        
        assert sufficiency == 0.0
    
    def test_data_sufficiency_invalid_return_type(self):
        """测试记忆系统返回非数值类型时的数据充分性"""
        memory = Mock()
        memory.query_count_by_type = Mock(return_value="invalid")
        assessor = CapabilityAssessor(memory=memory)
        
        sufficiency = assessor._calculate_data_sufficiency("test")
        
        assert sufficiency == 0.0
    
    def test_boundary_detection_uncertain_region(self):
        """测试不确定区域的能力边界检测"""
        assessor = CapabilityAssessor(memory=None)
        
        is_near, description = assessor._detect_boundary(
            task_type="test",
            overall_score=0.45,
            uncertainty=0.7
        )
        
        assert is_near is True
        assert "不确定区域" in description
    
    def test_boundary_detection_below_threshold(self):
        """测试低于阈值的能力边界检测"""
        assessor = CapabilityAssessor(memory=None)
        
        is_near, description = assessor._detect_boundary(
            task_type="test",
            overall_score=0.2,
            uncertainty=0.3
        )
        
        assert is_near is True
        assert "超出能力边界" in description
    
    def test_boundary_detection_confident(self):
        """测试高置信度时不接近边界"""
        assessor = CapabilityAssessor(memory=None)
        
        is_near, description = assessor._detect_boundary(
            task_type="test",
            overall_score=0.8,
            uncertainty=0.2
        )
        
        assert is_near is False
        assert description is None
    
    def test_confidence_interval_high_uncertainty(self):
        """测试高不确定性下的置信区间"""
        assessor = CapabilityAssessor(memory=None)
        
        lower, upper = assessor._calculate_confidence_interval(
            overall_score=0.5,
            uncertainty=0.8
        )
        
        assert upper - lower > 0.3
        assert 0.0 <= lower <= 0.5
        assert 0.5 <= upper <= 1.0
    
    def test_confidence_interval_low_uncertainty(self):
        """测试低不确定性下的置信区间"""
        assessor = CapabilityAssessor(memory=None)
        
        lower, upper = assessor._calculate_confidence_interval(
            overall_score=0.5,
            uncertainty=0.1
        )
        
        assert upper - lower < 0.15
        assert 0.0 <= lower <= 0.5
        assert 0.5 <= upper <= 1.0
    
    def test_confidence_interval_bounds_clamped(self):
        """测试置信区间边界被限制在 0-1"""
        assessor = CapabilityAssessor(memory=None)
        
        lower_near_0, upper_near_0 = assessor._calculate_confidence_interval(
            overall_score=0.05,
            uncertainty=0.8
        )
        
        assert lower_near_0 >= 0.0
        assert upper_near_0 <= 1.0
        
        lower_near_1, upper_near_1 = assessor._calculate_confidence_interval(
            overall_score=0.95,
            uncertainty=0.8
        )
        
        assert lower_near_1 >= 0.0
        assert upper_near_1 <= 1.0


class TestFailureTrackerEnhancements:
    """测试 FailureTracker 增强功能"""
    
    @pytest.fixture
    def tracker(self):
        """创建失败追踪器实例"""
        return FailureTracker()
    
    def test_failure_trend_insufficient_data(self, tracker):
        """测试数据不足的趋势分析"""
        tracker.record_failure("task_1", "Error 1")
        tracker.record_failure("task_1", "Error 2")
        
        trend = tracker.get_failure_trend("task_1")
        
        assert trend["has_trend"] is False
        assert trend["trend_direction"] == "unknown"
        assert trend["acceleration"] == 0.0
    
    def test_failure_trend_accelerating(self, tracker):
        """测试失败加速检测"""
        from datetime import timedelta
        
        base_time = datetime(2026, 1, 1, 0, 0, 0)
        
        tracker.failure_timestamps["task_1"] = [
            base_time,
            base_time + timedelta(hours=24),
            base_time + timedelta(hours=26),
            base_time + timedelta(hours=26.5),
            base_time + timedelta(hours=26.8),
        ]
        
        trend = tracker.get_failure_trend("task_1")
        
        assert trend["has_trend"] is True
        assert trend["trend_direction"] == "accelerating"
        assert trend["acceleration"] > 0.3
    
    def test_failure_trend_decelerating(self, tracker):
        """测试失败减速检测"""
        from datetime import timedelta
        
        base_time = datetime(2026, 1, 1, 0, 0, 0)
        
        tracker.failure_timestamps["task_1"] = [
            base_time,
            base_time + timedelta(hours=1),
            base_time + timedelta(hours=2),
            base_time + timedelta(hours=5),
            base_time + timedelta(hours=10),
        ]
        
        trend = tracker.get_failure_trend("task_1")
        
        assert trend["has_trend"] is True
        assert trend["trend_direction"] == "decelerating"
        assert trend["acceleration"] < -0.3
    
    def test_failure_trend_stable(self, tracker):
        """测试失败趋势稳定"""
        from datetime import timedelta
        
        base_time = datetime(2026, 1, 1, 0, 0, 0)
        
        tracker.failure_timestamps["task_1"] = [
            base_time,
            base_time + timedelta(hours=10),
            base_time + timedelta(hours=20),
            base_time + timedelta(hours=30),
            base_time + timedelta(hours=40),
        ]
        
        trend = tracker.get_failure_trend("task_1")
        
        assert trend["has_trend"] is True
        assert trend["trend_direction"] == "stable"
    
    def test_boundary_hints_no_boundaries(self, tracker):
        """测试无边界提示"""
        tracker.record_failure("task_1", "Error 1")
        tracker.record_failure("task_1", "Error 2")
        
        boundaries = tracker.get_capability_boundary_hints()
        
        assert len(boundaries) == 0
    
    def test_boundary_hints_with_boundaries(self, tracker):
        """测试有边界提示"""
        for i in range(5):
            tracker.record_failure("task_a", f"Error {i}")
        for i in range(3):
            tracker.record_failure("task_b", f"Error {i}")
        
        boundaries = tracker.get_capability_boundary_hints()
        
        assert len(boundaries) > 0
        assert boundaries[0]["task_id"] == "task_a"
        assert boundaries[0]["failure_count"] == 5
        assert boundaries[1]["failure_count"] == 3
    
    def test_boundary_hints_sorted_by_count(self, tracker):
        """测试边界提示按失败次数排序"""
        for i in range(3):
            tracker.record_failure("task_low", f"Error {i}")
        for i in range(7):
            tracker.record_failure("task_high", f"Error {i}")
        
        boundaries = tracker.get_capability_boundary_hints()
        
        assert boundaries[0]["task_id"] == "task_high"
        assert boundaries[1]["task_id"] == "task_low"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
