"""
简单测试异步 LLM 调用功能
"""
import pytest
import asyncio
from unittest.mock import Mock, AsyncMock


def test_async_llm_wrapper():
    """测试 AsyncLLMWrapper 基本功能"""
    from prome.core.async_utils import AsyncLLMWrapper
    
    mock_llm = Mock()
    mock_llm.generate = Mock(return_value="response")
    
    wrapper = AsyncLLMWrapper(mock_llm)
    
    async def test():
        result = await wrapper.async_generate("prompt")
        assert result == "response"
        mock_llm.generate.assert_called_once_with("prompt")
    
    asyncio.run(test())


def test_async_llm_wrapper_with_kwargs():
    """测试 AsyncLLMWrapper 带关键字参数"""
    from prome.core.async_utils import AsyncLLMWrapper
    
    mock_llm = Mock()
    mock_llm.generate = Mock(return_value="response")
    
    wrapper = AsyncLLMWrapper(mock_llm)
    
    async def test():
        result = await wrapper.async_generate("prompt", temperature=0.7)
        assert result == "response"
        mock_llm.generate.assert_called_once_with("prompt", temperature=0.7)
    
    asyncio.run(test())


def test_make_async_compatible_already_async():
    """测试已经支持异步的 LLM"""
    from prome.core.async_utils import make_async_compatible
    
    mock_llm = Mock()
    mock_llm.async_generate = AsyncMock(return_value="async_response")
    
    result = make_async_compatible(mock_llm)
    assert result is mock_llm


def test_make_async_compatible_needs_wrapping():
    """测试需要包装的同步 LLM"""
    from prome.core.async_utils import make_async_compatible, AsyncLLMWrapper
    
    mock_llm = Mock()
    mock_llm.generate = Mock(return_value="sync_response")
    
    result = make_async_compatible(mock_llm)
    assert isinstance(result, AsyncLLMWrapper)
    
    async def test():
        response = await result.async_generate("prompt")
        assert response == "sync_response"
    
    asyncio.run(test())


def test_run_in_executor_basic():
    """测试基本的 run_in_executor 功能"""
    from prome.core.async_utils import run_in_executor
    
    def sync_func(x, y):
        return x + y
    
    async def test():
        result = await run_in_executor(sync_func, 10, 20)
        assert result == 30
    
    asyncio.run(test())


def test_run_in_executor_with_kwargs():
    """测试带关键字参数的 run_in_executor"""
    from prome.core.async_utils import run_in_executor
    
    def sync_func(a, b, c=5):
        return a + b + c
    
    async def test():
        result = await run_in_executor(sync_func, 10, b=20, c=30)
        assert result == 60
    
    asyncio.run(test())


def test_to_thread_basic():
    """测试基本的 to_thread 功能"""
    from prome.core.async_utils import to_thread
    
    def sync_func(value):
        return value * 2
    
    async def test():
        result = await to_thread(sync_func, 5)
        assert result == 10
    
    asyncio.run(test())


def test_batch_async_generate():
    """测试批量异步生成"""
    from prome.core.async_utils import batch_async_generate
    
    mock_llm = Mock()
    mock_llm.generate = Mock(side_effect=["resp1", "resp2", "resp3"])
    
    async def test():
        prompts = ["prompt1", "prompt2", "prompt3"]
        results = await batch_async_generate(mock_llm, prompts)
        assert results == ["resp1", "resp2", "resp3"]
        assert mock_llm.generate.call_count == 3
    
    asyncio.run(test())


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
