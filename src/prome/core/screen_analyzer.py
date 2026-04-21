"""
屏幕分析服务
负责使用LLM进行屏幕视觉分析
"""

import logging
from typing import Any, Dict, Optional

import numpy as np

logger = logging.getLogger(__name__)


class ScreenAnalyzer:
    """
    屏幕分析服务

    封装 LLM 视觉分析逻辑，可独立使用或与其他感知组件配合。
    """

    def __init__(self, llm_provider: Optional[Any] = None):
        self._llm_provider = llm_provider

    @property
    def is_available(self) -> bool:
        """检查 LLM 分析是否可用"""
        return self._llm_provider is not None

    def set_llm_provider(self, llm_provider: Any) -> None:
        """设置 LLM Provider"""
        self._llm_provider = llm_provider

    async def analyze(
        self,
        image: Optional[np.ndarray] = None,
        context: Optional[str] = None,
        capture_func: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """
        使用 LLM 视觉模型分析图像

        Args:
            image: 要分析的图像（如果为 None 且提供了 capture_func 则先截屏）
            context: 任务上下文
            capture_func: 可选的屏幕捕获函数

        Returns:
            分析结果字典
        """
        if self._llm_provider is None:
            return {"success": False, "error": "LLM Provider 未初始化"}

        if image is None and capture_func is not None:
            try:
                image = capture_func()
            except Exception as e:
                return {"success": False, "error": f"屏幕捕获失败: {e}"}

        if image is None:
            return {"success": False, "error": "无图像可分析"}

        try:
            result = await self._llm_provider.analyze_screen(image, context or "")
            return {"success": True, "data": result}
        except Exception as e:
            logger.error(f"ScreenAnalyzer: LLM 分析失败: {e}")
            return {"success": False, "error": str(e)}

    def analyze_sync(
        self,
        image: np.ndarray,
        context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        同步版本的 LLM 屏幕分析

        Args:
            image: 要分析的图像
            context: 任务上下文

        Returns:
            分析结果字典
        """
        if self._llm_provider is None:
            return {"success": False, "error": "LLM Provider 未初始化"}

        try:
            if hasattr(self._llm_provider, 'analyze_screen_sync'):
                result = self._llm_provider.analyze_screen_sync(image, context or "")
            elif hasattr(self._llm_provider, 'analyze_screen'):
                import asyncio
                loop = asyncio.get_event_loop()
                result = loop.run_until_complete(
                    self._llm_provider.analyze_screen(image, context or "")
                )
            else:
                return {"success": False, "error": "LLM Provider 不支持 analyze_screen 方法"}
            return {"success": True, "data": result}
        except Exception as e:
            logger.error(f"ScreenAnalyzer: LLM 分析失败: {e}")
            return {"success": False, "error": str(e)}
