"""
学习源抽象基类测试
"""
import pytest
import asyncio
from src.prome.learning.types import LearningCapability, LearningEnvelope, LearningResult, LearningTask
from src.prome.learning.sources.base import LearningSource


class MockLearningSource(LearningSource):
    """模拟学习源实现，用于测试"""
    
    @property
    def source_type(self) -> str:
        return "mock"
    
    async def can_handle(self, task: LearningTask) -> bool:
        return task.learning_type in ["tutorial", "guide"]
    
    async def learn(self, task: LearningTask) -> LearningResult:
        return LearningResult(
            success=True,
            source_type="mock",
            target_name=task.target_name,
            knowledge_items=[{"title": "Mock Knowledge"}],
            skills_generated=1,
            skills_registered=1
        )
    
    def get_capabilities(self) -> list:
        return [
            LearningCapability(
                name="模拟学习",
                source_type="mock",
                description="用于测试的模拟学习源",
                supported_formats=["mock"],
                supported_task_types=["tutorial", "guide"]
            )
        ]


@pytest.fixture
def mock_source():
    return MockLearningSource()


@pytest.fixture
def sample_task():
    return LearningTask(
        task_id="test_001",
        description="Test learning task",
        learning_type="tutorial",
        target_name="TestGame"
    )


class TestLearningSource:
    """学习源基类测试"""
    
    def test_abstract_cannot_instantiate(self):
        """测试抽象类无法直接实例化"""
        with pytest.raises(TypeError):
            LearningSource()
    
    def test_source_type(self, mock_source):
        """测试source_type属性"""
        assert mock_source.source_type == "mock"
    
    @pytest.mark.asyncio
    async def test_can_handle_true(self, mock_source, sample_task):
        """测试can_handle返回True的情况"""
        result = await mock_source.can_handle(sample_task)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_can_handle_false(self, mock_source):
        """测试can_handle返回False的情况"""
        task = LearningTask(
            task_id="test_002",
            description="Unsupported task",
            learning_type="video_tutorial",  # 不支持的类型
            target_name="TestGame"
        )
        result = await mock_source.can_handle(task)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_learn(self, mock_source, sample_task):
        """测试learn方法"""
        result = await mock_source.learn(sample_task)
        assert result.success is True
        assert result.source_type == "mock"
        assert result.target_name == "TestGame"
        assert len(result.knowledge_items) == 1
        assert result.skills_generated == 1
        assert result.skills_registered == 1
    
    def test_get_capabilities(self, mock_source):
        """测试get_capabilities方法"""
        caps = mock_source.get_capabilities()
        assert len(caps) == 1
        assert caps[0].name == "模拟学习"
        assert caps[0].source_type == "mock"
        assert caps[0].can_handle("tutorial") is True
        assert caps[0].can_handle("unsupported") is False
    
    def test_wrap_result(self, mock_source):
        """测试wrap_result方法"""
        knowledge = {"key": "value"}
        metadata = {"pages": 5}
        envelope = mock_source.wrap_result(knowledge, metadata)
        
        assert envelope.source_type == "mock"
        assert envelope.knowledge == knowledge
        assert envelope.metadata == metadata
    
    def test_repr(self, mock_source):
        """测试__repr__方法"""
        assert "MockLearningSource" in repr(mock_source)
        assert "mock" in repr(mock_source)


class TestLearningTask:
    """学习任务测试"""
    
    def test_create_task(self):
        """测试创建学习任务"""
        task = LearningTask(
            task_id="test_001",
            description="Test",
            learning_type="tutorial",
            target_name="Game"
        )
        assert task.task_id == "test_001"
        assert task.max_pages == 10  # 默认值
        assert task.timeout == 300.0  # 默认值
        assert task.keywords == []  # 默认值
    
    def test_create_task_with_options(self):
        """测试创建带选项的学习任务"""
        task = LearningTask(
            task_id="test_002",
            description="Test with options",
            learning_type="guide",
            target_name="App",
            source_url="https://example.com",
            max_pages=5,
            keywords=["test", "guide"]
        )
        assert task.source_url == "https://example.com"
        assert task.max_pages == 5
        assert task.keywords == ["test", "guide"]


class TestLearningResult:
    """学习结果测试"""
    
    def test_create_result(self):
        """测试创建学习结果"""
        result = LearningResult(
            success=True,
            source_type="web",
            target_name="Game",
            skills_generated=2,
            skills_registered=1
        )
        assert result.success is True
        assert result.errors == []  # 默认值
        assert result.metadata == {}  # 默认值
    
    def test_create_result_with_errors(self):
        """测试创建带错误的学习结果"""
        result = LearningResult(
            success=False,
            source_type="web",
            target_name="Game",
            errors=["Page timeout", "Content not found"]
        )
        assert result.success is False
        assert len(result.errors) == 2


class TestLearningEnvelope:
    """学习信封测试"""
    
    def test_create_envelope(self):
        """测试创建学习信封"""
        envelope = LearningEnvelope(
            source_type="web",
            knowledge={"key": "value"}
        )
        assert envelope.source_type == "web"
        assert envelope.knowledge == {"key": "value"}
    
    def test_to_dict(self):
        """测试to_dict方法"""
        envelope = LearningEnvelope(
            source_type="web",
            knowledge={"key": "value"},
            metadata={"pages": 5}
        )
        d = envelope.to_dict()
        assert d["source_type"] == "web"
        assert "key" in d["knowledge"] or d["knowledge"] == "{'key': 'value'}"
        assert d["metadata"] == {"pages": 5}
        assert "timestamp" in d
