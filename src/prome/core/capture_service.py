"""
屏幕捕获服务
负责屏幕捕获的组件生命周期管理
"""

import logging
from typing import Any, Dict, Optional

import numpy as np

logger = logging.getLogger(__name__)


class CaptureService:
    """
    屏幕捕获服务

    封装 ScreenCapture 的初始化和屏幕抓取逻辑，
    可独立使用或与其他感知组件配合。
    """

    def __init__(self):
        self._capture: Optional[Any] = None
        self._warmed_up: bool = False

    def warmup(self) -> None:
        """初始化并预热屏幕捕获组件"""
        if self._warmed_up:
            return

        try:
            from ..perception.capture import ScreenCapture
            self._capture = ScreenCapture()
            self._warmed_up = True
            logger.info("CaptureService: ScreenCapture 初始化完成")
        except Exception as e:
            logger.warning(f"CaptureService: ScreenCapture 初始化失败: {e}")
            self._capture = None

    @property
    def is_available(self) -> bool:
        """检查屏幕捕获是否可用"""
        return self._capture is not None

    def capture(self, region: Optional[Dict[str, int]] = None) -> Optional[np.ndarray]:
        """
        执行屏幕捕获

        Args:
            region: 可选的区域字典，格式为 {"x": int, "y": int, "width": int, "height": int}

        Returns:
            捕获的图像数组，失败时返回 None
        """
        if self._capture is None:
            self.warmup()

        if self._capture is not None:
            try:
                return self._capture.grab(region)
            except Exception as e:
                logger.warning(f"CaptureService: 屏幕抓取失败: {e}")

        return None

    def release(self) -> None:
        """释放屏幕捕获资源"""
        self._capture = None
        self._warmed_up = False
        logger.info("CaptureService: 资源已释放")
