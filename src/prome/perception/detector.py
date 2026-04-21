from typing import List, Optional, Any

import numpy as np


class YOLODetector:
    def __init__(self, model_path: str = "yolov8n.pt"):
        self.model = None
        self.model_path = model_path
        self._init_model()

    def _init_model(self) -> None:
        try:
            from ultralytics import YOLO
            self.model = YOLO(self.model_path)
        except ImportError:
            raise RuntimeError("ultralytics未安装，请执行: pip install ultralytics")

    def detect(
        self, 
        img: np.ndarray, 
        conf: float = 0.3,
        verbose: bool = False
    ) -> List[tuple]:
        if self.model is None:
            return []
        
        results = self.model(img, conf=conf, verbose=verbose)
        
        if not results or len(results) == 0:
            return []
        
        boxes = []
        r = results[0]
        
        if r.boxes is None or r.boxes.xyxy is None:
            return []
        
        for box in r.boxes.xyxy:
            x1, y1, x2, y2 = box.tolist()
            boxes.append((int(x1), int(y1), int(x2), int(y2)))
        
        return boxes

    def detect_with_conf(
        self, 
        img: np.ndarray, 
        conf: float = 0.3,
        verbose: bool = False
    ) -> List[tuple]:
        if self.model is None:
            return []
        
        results = self.model(img, conf=conf, verbose=verbose)
        
        if not results or len(results) == 0:
            return []
        
        boxes = []
        r = results[0]
        
        if r.boxes is None:
            return []
        
        for i, box in enumerate(r.boxes.xyxy):
            x1, y1, x2, y2 = box.tolist()
            confidence = r.boxes.conf[i].item() if r.boxes.conf is not None else 0.0
            boxes.append((int(x1), int(y1), int(x2), int(y2), confidence))
        
        return boxes
