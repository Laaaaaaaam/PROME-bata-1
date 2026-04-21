"""
学习编排器集成测试
"""
import pytest
from unittest.mock import Mock, AsyncMock
from src.prome.learning.orchestrator import LearningOrchestrator
from src.prome.learning.types import LearningTask, LearningTaskType
from src.prome.learning.sources.base import LearningSource
from src.prome.learning.sources.local_doc_learning import LocalDocLearningSource


class MockWebSourceForIntegration(LearningSource):
    """用于集成测试的模拟网页学习源"""
    
    @property
    def source_type(self) -> str:
        return "web"
    
    async def can_handle(self, task) -> bool:
        return task.learning_type in ["tutorial", "guide"]
    
    async def learn(self, task) -> dict:
        from src.prome.learning.types import LearningResult
        return LearningResult(
            success=True,
            source_type="web",
            target_name=task.target_name,
            skills_generated=2,
            skills_registered=1
        )
    
    def get_capabilities(self):
        from src.prome.learning.types import LearningCapability
        return [
            LearningCapability(
                name="网页学习",
                source_type="web",
                description="从网页学习",
                supported_task_types=["tutorial", "guide"]
            )
        ]


class MockDocSourceForIntegration(LearningSource):
    """用于集成测试的模拟文档学习源"""
    
    @property
    def source_type(self) -> str:
        return "local_doc"
    
    async def can_handle(self, task) -> bool:
        return task.learning_type == "documentation"
    
    async def learn(self, task) -> dict:
        from src.prome.learning.types import LearningResult
        return LearningResult(
            success=True,
            source_type="local_doc",
            target_name=task.target_name,
            skills_generated=1,
            skills_registered=1
        )
    
    def get_capabilities(self):
        from src.prome.learning.types import LearningCapability
        return [
            LearningCapability(
                name="文档学习",
                source_type="local_doc",
                description="从文档学习",
                supported_task_types=["documentation"]
            )
        ]


@pytest.fixture
def mock_event_bus():
    """模拟事件总线"""
    bus = Mock()
    bus.publish_nowait = Mock()
    return bus


@pytest.fixture
def orchestrator(mock_event_bus):
    """创建编排器实例（不注册默认源）"""
    orch = LearningOrchestrator(
        actor=None,
        perception=None,
        llm_provider=None
    )
    # 清空默认注册的源
    for source_type in orch.source_manager.source_types:
        orch.source_manager.unregister(source_type)
    return orch


class TestLearningOrchestratorIntegration:
    """学习编排器集成测试"""
    
    @pytest.mark.asyncio
    async def test_register_multiple_sources(self, orchestrator):
        """测试注册多个学习源"""
        web_source = MockWebSourceForIntegration()
        doc_source = MockDocSourceForIntegration()
        
        orchestrator.register_learning_source(web_source)
        orchestrator.register_learning_source(doc_source)
        
        assert orchestrator.source_manager.source_count == 2
        assert "web" in orchestrator.source_manager.source_types
        assert "local_doc" in orchestrator.source_manager.source_types
    
    @pytest.mark.asyncio
    async def test_unregister_source(self, orchestrator):
        """测试注销学习源"""
        web_source = MockWebSourceForIntegration()
        orchestrator.register_learning_source(web_source)
        
        result = orchestrator.unregister_learning_source("web")
        assert result is True
        assert orchestrator.source_manager.source_count == 0
    
    @pytest.mark.asyncio
    async def test_learn_from_task_selects_web_source(self, orchestrator):
        """测试从任务触发学习（选择网页学习源）"""
        web_source = MockWebSourceForIntegration()
        orchestrator.register_learning_source(web_source, set_as_default=True)
        
        result = await orchestrator.learn_from_task(
            game_name="TestGame",
            learning_type="tutorial"
        )
        
        assert result["success"] is True
        assert result["source_type"] == "web"
        assert result["game_name"] == "TestGame"
    
    @pytest.mark.asyncio
    async def test_learn_from_task_selects_doc_source(self, orchestrator):
        """测试从任务触发学习（选择文档学习源）"""
        doc_source = MockDocSourceForIntegration()
        orchestrator.register_learning_source(doc_source)
        
        result = await orchestrator.learn_from_task(
            game_name="TestApp",
            learning_type="documentation"
        )
        
        assert result["success"] is True
        assert result["source_type"] == "local_doc"
        assert result["game_name"] == "TestApp"
    
    @pytest.mark.asyncio
    async def test_learn_from_task_no_matching_source(self, orchestrator):
        """测试没有匹配的学习源"""
        web_source = MockWebSourceForIntegration()
        orchestrator.register_learning_source(web_source)
        
        result = await orchestrator.learn_from_task(
            game_name="TestGame",
            learning_type="video_tutorial"  # 不匹配
        )
        
        assert result["success"] is False
        assert "No suitable" in str(result.get("errors", []))
    
    @pytest.mark.asyncio
    async def test_get_status(self, orchestrator):
        """测试获取编排器状态"""
        web_source = MockWebSourceForIntegration()
        doc_source = MockDocSourceForIntegration()
        orchestrator.register_learning_source(web_source)
        orchestrator.register_learning_source(doc_source)
        
        status = orchestrator.get_status()
        
        assert status["source_count"] == 2
        assert len(status["capabilities"]) == 2
        assert "web" in [c["source_type"] for c in status["capabilities"]]
        assert "local_doc" in [c["source_type"] for c in status["capabilities"]]
    
    @pytest.mark.asyncio
    async def test_source_selection_prefer_specific(self, orchestrator):
        """测试多个学习源时的选择逻辑"""
        # 注册两个源
        web_source = MockWebSourceForIntegration()
        doc_source = MockDocSourceForIntegration()
        orchestrator.register_learning_source(web_source)
        orchestrator.register_learning_source(doc_source)
        
        # tutorial任务应该选择web源
        result = await orchestrator.learn_from_task(
            game_name="Game",
            learning_type="tutorial"
        )
        assert result["source_type"] == "web"
        
        # documentation任务应该选择doc源
        result = await orchestrator.learn_from_task(
            game_name="App",
            learning_type="documentation"
        )
        assert result["source_type"] == "local_doc"
    
    @pytest.mark.asyncio
    async def test_learn_from_web_compatibility(self, orchestrator):
        """测试learn_from_web兼容接口"""
        web_source = MockWebSourceForIntegration()
        orchestrator.register_learning_source(web_source, set_as_default=True)
        
        result = await orchestrator.learn_from_web("TestGame")
        
        assert result["success"] is True
        assert result["source_type"] == "web"
        assert result["game_name"] == "TestGame"
