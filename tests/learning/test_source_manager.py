"""
学习源管理器测试
"""
import pytest
from unittest.mock import Mock, AsyncMock
from src.prome.learning.types import LearningCapability, LearningResult, LearningTask
from src.prome.learning.sources.base import LearningSource
from src.prome.learning.source_manager import LearningSourceManager


class MockWebSource(LearningSource):
    """模拟网页学习源"""
    
    @property
    def source_type(self) -> str:
        return "web"
    
    async def can_handle(self, task: LearningTask) -> bool:
        return task.learning_type in ["tutorial", "guide"]
    
    async def learn(self, task: LearningTask) -> LearningResult:
        return LearningResult(
            success=True,
            source_type="web",
            target_name=task.target_name,
            skills_generated=2,
            skills_registered=1
        )
    
    def get_capabilities(self):
        return [
            LearningCapability(
                name="网页教程学习",
                source_type="web",
                description="从网页抓取教程",
                supported_task_types=["tutorial", "guide"]
            )
        ]


class MockDocSource(LearningSource):
    """模拟文档学习源"""
    
    @property
    def source_type(self) -> str:
        return "local_doc"
    
    async def can_handle(self, task: LearningTask) -> bool:
        return task.learning_type in ["documentation"]
    
    async def learn(self, task: LearningTask) -> LearningResult:
        return LearningResult(
            success=True,
            source_type="local_doc",
            target_name=task.target_name,
            skills_generated=1,
            skills_registered=1
        )
    
    def get_capabilities(self):
        return [
            LearningCapability(
                name="本地文档学习",
                source_type="local_doc",
                description="从本地文档学习",
                supported_task_types=["documentation"]
            )
        ]


@pytest.fixture
def event_bus():
    """模拟事件总线"""
    bus = Mock()
    bus.publish_nowait = Mock()
    return bus


@pytest.fixture
def manager(event_bus):
    """管理器实例"""
    return LearningSourceManager(event_bus=event_bus)


@pytest.fixture
def web_source():
    return MockWebSource()


@pytest.fixture
def doc_source():
    return MockDocSource()


@pytest.fixture
def sample_task():
    return LearningTask(
        task_id="test_001",
        description="Test tutorial",
        learning_type="tutorial",
        target_name="TestGame"
    )


class TestLearningSourceManager:
    """学习源管理器测试"""
    
    def test_register_source(self, manager, web_source):
        """测试注册学习源"""
        manager.register(web_source)
        assert "web" in manager.source_types
        assert manager.source_count == 1
        assert manager.get_source("web") == web_source
    
    def test_register_source_with_default(self, manager, web_source):
        """测试注册并设为默认"""
        manager.register(web_source, set_as_default=True)
        assert manager._default_source_type == "web"
    
    def test_register_duplicate_overwrites(self, manager, web_source):
        """测试重复注册会覆盖"""
        manager.register(web_source)
        manager.register(web_source)  # 再次注册
        assert manager.source_count == 1
    
    def test_unregister_source(self, manager, web_source):
        """测试注销学习源"""
        manager.register(web_source)
        assert manager.unregister("web") is True
        assert "web" not in manager.source_types
        assert manager.get_source("web") is None
    
    def test_unregister_nonexistent(self, manager):
        """测试注销不存在的学习源"""
        assert manager.unregister("nonexistent") is False
    
    def test_unregister_default_clears(self, manager, web_source):
        """测试注销默认源会清空默认设置"""
        manager.register(web_source, set_as_default=True)
        manager.unregister("web")
        assert manager._default_source_type is None
    
    @pytest.mark.asyncio
    async def test_select_best_source_match(self, manager, web_source, sample_task):
        """测试选择匹配的学习源"""
        manager.register(web_source)
        source = await manager.select_best_source(sample_task)
        assert source is not None
        assert source.source_type == "web"
    
    @pytest.mark.asyncio
    async def test_select_best_source_no_match(self, manager, web_source):
        """测试无匹配的学习源"""
        manager.register(web_source)
        task = LearningTask(
            task_id="test_002",
            description="Unsupported",
            learning_type="video_tutorial",  # 不支持
            target_name="Test"
        )
        source = await manager.select_best_source(task)
        assert source is None
    
    @pytest.mark.asyncio
    async def test_select_best_source_multiple(self, manager, web_source, doc_source):
        """测试多个学习源选择"""
        manager.register(web_source)
        manager.register(doc_source)
        
        # 选择网页任务
        web_task = LearningTask(
            task_id="test_003",
            description="Web task",
            learning_type="tutorial",
            target_name="Game"
        )
        source = await manager.select_best_source(web_task)
        assert source.source_type == "web"
        
        # 选择文档任务
        doc_task = LearningTask(
            task_id="test_004",
            description="Doc task",
            learning_type="documentation",
            target_name="App"
        )
        source = await manager.select_best_source(doc_task)
        assert source.source_type == "local_doc"
    
    @pytest.mark.asyncio
    async def test_learn_auto_select(self, manager, web_source, sample_task):
        """测试自动选择学习源并学习"""
        manager.register(web_source)
        result = await manager.learn(sample_task)
        assert result.success is True
        assert result.source_type == "web"
    
    @pytest.mark.asyncio
    async def test_learn_no_source(self, manager, sample_task):
        """测试无学习源时学习失败"""
        result = await manager.learn(sample_task)
        assert result.success is False
        assert "No suitable" in result.errors[0]
    
    @pytest.mark.asyncio
    async def test_learn_with_specific_source(self, manager, web_source, sample_task):
        """测试使用指定学习源学习"""
        manager.register(web_source)
        result = await manager.learn_with_source(sample_task, "web")
        assert result.success is True
        assert result.source_type == "web"
    
    @pytest.mark.asyncio
    async def test_learn_with_nonexistent_source(self, manager, sample_task):
        """测试使用不存在的学习源"""
        result = await manager.learn_with_source(sample_task, "nonexistent")
        assert result.success is False
        assert "不存在" in result.errors[0]
    
    def test_list_capabilities(self, manager, web_source, doc_source):
        """测试列出所有能力"""
        manager.register(web_source)
        manager.register(doc_source)
        caps = manager.list_capabilities()
        assert len(caps) == 2
        assert any(cap.name == "网页教程学习" for cap in caps)
    
    def test_get_status(self, manager, web_source):
        """测试获取状态"""
        manager.register(web_source)
        status = manager.get_status()
        assert status["source_count"] == 1
        assert "web" in status["source_types"]
        assert "web" in status["sources"]
    
    def test_event_published_on_register(self, manager, event_bus, web_source):
        """测试注册时发布事件"""
        manager.register(web_source)
        assert event_bus.publish_nowait.called
        call_args = event_bus.publish_nowait.call_args
        assert call_args[0][0] == "learning.source.registered"
    
    def test_event_published_on_unregister(self, manager, event_bus, web_source):
        """测试注销时发布事件"""
        manager.register(web_source)
        event_bus.publish_nowait.reset_mock()
        manager.unregister("web")
        assert event_bus.publish_nowait.called
        call_args = event_bus.publish_nowait.call_args
        assert call_args[0][0] == "learning.source.unregistered"
