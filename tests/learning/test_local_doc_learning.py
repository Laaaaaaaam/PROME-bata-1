"""
本地文档学习源测试
"""
import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, AsyncMock
from src.prome.learning.types import LearningTask, LearningTaskType
from src.prome.learning.sources.local_doc_learning import LocalDocLearningSource


@pytest.fixture
def doc_source():
    """本地文档学习源实例"""
    return LocalDocLearningSource(llm_provider=None)


@pytest.fixture
def doc_source_with_llm():
    """带LLM的本地文档学习源实例"""
    llm = AsyncMock()
    llm.generate = AsyncMock(return_value="generated skill code")
    return LocalDocLearningSource(llm_provider=llm)


@pytest.fixture
def sample_doc_task():
    """示例文档学习任务"""
    return LearningTask(
        task_id="doc_test_001",
        description="Learn from documentation",
        learning_type=LearningTaskType.DOCUMENTATION.value,
        target_name="TestApp",
        local_path=""  # 将在测试中设置
    )


class TestLocalDocLearningSource:
    """本地文档学习源测试"""
    
    def test_source_type(self, doc_source):
        """测试source_type属性"""
        assert doc_source.source_type == "local_doc"
    
    @pytest.mark.asyncio
    async def test_can_handle_with_valid_md_file(self, doc_source, tmp_path):
        """测试能处理有效的Markdown文件"""
        md_file = tmp_path / "guide.md"
        md_file.write_text("# Test Guide\n\n1. Step 1\n2. Step 2")
        
        task = LearningTask(
            task_id="test_001",
            description="Test",
            learning_type=LearningTaskType.DOCUMENTATION.value,
            target_name="App",
            local_path=str(md_file)
        )
        result = await doc_source.can_handle(task)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_can_handle_with_valid_txt_file(self, doc_source, tmp_path):
        """测试能处理有效的文本文件"""
        txt_file = tmp_path / "guide.txt"
        txt_file.write_text("Step 1\nStep 2\nStep 3")
        
        task = LearningTask(
            task_id="test_002",
            description="Test",
            learning_type=LearningTaskType.DOCUMENTATION.value,
            target_name="App",
            local_path=str(txt_file)
        )
        result = await doc_source.can_handle(task)
        assert result is True
    
    @pytest.mark.asyncio
    async def test_can_handle_unsupported_type(self, doc_source, tmp_path):
        """测试不支持的任务类型"""
        md_file = tmp_path / "guide.md"
        md_file.write_text("# Guide")
        
        task = LearningTask(
            task_id="test_003",
            description="Test",
            learning_type="tutorial",  # 不支持tutorial
            target_name="App",
            local_path=str(md_file)
        )
        result = await doc_source.can_handle(task)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_can_handle_nonexistent_file(self, doc_source):
        """测试文件不存在"""
        task = LearningTask(
            task_id="test_004",
            description="Test",
            learning_type=LearningTaskType.DOCUMENTATION.value,
            target_name="App",
            local_path="/nonexistent/file.md"
        )
        result = await doc_source.can_handle(task)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_can_handle_unsupported_extension(self, doc_source, tmp_path):
        """测试不支持的文件扩展名"""
        pdf_file = tmp_path / "guide.pdf"
        pdf_file.write_text("PDF content")
        
        task = LearningTask(
            task_id="test_005",
            description="Test",
            learning_type=LearningTaskType.DOCUMENTATION.value,
            target_name="App",
            local_path=str(pdf_file)
        )
        result = await doc_source.can_handle(task)
        assert result is False
    
    @pytest.mark.asyncio
    async def test_learn_valid_markdown(self, doc_source, tmp_path):
        """测试学习有效的Markdown文件"""
        md_content = """# Game Guide

## Getting Started
- Install the game
- Create an account

## Basic Controls
- Press W to move forward
- Press S to move backward
- Press A to move left
- Press D to move right

## Advanced Tips
- Use combo attacks
- Save frequently
"""
        md_file = tmp_path / "guide.md"
        md_file.write_text(md_content)
        
        task = LearningTask(
            task_id="test_006",
            description="Learn guide",
            learning_type=LearningTaskType.DOCUMENTATION.value,
            target_name="TestGame",
            local_path=str(md_file)
        )
        
        result = await doc_source.learn(task)
        
        assert result.success is True
        assert result.source_type == "local_doc"
        assert result.target_name == "TestGame"
        assert len(result.knowledge_items) > 0
        assert result.metadata["file_path"] == str(md_file)
        assert result.metadata["word_count"] > 0
    
    @pytest.mark.asyncio
    async def test_learn_empty_document(self, doc_source, tmp_path):
        """测试学习空文档"""
        empty_file = tmp_path / "empty.md"
        empty_file.write_text("")
        
        task = LearningTask(
            task_id="test_007",
            description="Learn empty doc",
            learning_type=LearningTaskType.DOCUMENTATION.value,
            target_name="App",
            local_path=str(empty_file)
        )
        
        result = await doc_source.learn(task)
        
        assert result.success is False
        assert "为空" in result.errors[0]
    
    @pytest.mark.asyncio
    async def test_learn_nonexistent_file(self, doc_source):
        """测试学习不存在的文件"""
        task = LearningTask(
            task_id="test_008",
            description="Learn",
            learning_type=LearningTaskType.DOCUMENTATION.value,
            target_name="App",
            local_path="/nonexistent/file.md"
        )
        
        result = await doc_source.learn(task)
        
        assert result.success is False
        assert "不存在" in result.errors[0]
    
    @pytest.mark.asyncio
    async def test_learn_without_local_path(self, doc_source):
        """测试没有本地路径"""
        task = LearningTask(
            task_id="test_009",
            description="Learn",
            learning_type=LearningTaskType.DOCUMENTATION.value,
            target_name="App"
        )
        
        result = await doc_source.learn(task)
        
        assert result.success is False
        assert "local_path" in result.errors[0]
    
    def test_get_capabilities(self, doc_source):
        """测试获取能力列表"""
        caps = doc_source.get_capabilities()
        assert len(caps) == 1
        assert caps[0].name == "本地文档学习"
        assert caps[0].source_type == "local_doc"
        assert "markdown" in caps[0].supported_formats
        assert "text" in caps[0].supported_formats
    
    def test_parse_document_with_headings(self, doc_source):
        """测试解析带标题的文档"""
        content = """# Chapter 1
- Step 1.1
- Step 1.2

# Chapter 2
- Step 2.1
- Step 2.2
"""
        import asyncio
        knowledge = asyncio.get_event_loop().run_until_complete(
            doc_source._parse_document(content)
        )
        
        assert len(knowledge) == 2
        assert knowledge[0]["title"] == "Chapter 1"
        assert len(knowledge[0]["steps"]) == 2
        assert knowledge[1]["title"] == "Chapter 2"
        assert len(knowledge[1]["steps"]) == 2
    
    def test_parse_document_without_headings(self, doc_source):
        """测试解析没有标题的文档"""
        content = "Just some plain text\nNo headings here"
        import asyncio
        knowledge = asyncio.get_event_loop().run_until_complete(
            doc_source._parse_document(content)
        )
        
        assert len(knowledge) == 1
        assert knowledge[0]["title"] == "完整文档"
        assert "type" in knowledge[0] and knowledge[0]["type"] == "raw"
