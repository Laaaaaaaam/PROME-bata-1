"""
异步工具函数 - 为同步 LLM 调用提供异步包装器
"""
import asyncio
import sys
from typing import Any, Callable, TypeVar
import logging

# Python 3.9 不支持 ParamSpec，使用简单版本
try:
    from typing import ParamSpec, Callable
    P = ParamSpec('P')
    R = TypeVar('R')
    HAS_PARAMSPEC = True
except ImportError:
    # Python 3.9 回退方案
    P = None
    R = TypeVar('R')
    HAS_PARAMSPEC = False

logger = logging.getLogger(__name__)


def _supports_native_async() -> bool:
    """检查当前 Python 版本是否支持 asyncio.to_thread"""
    return sys.version_info >= (3, 9)


async def run_in_executor(func: Callable, *args, **kwargs) -> R:
    """
    在事件循环的默认执行器中运行同步函数
    
    这是 asyncio.to_thread 的通用版本，适用于 Python 3.9+
    对于更早版本，使用 loop.run_in_executor
    
    Args:
        func: 要执行的同步函数
        *args: 传递给函数的位置参数
        **kwargs: 传递给函数的关键字参数
    
    Returns:
        函数的返回值
    
    Example:
        async def async_call_llm():
            result = await run_in_executor(llm.generate, "prompt")
            return result
    """
    loop = asyncio.get_event_loop()
    
    if kwargs:
        # 如果有关键字参数，使用 lambda 包装
        return await loop.run_in_executor(
            None,
            lambda: func(*args, **kwargs)
        )
    else:
        # 没有关键字参数，直接传递
        return await loop.run_in_executor(None, func, *args)


async def to_thread(func: Callable, *args, **kwargs) -> R:
    """
    asyncio.to_thread 的兼容实现
    
    在单独的线程中运行同步函数，避免阻塞事件循环
    
    Args:
        func: 要执行的同步函数
        *args: 传递给函数的位置参数
        **kwargs: 传递给函数的关键字参数
    
    Returns:
        函数的返回值
    
    Example:
        # 对于有 async_generate 方法的 LLM
        if hasattr(llm, 'async_generate'):
            result = await llm.async_generate(prompt)
        else:
            # 使用 to_thread 包装同步调用
            result = await to_thread(llm.generate, prompt)
    """
    if _supports_native_async() and not kwargs:
        # Python 3.9+ 且无 kwargs，使用原生 asyncio.to_thread
        return await asyncio.to_thread(func, *args)
    else:
        # 使用 run_in_executor
        return await run_in_executor(func, *args, **kwargs)


class AsyncLLMWrapper:
    """
    为同步 LLM 提供者提供异步包装
    
    当 LLM 提供者没有原生的 async_generate 方法时，
    可以使用此包装器提供异步支持
    
    Example:
        # 包装同步 LLM 提供者
        sync_llm = LLMProvider()
        async_llm = AsyncLLMWrapper(sync_llm)
        
        # 现在可以使用异步调用
        result = await async_llm.async_generate("prompt")
    """
    
    def __init__(self, sync_llm: Any):
        """
        初始化异步包装器
        
        Args:
            sync_llm: 同步 LLM 提供者实例
        """
        self._sync_llm = sync_llm
        self._check_generate_method()
    
    def _check_generate_method(self):
        """检查被包装的 LLM 是否有 generate 方法"""
        if not hasattr(self._sync_llm, 'generate'):
            raise AttributeError(
                "Wrapped LLM must have a 'generate' method. "
                "Found methods: " + str([m for m in dir(self._sync_llm) if not m.startswith('_')])
            )
    
    async def async_generate(self, *args: Any, **kwargs: Any) -> Any:
        """
        异步版本的 generate 方法
        
        使用 to_thread 在单独线程中执行同步 LLM 调用
        
        Args:
            *args: 传递给 generate 的位置参数
            **kwargs: 传递给 generate 的关键字参数
        
        Returns:
            LLM 生成的文本
        """
        return await to_thread(
            self._sync_llm.generate,
            *args,
            **kwargs
        )
    
    def __getattr__(self, name: str) -> Any:
        """代理其他属性到被包装的 LLM"""
        return getattr(self._sync_llm, name)
    
    def __repr__(self) -> str:
        return f"AsyncLLMWrapper({self._sync_llm.__class__.__name__})"


def make_async_compatible(llm_provider: Any) -> Any:
    """
    确保 LLM 提供者支持异步调用
    
    如果 LLM 提供者已经有 async_generate 方法，直接返回
    否则，使用 AsyncLLMWrapper 包装
    
    Args:
        llm_provider: LLM 提供者实例
    
    Returns:
        支持异步调用的 LLM 提供者
    
    Example:
        llm = LLMProvider()  # 只有同步方法
        llm = make_async_compatible(llm)  # 现在支持异步调用
        result = await llm.async_generate("prompt")
    """
    if hasattr(llm_provider, 'async_generate'):
        return llm_provider
    
    logger.info(
        f"LLM provider {llm_provider.__class__.__name__} does not have "
        "async_generate method, wrapping with AsyncLLMWrapper"
    )
    return AsyncLLMWrapper(llm_provider)


async def batch_async_generate(
    llm_provider: Any,
    prompts: list[str],
    **kwargs: Any
) -> list[Any]:
    """
    批量异步生成 - 并发执行多个 LLM 调用
    
    Args:
        llm_provider: LLM 提供者（必须有 async_generate 或被包装）
        prompts: 提示词列表
        **kwargs: 传递给 generate 的其他参数
    
    Returns:
        生成结果列表
    
    Example:
        prompts = ["prompt1", "prompt2", "prompt3"]
        results = await batch_async_generate(llm, prompts)
    """
    # 确保 LLM 支持异步
    async_llm = make_async_compatible(llm_provider)
    
    # 并发执行所有生成任务
    tasks = [
        async_llm.async_generate(prompt, **kwargs)
        for prompt in prompts
    ]
    
    return await asyncio.gather(*tasks)
