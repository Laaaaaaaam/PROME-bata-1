"""
屏幕分析器

分析屏幕截图内容，提取关键信息
"""

import time
from typing import Any, Dict, List, Optional
import logging
import re

from ..core.config import AgentConfig
from ..core.types import ScreenInfo, UIElement

logger = logging.getLogger(__name__)


class ScreenAnalyzer:
    """屏幕分析器"""
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self._llm_provider = None
        self._init_provider()
    
    def _init_provider(self) -> None:
        try:
            from prome.llm.provider import LLMProvider
            self._llm_provider = LLMProvider()
            logger.info("LLM提供商已初始化用于屏幕分析")
        except Exception as e:
            logger.warning(f"LLM提供商初始化失败: {e}")
    
    def analyze(
        self,
        image_base64: str,
        task_context: Optional[Dict[str, Any]] = None,
    ) -> ScreenInfo:
        start_time = time.time()
        
        screen_info = ScreenInfo(
            image_base64=image_base64[:100] + "..." if len(image_base64) > 100 else image_base64,
        )
        
        if self._llm_provider is None:
            screen_info.summary = "屏幕分析不可用：LLM未初始化"
            return screen_info
        
        try:
            prompt = self._build_analysis_prompt(task_context)
            
            response = self._llm_provider.generate_with_vision(
                prompt=prompt,
                image_base64=image_base64,
            )
            
            screen_info = self._parse_analysis_response(response, screen_info)
            
        except Exception as e:
            logger.error(f"屏幕分析失败: {e}")
            screen_info.summary = f"分析失败: {str(e)}"
        
        screen_info.processing_time_ms = (time.time() - start_time) * 1000
        return screen_info
    
    def _build_analysis_prompt(self, task_context: Optional[Dict[str, Any]]) -> str:
        prompt = """请分析这张屏幕截图，提供以下信息：

1. 当前活动窗口/应用程序
2. 可见的UI元素（按钮、输入框、链接等）
3. 屏幕上的主要文本内容
4. 建议的可操作区域

请以结构化的方式返回分析结果。"""
        
        if task_context:
            goal = task_context.get("goal", "")
            if goal:
                prompt += f"\n\n当前任务目标: {goal}"
                prompt += "\n请特别关注与任务目标相关的元素和操作。"
        
        return prompt
    
    def _parse_analysis_response(
        self,
        response: str,
        screen_info: ScreenInfo,
    ) -> ScreenInfo:
        lines = response.split('\n')
        
        ui_elements = []
        text_content = []
        
        current_element = None
        
        for line in lines:
            line = line.strip()
            
            if not line:
                continue
            
            if any(kw in line.lower() for kw in ["窗口", "window", "应用", "application"]):
                screen_info.active_window = line
            
            elif any(kw in line.lower() for kw in ["按钮", "button", "输入框", "input", "链接", "link"]):
                element_type = "unknown"
                if "按钮" in line or "button" in line.lower():
                    element_type = "button"
                elif "输入框" in line or "input" in line.lower():
                    element_type = "input"
                elif "链接" in line or "link" in line.lower():
                    element_type = "link"
                
                text_match = re.search(r'["\'](.+?)["\']|[:：]\s*(.+)$', line)
                text = text_match.group(1) or text_match.group(2) if text_match else line
                
                ui_elements.append(UIElement(
                    element_type=element_type,
                    text=text.strip(),
                    bounds={},
                    confidence=0.7,
                ))
            
            elif len(line) > 10 and not line.startswith('#'):
                text_content.append(line[:200])
        
        screen_info.ui_elements = ui_elements[:20]
        screen_info.text_content = text_content[:10]
        screen_info.summary = response[:500] if response else "分析完成"
        
        return screen_info
    
    def find_element(
        self,
        screen_info: ScreenInfo,
        description: str,
    ) -> Optional[UIElement]:
        desc_lower = description.lower()
        
        for element in screen_info.ui_elements:
            if desc_lower in element.text.lower():
                return element
            
            if desc_lower in element.element_type.lower():
                return element
        
        return None
    
    def find_all_elements(
        self,
        screen_info: ScreenInfo,
        element_type: Optional[str] = None,
        text_pattern: Optional[str] = None,
    ) -> List[UIElement]:
        results = []
        
        for element in screen_info.ui_elements:
            if element_type and element.element_type != element_type:
                continue
            
            if text_pattern:
                import re
                if not re.search(text_pattern, element.text, re.IGNORECASE):
                    continue
            
            results.append(element)
        
        return results
    
    def extract_clickable_areas(
        self,
        screen_info: ScreenInfo,
    ) -> List[Dict[str, Any]]:
        clickable = []
        
        for element in screen_info.ui_elements:
            if element.element_type in ["button", "link"]:
                clickable.append({
                    "type": element.element_type,
                    "text": element.text,
                    "bounds": element.bounds,
                    "confidence": element.confidence,
                })
        
        return clickable
    
    def compare_screens(
        self,
        screen1: ScreenInfo,
        screen2: ScreenInfo,
    ) -> Dict[str, Any]:
        changes = {
            "window_changed": screen1.active_window != screen2.active_window,
            "new_elements": [],
            "removed_elements": [],
            "text_changes": [],
        }
        
        elements1 = {e.text: e for e in screen1.ui_elements}
        elements2 = {e.text: e for e in screen2.ui_elements}
        
        for text, element in elements2.items():
            if text not in elements1:
                changes["new_elements"].append(element.to_dict())
        
        for text, element in elements1.items():
            if text not in elements2:
                changes["removed_elements"].append(element.to_dict())
        
        return changes
