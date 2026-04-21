"""
独立测试异步工具 - 不依赖包结构
"""
import asyncio
from unittest.mock import Mock, AsyncMock
import sys
import os

# 直接导入模块文件
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# 直接加载 async_utils 模块
import importlib.util
spec = importlib.util.spec_from_file_location(
    "async_utils",
    os.path.join(os.path.dirname(__file__), '..', 'src', 'prome', 'core', 'async_utils.py')
)
async_utils = importlib.util.module_from_spec(spec)
spec.loader.exec_module(async_utils)


def test_async_llm_wrapper():
    """测试 AsyncLLMWrapper 基本功能"""
    mock_llm = Mock()
    mock_llm.generate = Mock(return_value="response")
    
    wrapper = async_utils.AsyncLLMWrapper(mock_llm)
    
    async def test():
        result = await wrapper.async_generate("prompt")
        assert result == "response"
        mock_llm.generate.assert_called_once_with("prompt")
    
    asyncio.run(test())
    print("✓ test_async_llm_wrapper passed")


def test_async_llm_wrapper_with_kwargs():
    """测试 AsyncLLMWrapper 带关键字参数"""
    mock_llm = Mock()
    mock_llm.generate = Mock(return_value="response")
    
    wrapper = async_utils.AsyncLLMWrapper(mock_llm)
    
    async def test():
        result = await wrapper.async_generate("prompt", temperature=0.7)
        assert result == "response"
        mock_llm.generate.assert_called_once_with("prompt", temperature=0.7)
    
    asyncio.run(test())
    print("✓ test_async_llm_wrapper_with_kwargs passed")


def test_make_async_compatible_already_async():
    """测试已经支持异步的 LLM"""
    mock_llm = Mock()
    mock_llm.async_generate = AsyncMock(return_value="async_response")
    
    result = async_utils.make_async_compatible(mock_llm)
    assert result is mock_llm
    print("✓ test_make_async_compatible_already_async passed")


def test_make_async_compatible_needs_wrapping():
    """测试需要包装的同步 LLM"""
    mock_llm = Mock(spec=['generate'])  # 使用 spec 限制属性
    mock_llm.generate = Mock(return_value="sync_response")
    
    result = async_utils.make_async_compatible(mock_llm)
    assert isinstance(result, async_utils.AsyncLLMWrapper)
    
    async def test():
        response = await result.async_generate("prompt")
        assert response == "sync_response"
    
    asyncio.run(test())
    print("✓ test_make_async_compatible_needs_wrapping passed")


def test_run_in_executor_basic():
    """测试基本的 run_in_executor 功能"""
    def sync_func(x, y):
        return x + y
    
    async def test():
        result = await async_utils.run_in_executor(sync_func, 10, 20)
        assert result == 30
    
    asyncio.run(test())
    print("✓ test_run_in_executor_basic passed")


def test_run_in_executor_with_kwargs():
    """测试带关键字参数的 run_in_executor"""
    def sync_func(a, b, c=5):
        return a + b + c
    
    async def test():
        result = await async_utils.run_in_executor(sync_func, 10, b=20, c=30)
        assert result == 60
    
    asyncio.run(test())
    print("✓ test_run_in_executor_with_kwargs passed")


def test_to_thread_basic():
    """测试基本的 to_thread 功能"""
    def sync_func(value):
        return value * 2
    
    async def test():
        result = await async_utils.to_thread(sync_func, 5)
        assert result == 10
    
    asyncio.run(test())
    print("✓ test_to_thread_basic passed")


def test_batch_async_generate():
    """测试批量异步生成"""
    mock_llm = Mock(spec=['generate'])
    mock_llm.generate = Mock(side_effect=["resp1", "resp2", "resp3"])
    
    async def test():
        prompts = ["prompt1", "prompt2", "prompt3"]
        results = await async_utils.batch_async_generate(mock_llm, prompts)
        assert results == ["resp1", "resp2", "resp3"]
        assert mock_llm.generate.call_count == 3
    
    asyncio.run(test())
    print("✓ test_batch_async_generate passed")


if __name__ == "__main__":
    print("Running async utils tests...\n")
    
    test_async_llm_wrapper()
    test_async_llm_wrapper_with_kwargs()
    test_make_async_compatible_already_async()
    test_make_async_compatible_needs_wrapping()
    test_run_in_executor_basic()
    test_run_in_executor_with_kwargs()
    test_to_thread_basic()
    test_batch_async_generate()
    
    print("\n✅ All tests passed!")
