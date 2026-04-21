from typing import List, Optional, Any

from ..world_state import Element, ElementType, Affordance


class ElementExtractor:
    def merge(
        self, 
        boxes: List[tuple], 
        texts: List[Optional[str]]
    ) -> List[Element]:
        elements = []
        
        for i, (box, text) in enumerate(zip(boxes, texts)):
            if text:
                element = Element(
                    type=ElementType.BUTTON,
                    name=text,
                    position=box,
                    affordances=[Affordance.CLICKABLE],
                )
            else:
                element = Element(
                    type=ElementType.ICON,
                    name=f"icon_{i}",
                    position=box,
                    affordances=[Affordance.CLICKABLE],
                )
            elements.append(element)
        
        return elements

    def extract_from_ocr(
        self, 
        ocr_results: List[tuple]
    ) -> List[Element]:
        elements = []
        
        for text, confidence, box in ocr_results:
            if box:
                element = Element(
                    type=ElementType.TEXT,
                    name=text,
                    position=box,
                    affordances=[],
                )
                elements.append(element)
        
        return elements

    def classify_element(
        self, 
        text: Optional[str], 
        box: tuple,
        confidence: float = 0.0
    ) -> Element:
        if text:
            text_lower = text.lower()
            if any(kw in text_lower for kw in ["button", "btn", "click", "submit", "确定", "取消", "登录", "注册"]):
                return Element(
                    type=ElementType.BUTTON,
                    name=text,
                    position=box,
                    affordances=[Affordance.CLICKABLE],
                )
            elif any(kw in text_lower for kw in ["input", "enter", "type", "输入", "搜索"]):
                return Element(
                    type=ElementType.INPUT,
                    name=text,
                    position=box,
                    affordances=[Affordance.TYPEABLE],
                )
            else:
                return Element(
                    type=ElementType.TEXT,
                    name=text,
                    position=box,
                    affordances=[],
                )
        else:
            return Element(
                type=ElementType.ICON,
                name=f"icon_{hash(box)}",
                position=box,
                affordances=[Affordance.CLICKABLE],
            )
