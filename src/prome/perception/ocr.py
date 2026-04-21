from typing import List, Optional, Tuple, Any

import logging
import numpy as np

logger = logging.getLogger(__name__)


class RapidOCREngine:
    """Primary OCR engine using rapidocr-onnxruntime (lightweight, stable)."""

    def __init__(self, lang: str = "ch"):
        self.ocr = None
        self.lang = lang
        self._init_ocr()

    def _init_ocr(self) -> None:
        try:
            from rapidocr_onnxruntime import RapidOCR
            self.ocr = RapidOCR()
            logger.info("RapidOCR engine initialized")
        except ImportError:
            logger.warning("rapidocr-onnxruntime not installed, falling back to paddleocr")
            self._init_paddleocr()

    def _init_paddleocr(self) -> None:
        try:
            from paddleocr import PaddleOCR
            self.ocr = PaddleOCR(
                use_angle_cls=False,
                lang=self.lang,
                use_gpu=False,
                show_log=False,
            )
            logger.info("PaddleOCR engine initialized (fallback)")
        except ImportError:
            raise RuntimeError("OCR engine not available. Install rapidocr-onnxruntime or paddleocr.")

    def recognize(self, img: np.ndarray) -> List[Tuple[str, float, Optional[tuple]]]:
        if self.ocr is None:
            return []

        if img.size < 100:
            return []

        try:
            result, _ = self.ocr(img)

            if not result:
                return []

            texts = []
            for item in result:
                box = item[0]
                text = item[1]
                confidence = float(item[2])

                if box and len(box) >= 4:
                    box_tuple = (
                        int(box[0][0]),
                        int(box[0][1]),
                        int(box[2][0]),
                        int(box[2][1]),
                    )
                    texts.append((text, confidence, box_tuple))
                else:
                    texts.append((text, confidence, None))

            return texts
        except Exception:
            logger.warning("OCR识别失败", exc_info=True)
            return []

    def recognize_batch(
        self, crops: List[np.ndarray]
    ) -> List[Optional[str]]:
        results = []

        for crop in crops:
            if crop.size < 100:
                results.append(None)
                continue

            texts = self.recognize(crop)
            if texts:
                results.append(texts[0][0])
            else:
                results.append(None)

        return results

    def recognize_full(
        self, img: np.ndarray
    ) -> List[Tuple[str, float, tuple]]:
        if self.ocr is None:
            return []

        if img.size < 100:
            return []

        try:
            result, _ = self.ocr(img)

            if not result:
                return []

            texts = []
            for item in result:
                box = item[0]
                text = item[1]
                confidence = float(item[2])

                if box and len(box) >= 4:
                    box_tuple = (
                        int(box[0][0]),
                        int(box[0][1]),
                        int(box[2][0]),
                        int(box[2][1]),
                    )
                    texts.append((text, confidence, box_tuple))

            return texts
        except Exception:
            return []


# Alias for backward compatibility
PaddleOCREngine = RapidOCREngine
