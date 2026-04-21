from dataclasses import dataclass, field
from typing import List, Optional

from ..world_state import Element


@dataclass
class FrameResult:
    elements: List[Element]
    state_id: str
    latency_ms: float
    used_cache: bool = False


@dataclass
class DetectionBox:
    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float = 0.0
    label: str = ""

    @property
    def tuple(self) -> tuple:
        return (self.x1, self.y1, self.x2, self.y2)


@dataclass
class OCRResult:
    text: str
    confidence: float
    box: Optional[tuple] = None
