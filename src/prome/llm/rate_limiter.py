import asyncio
import logging
import time
from typing import Any, Optional

logger = logging.getLogger(__name__)


class RateLimitedProvider:
    """
    限流LLM Provider包装器
    
    组合Semaphore并发限制 + 令牌桶速率限制，
    包装任意LLM Provider实例，透明代理所有方法调用。
    
    用法:
        base_provider = LLMProvider()
        provider = RateLimitedProvider(base_provider, concurrency=4, rpm=60)
        result = await provider.async_generate(prompt)
    """

    def __init__(self, inner: Any, concurrency: int = 4, rpm: int = 60):
        self._inner = inner
        self._sem = asyncio.Semaphore(concurrency)
        self._rpm = rpm
        self._min_interval = 60.0 / rpm if rpm > 0 else 0.0
        self._last_call_time: float = 0.0
        self._lock = asyncio.Lock()

    def _get_attr(self, name: str) -> Any:
        return getattr(self._inner, name)

    def __getattr__(self, name: str) -> Any:
        if name.startswith('_'):
            raise AttributeError(name)
        attr = getattr(self._inner, name)
        if asyncio.iscoroutinefunction(attr):
            async def _wrapped(*args, **kwargs):
                async with self._sem:
                    await self._rate_limit()
                    return await attr(*args, **kwargs)
            return _wrapped
        return attr

    async def _rate_limit(self) -> None:
        if self._min_interval <= 0:
            return
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_call_time
            if elapsed < self._min_interval:
                await asyncio.sleep(self._min_interval - elapsed)
            self._last_call_time = time.monotonic()

    async def async_generate(self, *args, **kwargs) -> Any:
        async with self._sem:
            await self._rate_limit()
            return await self._inner.async_generate(*args, **kwargs)

    async def async_generate_thinking(self, *args, **kwargs) -> Any:
        async with self._sem:
            await self._rate_limit()
            return await self._inner.async_generate_thinking(*args, **kwargs)

    async def async_generate_code(self, *args, **kwargs) -> Any:
        async with self._sem:
            await self._rate_limit()
            return await self._inner.async_generate_code(*args, **kwargs)

    async def async_generate_with_usage(self, *args, **kwargs) -> Any:
        async with self._sem:
            await self._rate_limit()
            return await self._inner.async_generate_with_usage(*args, **kwargs)

    def generate(self, *args, **kwargs) -> Any:
        return self._inner.generate(*args, **kwargs)

    def chat(self, *args, **kwargs) -> Any:
        return self._inner.chat(*args, **kwargs)

    @property
    def model(self) -> str:
        return self._inner.model

    @property
    def api_key(self) -> str:
        return self._inner.api_key

    @property
    def base_url(self) -> str:
        return self._inner.base_url
