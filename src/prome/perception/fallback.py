from typing import List, Any

import logging
import numpy as np

logger = logging.getLogger(__name__)

from ..world_state import Element, ElementType


class FallbackProcessor:
    def __init__(self):
        self.ocr = None
        self._init_ocr()

    def _init_ocr(self) -> None:
        try:
            from rapidocr_onnxruntime import RapidOCR
            self.ocr = RapidOCR()
            logger.info("FallbackProcessor: RapidOCR initialized")
        except ImportError:
            logger.warning("FallbackProcessor: rapidocr-onnxruntime not available")

    def process(self, img: np.ndarray) -> List[Element]:
        if self.ocr is None:
            return []
        
        if img.size < 100:
            return []
        
        try:
            result, _ = self.ocr(img)
            
            if not result:
                return []
            
            elements = []
            for item in result:
                box = item[0]
                text = item[1]
                
                if box and len(box) >= 4:
                    x1 = int(box[0][0])
                    y1 = int(box[0][1])
                    x2 = int(box[2][0])
                    y2 = int(box[2][1])
                    
                    element = Element(
                        type=ElementType.TEXT,
                        name=text,
                        position=(x1, y1, x2, y2),
                        affordances=[],
                    )
                    elements.append(element)
            
            return elements
        except Exception:
            logger.warning("降级处理失败", exc_info=True)
            return []
