import asyncio
import hashlib
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional, Any

import numpy as np

from .types import FrameResult
from .capture import ScreenCapture
from .detector import YOLODetector
from .ocr import PaddleOCREngine
from .extractor import ElementExtractor
from .state_builder import compute_state_id
from .fallback import FallbackProcessor


logging.getLogger("ppocr").setLevel(logging.ERROR)
logging.getLogger("paddle").setLevel(logging.ERROR)


class PerceptionPipeline:
    _lock = threading.Lock()
    _instance: Optional["PerceptionPipeline"] = None

    def __new__(cls):
        with cls._lock:
            if not cls._instance:
                cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_init") and self._init:
            return
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.detector: Optional[YOLODetector] = None
        self.ocr: Optional[PaddleOCREngine] = None
        self.capture: Optional[ScreenCapture] = None
        self.fallback_mode: bool = False
        self._init: bool = True
        self.env: List[str] = []
        self.last_hash: Optional[str] = None
        self.last_state: Optional[str] = None
        self.extractor = ElementExtractor()
        self.fallback_processor: Optional[FallbackProcessor] = None

    def set_env(self, env: List[str]) -> None:
        self.env = env

    async def warmup(self) -> None:
        try:
            loop = asyncio.get_event_loop()
            
            self.fallback_processor = FallbackProcessor()
            
            self.capture = await loop.run_in_executor(
                self.executor, ScreenCapture
            )
            
            self.detector = await loop.run_in_executor(
                self.executor, YOLODetector, "yolov8n.pt"
            )
            
            self.ocr = await loop.run_in_executor(
                self.executor, PaddleOCREngine
            )
            
            dummy = np.zeros((100, 100, 3), dtype=np.uint8)
            await loop.run_in_executor(self.executor, self.detector.detect, dummy)
            await loop.run_in_executor(self.executor, self.ocr.recognize, dummy)
            
            logging.info("PerceptionPipeline warmup completed")
            
        except Exception as e:
            logging.warning(f"warmup降级: {e}")
            self.fallback_mode = True
            if self.fallback_processor is None:
                self.fallback_processor = FallbackProcessor()

    async def process(self, region: Optional[dict] = None) -> FrameResult:
        if not self.env:
            raise RuntimeError("未set_env")
        
        start = time.perf_counter()
        
        img = await self._capture(region)
        h = hashlib.md5(img.tobytes()).hexdigest()
        
        if h == self.last_hash:
            return FrameResult(
                elements=[],
                state_id=self.last_state or "",
                latency_ms=0,
                used_cache=True,
            )
        
        self.last_hash = h
        
        if self.fallback_mode:
            elements = await self._fallback(img)
        else:
            elements = await self._process_normal(img)
        
        state_id = compute_state_id(elements, self.env)
        self.last_state = state_id
        
        latency_ms = (time.perf_counter() - start) * 1000
        
        return FrameResult(
            elements=elements,
            state_id=state_id,
            latency_ms=latency_ms,
        )

    async def _capture(self, region: Optional[dict]) -> np.ndarray:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor, self.capture.grab, region
        )

    async def _process_normal(self, img: np.ndarray) -> List[Any]:
        loop = asyncio.get_event_loop()
        
        boxes = await loop.run_in_executor(
            self.executor, self.detector.detect, img
        )
        
        crops = self._extract_crops(img, boxes)
        
        texts = await loop.run_in_executor(
            self.executor, self.ocr.recognize_batch, crops
        )
        
        return self.extractor.merge(boxes, texts)

    def _extract_crops(
        self, img: np.ndarray, boxes: List[tuple]
    ) -> List[np.ndarray]:
        crops = []
        for b in boxes:
            x1, y1, x2, y2 = b
            crop = img[y1:y2, x1:x2]
            crops.append(crop)
        return crops

    async def _fallback(self, img: np.ndarray) -> List[Any]:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor, self.fallback_processor.process, img
        )

    @classmethod
    def reset_instance(cls):
        with cls._lock:
            if cls._instance:
                try:
                    cls._instance.executor.shutdown(wait=False)
                except Exception:
                    pass
                cls._instance = None


def reset_pipeline():
    PerceptionPipeline.reset_instance()
