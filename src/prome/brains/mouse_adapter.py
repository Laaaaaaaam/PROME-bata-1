"""
鼠标自动化适配器
实现 MouseProtocol，使用 pyautogui 提供底层自动化
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)

try:
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.1
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    PYAUTOGUI_AVAILABLE = False
    pyautogui = None
    logger.warning("pyautogui not installed, automation limited")


class PyAutoGUIMouseAdapter:
    """
    PyAutoGUI 鼠标适配器

    实现 brains/actor.py 中定义的 MouseProtocol，
    提供跨平台的鼠标和键盘自动化功能。
    """

    def __init__(self):
        if not PYAUTOGUI_AVAILABLE:
            raise RuntimeError("pyautogui not installed, cannot initialize automation client")
        self.screen_width, self.screen_height = pyautogui.size()
        logger.info(f"PyAutoGUI adapter initialized, screen size: {self.screen_width}x{self.screen_height}")

    def click(self, x: int, y: int) -> bool:
        """执行鼠标点击"""
        try:
            x = max(0, min(x, self.screen_width))
            y = max(0, min(y, self.screen_height))
            pyautogui.click(x, y)
            logger.debug(f"Click at ({x}, {y})")
            return True
        except Exception as e:
            logger.error(f"Click failed: {e}")
            return False

    def type_text(self, text: str) -> bool:
        """输入文本或快捷键（自动识别）"""
        try:
            if self._is_hotkey(text):
                return self._press_hotkey(text)
            
            # Check for embedded key patterns like "notepad{ENTER}"
            if '{' in text and '}' in text:
                return self._type_with_embedded_keys(text)
            
            pyautogui.write(text)
            logger.debug(f"Typed text: {text[:20]}...")
            return True
        except Exception as e:
            logger.error(f"Type text failed: {e}")
            return False

    def _type_with_embedded_keys(self, text: str) -> bool:
        """处理包含嵌入式按键的文本，如 'notepad{ENTER}'"""
        import re
        # Split into plain text and key tokens
        parts = re.split(r'(\{[^}]+\})', text)
        try:
            for part in parts:
                if not part:
                    continue
                if part.startswith('{') and part.endswith('}'):
                    # It's a key token like {ENTER}, {TAB}, etc.
                    key = part[1:-1].lower()
                    pyautogui.press(key)
                else:
                    # Plain text
                    pyautogui.write(part)
            return True
        except Exception as e:
            logger.error(f"Type with embedded keys failed: {e}")
            return False

    def _is_hotkey(self, text: str) -> bool:
        """判断是否是快捷键语法"""
        return bool(text and text[0] in ('#', '^', '%', '!'))

    def _press_hotkey(self, shortcut: str) -> bool:
        """解析并执行快捷键"""
        modifiers = []
        keys = []
        i = 0
        while i < len(shortcut):
            ch = shortcut[i]
            if ch == '#':
                modifiers.append('win')
                i += 1
            elif ch == '^':
                modifiers.append('ctrl')
                i += 1
            elif ch == '%':
                modifiers.append('alt')
                i += 1
            elif ch == '!':
                modifiers.append('shift')
                i += 1
            elif ch == '{':
                end = shortcut.find('}', i)
                if end == -1:
                    keys.append(shortcut[i:])
                    break
                keys.append(shortcut[i+1:end].lower())
                i = end + 1
            else:
                end = i + 1
                while end < len(shortcut) and shortcut[end] not in ('#', '^', '%', '!', '{'):
                    end += 1
                keys.append(shortcut[i:end].lower())
                i = end
        if not keys:
            return False
        all_keys = modifiers + keys
        pyautogui.hotkey(*all_keys)
        logger.debug(f"Pressed hotkey: {shortcut} -> {all_keys}")
        return True

    def move_to(self, x: int, y: int, duration: Optional[float] = 0.5) -> bool:
        """移动鼠标到指定位置"""
        try:
            x = max(0, min(x, self.screen_width))
            y = max(0, min(y, self.screen_height))
            pyautogui.moveTo(x, y, duration=duration)
            return True
        except Exception as e:
            logger.error(f"Move to failed: {e}")
            return False

    def scroll(self, clicks: int) -> bool:
        """滚动鼠标"""
        try:
            pyautogui.scroll(clicks)
            return True
        except Exception as e:
            logger.error(f"Scroll failed: {e}")
            return False

    def double_click(self, x: int, y: int) -> bool:
        """双击"""
        try:
            x = max(0, min(x, self.screen_width))
            y = max(0, min(y, self.screen_height))
            pyautogui.doubleClick(x, y)
            return True
        except Exception as e:
            logger.error(f"Double click failed: {e}")
            return False


def get_mouse_adapter() -> PyAutoGUIMouseAdapter:
    """获取鼠标适配器实例（工厂函数）"""
    return PyAutoGUIMouseAdapter()
