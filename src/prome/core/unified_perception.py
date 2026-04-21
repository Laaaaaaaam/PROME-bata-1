import logging
import time
from enum import Enum
from typing import Any, Dict, List, Optional

import numpy as np

from ..perception.pipeline import PerceptionPipeline, reset_pipeline
from ..perception.types import FrameResult
from .capture_service import CaptureService
from .screen_analyzer import ScreenAnalyzer

logger = logging.getLogger(__name__)


class PerceptionMode(str, Enum):
    YOLO_OCR = "yolo_ocr"
    LLM = "llm"
    HYBRID = "hybrid"
    FALLBACK = "fallback"


class PerceptionResult:
    __slots__ = ("elements", "state_id", "latency_ms", "used_cache", "mode", "image", "metadata")

    def __init__(
        self,
        elements: List[Any] = None,
        state_id: str = "",
        latency_ms: float = 0.0,
        used_cache: bool = False,
        mode: str = "",
        image: Optional[np.ndarray] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.elements = elements or []
        self.state_id = state_id
        self.latency_ms = latency_ms
        self.used_cache = used_cache
        self.mode = mode
        self.image = image
        self.metadata = metadata or {}

    def to_frame_result(self) -> FrameResult:
        return FrameResult(
            elements=self.elements,
            state_id=self.state_id,
            latency_ms=self.latency_ms,
            used_cache=self.used_cache,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "state_id": self.state_id,
            "latency_ms": self.latency_ms,
            "used_cache": self.used_cache,
            "mode": self.mode,
            "element_count": len(self.elements),
            "metadata": self.metadata,
        }

    def has_elements(self) -> bool:
        """检查是否有元素"""
        return bool(self.elements)

    def get_first_element_position(self) -> Optional[Any]:
        """获取第一个元素的位置，避免外部链式访问elements[0].position"""
        if not self.elements:
            return None
        first_element = self.elements[0]
        if hasattr(first_element, 'position'):
            pos = first_element.position
            if isinstance(pos, (tuple, list)) and len(pos) >= 2:
                return pos
        return None


class UnifiedPerceptionSystem:
    """
    统一感知系统

    合并 PerceptionPipeline (YOLO+OCR) 和 AgentApp Vision (LLM分析)，
    提供统一的感知接口，支持多种感知模式。

    内部组件：
    - CaptureService: 屏幕捕获
    - ScreenAnalyzer: LLM视觉分析
    - PerceptionPipeline: YOLO+OCR 感知
    """

    def __init__(
        self,
        mode: PerceptionMode = PerceptionMode.YOLO_OCR,
        llm_provider: Optional[Any] = None,
    ):
        self._mode = mode
        self._pipeline: Optional[PerceptionPipeline] = None
        self._capture_svc = CaptureService()
        self._analyzer = ScreenAnalyzer(llm_provider)
        self._env: List[str] = []
        self._warmed_up = False

    @property
    def mode(self) -> PerceptionMode:
        return self._mode

    def set_mode(self, mode: PerceptionMode) -> None:
        self._mode = mode
        logger.info(f"感知模式切换为: {mode.value}")

    def set_env(self, env: List[str]) -> None:
        self._env = env
        if self._pipeline:
            self._pipeline.set_env(env)

    async def warmup(self) -> None:
        """初始化并预热感知组件"""
        if self._warmed_up:
            return

        try:
            self._pipeline = PerceptionPipeline()
            self._pipeline.set_env(self._env)
            await self._pipeline.warmup()
            logger.info("PerceptionPipeline 预热完成")
        except Exception as e:
            logger.warning(f"PerceptionPipeline 预热失败: {e}，将使用降级模式")
            self._pipeline = None

        self._capture_svc.warmup()

        self._warmed_up = True

    async def perceive(self, region: Optional[Dict[str, int]] = None) -> PerceptionResult:
        """
        统一感知入口

        根据当前模式选择感知策略：
        - YOLO_OCR: 使用 PerceptionPipeline (YOLO + OCR)
        - LLM: 使用 LLM 视觉分析
        - HYBRID: 先 YOLO+OCR，再用 LLM 补充分析
        - FALLBACK: 仅 OCR 降级
        """
        start = time.perf_counter()

        if self._mode == PerceptionMode.YOLO_OCR:
            result = await self._perceive_yolo_ocr(region)
        elif self._mode == PerceptionMode.LLM:
            result = await self._perceive_llm(region)
        elif self._mode == PerceptionMode.HYBRID:
            result = await self._perceive_hybrid(region)
        elif self._mode == PerceptionMode.FALLBACK:
            result = await self._perceive_fallback(region)
        else:
            result = await self._perceive_yolo_ocr(region)

        result.latency_ms = (time.perf_counter() - start) * 1000
        result.mode = self._mode.value
        return result

    def _get_capture(self):
        """获取屏幕捕获器（兼容方法）"""
        return self._capture_svc

    def capture(self, region: Optional[Dict[str, int]] = None) -> Optional[np.ndarray]:
        """
        统一屏幕捕获

        委托给 CaptureService 执行。
        """
        return self._capture_svc.capture(region)

    async def analyze(
        self,
        image: Optional[np.ndarray] = None,
        context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        使用 LLM 视觉模型分析图像

        委托给 ScreenAnalyzer 执行。

        Args:
            image: 要分析的图像（如果为None则先截屏）
            context: 任务上下文

        Returns:
            分析结果字典
        """
        return await self._analyzer.analyze(
            image,
            context,
            capture_func=self.capture,
        )

    async def _perceive_yolo_ocr(self, region: Optional[Dict[str, int]]) -> PerceptionResult:
        """YOLO + OCR 感知模式"""
        if self._pipeline is None:
            return PerceptionResult(mode=PerceptionMode.YOLO_OCR.value)

        try:
            frame_result = await self._pipeline.process(region)
            return PerceptionResult(
                elements=frame_result.elements,
                state_id=frame_result.state_id,
                latency_ms=frame_result.latency_ms,
                used_cache=frame_result.used_cache,
                mode=PerceptionMode.YOLO_OCR.value,
            )
        except Exception as e:
            logger.error(f"YOLO+OCR 感知失败: {e}")
            return PerceptionResult(mode=PerceptionMode.YOLO_OCR.value, metadata={"error": str(e)})

    async def _perceive_llm(self, region: Optional[Dict[str, int]]) -> PerceptionResult:
        """LLM 视觉分析模式"""
        image = self.capture(region)
        if image is None:
            return PerceptionResult(mode=PerceptionMode.LLM.value)

        analysis = await self.analyze(image)
        return PerceptionResult(
            mode=PerceptionMode.LLM.value,
            image=image,
            metadata={"analysis": analysis},
        )

    async def _perceive_hybrid(self, region: Optional[Dict[str, int]]) -> PerceptionResult:
        """混合模式：先 YOLO+OCR，再用 LLM 补充"""
        yolo_result = await self._perceive_yolo_ocr(region)

        if self._analyzer.is_available:
            image = self.capture(region)
            if image is not None:
                llm_analysis = await self.analyze(image)
                yolo_result.metadata["llm_analysis"] = llm_analysis

        yolo_result.mode = PerceptionMode.HYBRID.value
        return yolo_result

    async def _perceive_fallback(self, region: Optional[Dict[str, int]]) -> PerceptionResult:
        """降级模式：仅 OCR"""
        if self._pipeline and self._pipeline.fallback_mode:
            frame_result = await self._pipeline.process(region)
            return PerceptionResult(
                elements=frame_result.elements,
                state_id=frame_result.state_id,
                latency_ms=frame_result.latency_ms,
                mode=PerceptionMode.FALLBACK.value,
            )

        try:
            fallback_processor = self._pipeline.fallback_processor if self._pipeline else None
            if fallback_processor is None:
                from ..perception.fallback import FallbackProcessor
                fallback_processor = FallbackProcessor()

            image = self.capture(region)
            if image is None:
                return PerceptionResult(mode=PerceptionMode.FALLBACK.value)

            import asyncio
            loop = asyncio.get_event_loop()
            elements = await loop.run_in_executor(None, fallback_processor.process, image)

            return PerceptionResult(
                elements=elements,
                mode=PerceptionMode.FALLBACK.value,
            )
        except Exception as e:
            logger.error(f"降级感知失败: {e}")
            return PerceptionResult(mode=PerceptionMode.FALLBACK.value, metadata={"error": str(e)})

    @classmethod
    def reset(cls) -> None:
        reset_pipeline()
