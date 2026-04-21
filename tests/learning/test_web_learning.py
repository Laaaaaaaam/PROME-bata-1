"""
网页学习源测试
"""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from src.prome.learning.types import LearningTask, LearningTaskType
from src.prome.learning.sources.web_learning import WebLearningSource


@pytest.fixture
def mock_dependencies():
    """模拟依赖组件"""
    return {
        "actor": Mock(),
        "perception": Mock(),
        "graph_manager": Mock(),
        "memory_manager": Mock(),
        "llm_provider": Mock(),
        "skill_writer": Mock(),
        "event_bus": Mock(),
        "distillation_engine": Mock(),
    }


@pytest.fixture
def web_source(mock_dependencies):
    """网页学习源实例"""
    return WebLearningSource(**mock_dependencies)


@pytest.fixture
def sample_web_task():
    return LearningTask(
        task_id="web_test_001",
        description="Learn game tutorial",
        learning_type=LearningTaskType.TUTORIAL.value,
        target_name="TestGame",
        source_url="https://example.com/tutorial",
        max_pages=5
    )


class TestWebLearningSource:
    """网页学习源测试"""
    
    def test_source_type(self, web_source):
        """测试source_type属性"""
        assert web_source.source_type == "web"
    
    @pytest.mark.asyncio
    async def test_can_handle_tutorial(self, web_source, sample_web_task):
        """测试能处理tutorial任务"""
        result = await web_source.can_handle(sample_web_task)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_can_handle_guide(self, web_source):
        """测试能处理guide任务"""
        task = LearningTask(
            task_id="test_002",
            description="Guide",
            learning_type=LearningTaskType.GUIDE.value,
            target_name="Game"
        )
        result = await web_source.can_handle(task)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_can_handle_documentation(self, web_source):
        """测试能处理documentation任务"""
        task = LearningTask(
            task_id="test_003",
            description="Doc",
            learning_type=LearningTaskType.DOCUMENTATION.value,
            target_name="Game"
        )
        result = await web_source.can_handle(task)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_can_handle_unsupported(self, web_source):
        """测试不能处理不支持的任务类型"""
        task = LearningTask(
            task_id="test_004",
            description="Video",
            learning_type="video_tutorial",
            target_name="Game"
        )
        result = await web_source.can_handle(task)
        assert result is False
    
    def test_get_capabilities(self, web_source):
        """测试获取能力列表"""
        caps = web_source.get_capabilities()
        assert len(caps) == 1
        assert caps[0].name == "网页教程学习"
        assert caps[0].source_type == "web"
        assert len(caps[0].supported_task_types) == 3
    
    def test_can_learn_with_dependencies(self, web_source):
        """测试依赖组件可用时can_learn返回True"""
        assert web_source._can_learn() is True
    
    def test_can_learn_without_actor(self, mock_dependencies):
        """测试actor缺失时can_learn返回False"""
        mock_dependencies["actor"] = None
        source = WebLearningSource(**mock_dependencies)
        assert source._can_learn() is False
    
    def test_can_learn_without_perception(self, mock_dependencies):
        """测试perception缺失时can_learn返回False"""
        mock_dependencies["perception"] = None
        source = WebLearningSource(**mock_dependencies)
        assert source._can_learn() is False
    
    def test_can_learn_without_llm(self, mock_dependencies):
        """测试llm_provider缺失时can_learn返回False"""
        mock_dependencies["llm_provider"] = None
        source = WebLearningSource(**mock_dependencies)
        assert source._can_learn() is False
    
    @pytest.mark.asyncio
    async def test_learn_without_dependencies(self):
        """测试依赖缺失时学习失败"""
        source = WebLearningSource(
            actor=None,
            perception=None,
            llm_provider=None
        )
        task = LearningTask(
            task_id="test_005",
            description="Test",
            learning_type="tutorial",
            target_name="Game"
        )
        result = await source.learn(task)
        assert result.success is False
        assert len(result.errors) > 0
        assert "依赖组件" in result.errors[0]
