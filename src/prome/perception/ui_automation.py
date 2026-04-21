"""
Windows UI Automation 模块
使用 pywinauto (UIA backend) 提取窗口和控件信息
作为屏幕理解层的算法实现，替代部分 OCR 场景
"""
import logging
import time
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class UIElement:
    """UI 元素（控件/窗口）"""
    name: str
    control_type: str
    class_name: str
    bounding_rect: tuple  # (left, top, right, bottom)
    is_enabled: bool
    is_visible: bool
    children: List['UIElement'] = field(default_factory=list)
    raw_element: Any = None  # pywinauto element reference

    @property
    def center(self) -> tuple:
        """返回控件中心坐标 (x, y)"""
        left, top, right, bottom = self.bounding_rect
        return ((left + right) // 2, (top + bottom) // 2)

    @property
    def width(self) -> int:
        return self.bounding_rect[2] - self.bounding_rect[0]

    @property
    def height(self) -> int:
        return self.bounding_rect[3] - self.bounding_rect[1]


@dataclass
class WindowInfo:
    """窗口信息"""
    title: str
    class_name: str
    handle: int
    rect: tuple
    is_visible: bool
    is_minimized: bool
    is_maximized: bool
    pid: int
    ui_elements: List[UIElement] = field(default_factory=list)


class UIWindowAutomation:
    """
    Windows UI Automation 封装
    
    使用 pywinauto 的 UIA backend 提取窗口和控件信息。
    覆盖范围：Win32, UWP, WPF, WinForms, Electron (部分)
    不覆盖：DirectX/OpenGL 游戏
    """

    # 支持的控件类型映射
    CONTROL_TYPE_MAP = {
        "Button": "button",
        "Edit": "text_input",
        "Text": "text",
        "Window": "window",
        "Pane": "container",
        "MenuItem": "menu_item",
        "MenuBar": "menu_bar",
        "Tab": "tab",
        "TabItem": "tab_item",
        "CheckBox": "checkbox",
        "RadioButton": "radio_button",
        "ComboBox": "dropdown",
        "ListBox": "list",
        "Tree": "tree",
        "TreeItem": "tree_item",
        "DataGrid": "table",
        "Slider": "slider",
        "ProgressBar": "progress_bar",
        "ScrollBar": "scrollbar",
        "Hyperlink": "link",
        "Image": "image",
        "Group": "group",
        "TitleBar": "title_bar",
        "StatusBar": "status_bar",
        "ToolBar": "toolbar",
    }

    def __init__(self, timeout: float = 2.0):
        self.timeout = timeout
        self._desktop = None
        self._initialized = False

    def _init_desktop(self):
        """懒加载 Desktop 对象"""
        if not self._initialized:
            try:
                from pywinauto import Desktop
                self._desktop = Desktop(backend="uia")
                self._initialized = True
                logger.info("UI Automation initialized (UIA backend)")
            except Exception as e:
                logger.error(f"Failed to initialize UI Automation: {e}")
                self._initialized = False

    @property
    def is_available(self) -> bool:
        """检查 UI Automation 是否可用"""
        try:
            self._init_desktop()
            return self._initialized and self._desktop is not None
        except Exception:
            return False

    def enumerate_windows(self, visible_only: bool = True) -> List[WindowInfo]:
        """
        枚举所有窗口
        
        Args:
            visible_only: 是否只返回可见窗口
        
        Returns:
            窗口信息列表
        """
        self._init_desktop()
        if not self._desktop:
            return []

        windows = []
        try:
            all_windows = self._desktop.windows()
            for w in all_windows:
                try:
                    title = w.window_text()
                    if visible_only and not title:
                        continue

                    rect = w.rectangle()
                    info = WindowInfo(
                        title=title,
                        class_name=w.class_name(),
                        handle=w.handle,
                        rect=(rect.left, rect.top, rect.right, rect.bottom),
                        is_visible=w.is_visible(),
                        is_minimized=w.is_minimized(),
                        is_maximized=w.is_maximized(),
                        pid=w.process_id(),
                    )
                    windows.append(info)
                except Exception:
                    continue

            logger.debug(f"Enumerated {len(windows)} windows")
        except Exception as e:
            logger.error(f"Failed to enumerate windows: {e}")

        return windows

    def find_window_by_title(self, keyword: str) -> Optional[WindowInfo]:
        """
        根据标题关键词查找窗口
        
        Args:
            keyword: 标题关键词（不区分大小写）
        
        Returns:
            匹配的窗口信息，如果未找到返回 None
        """
        keyword_lower = keyword.lower()
        windows = self.enumerate_windows(visible_only=True)
        
        for w in windows:
            if keyword_lower in w.title.lower():
                logger.info(f"Found window by title: '{w.title}'")
                return w
        
        return None

    def find_window_by_class(self, class_name: str) -> Optional[WindowInfo]:
        """根据类名查找窗口"""
        class_name_lower = class_name.lower()
        windows = self.enumerate_windows(visible_only=True)
        
        for w in windows:
            if class_name_lower in w.class_name.lower():
                return w
        
        return None

    def get_window_ui_tree(self, window: WindowInfo, max_depth: int = 3) -> List[UIElement]:
        """
        获取窗口的 UI 树
        
        Args:
            window: 窗口信息
            max_depth: 最大遍历深度
        
        Returns:
            UI 元素列表
        """
        self._init_desktop()
        if not self._desktop:
            return []

        try:
            # 通过 handle 获取窗口元素
            window_element = self._desktop.window(handle=window.handle)
            elements = self._extract_elements(window_element, depth=0, max_depth=max_depth)
            logger.debug(f"Extracted {len(elements)} UI elements from '{window.title}'")
            return elements
        except Exception as e:
            logger.warning(f"Failed to extract UI tree from '{window.title}': {e}")
            return []

    def _extract_elements(self, element, depth: int, max_depth: int) -> List[UIElement]:
        """递归提取 UI 元素"""
        if depth > max_depth:
            return []

        elements = []
        try:
            # 获取控件信息
            control_type = self._get_control_type(element)
            name = element.window_text() if hasattr(element, 'window_text') else ""
            class_name = element.class_name() if hasattr(element, 'class_name') else ""

            # 获取边界矩形
            rect = (0, 0, 0, 0)
            is_visible = True
            is_enabled = True
            try:
                r = element.rectangle()
                rect = (r.left, r.top, r.right, r.bottom)
                is_visible = rect[2] > rect[0] and rect[3] > rect[1]
                is_enabled = element.is_enabled() if hasattr(element, 'is_enabled') else True
            except Exception:
                pass

            # 过滤掉无效元素
            if not name and control_type == "container" and is_visible:
                # 容器类型且没有名称，只检查子元素
                if depth < max_depth:
                    try:
                        children = element.children()
                        for child in children:
                            child_elements = self._extract_elements(child, depth + 1, max_depth)
                            elements.extend(child_elements)
                    except Exception:
                        pass
                return elements

            ui_element = UIElement(
                name=name,
                control_type=control_type,
                class_name=class_name,
                bounding_rect=rect,
                is_enabled=is_enabled,
                is_visible=is_visible,
            )

            # 递归获取子元素
            if depth < max_depth:
                try:
                    children = element.children()
                    for child in children:
                        child_elements = self._extract_elements(child, depth + 1, max_depth)
                        ui_element.children.extend(child_elements)
                except Exception:
                    pass

            elements.append(ui_element)

        except Exception:
            pass

        return elements

    def _get_control_type(self, element) -> str:
        """获取控件类型"""
        try:
            # 尝试从 pywinauto 获取控制类型
            if hasattr(element, 'element_info') and hasattr(element.element_info, 'control_type'):
                raw_type = element.element_info.control_type
                return self.CONTROL_TYPE_MAP.get(raw_type, raw_type.lower() if raw_type else "unknown")
        except Exception:
            pass

        # 根据类名推断
        class_name = ""
        try:
            class_name = element.class_name().lower()
        except Exception:
            pass

        if "button" in class_name:
            return "button"
        elif "edit" in class_name or "textbox" in class_name:
            return "text_input"
        elif "list" in class_name:
            return "list"
        elif "combo" in class_name:
            return "dropdown"
        elif "static" in class_name:
            return "text"
        elif "menu" in class_name:
            return "menu_bar"
        elif "toolbar" in class_name:
            return "toolbar"
        elif "status" in class_name:
            return "status_bar"

        return "unknown"

    def check_window_contains_text(self, keyword: str) -> bool:
        """
        检查是否有窗口的标题包含指定文本
        
        Args:
            keyword: 搜索关键词（不区分大小写）
        
        Returns:
            是否找到匹配的窗口
        """
        return self.find_window_by_title(keyword) is not None

    def check_window_exists(self, title_keywords: List[str]) -> Optional[str]:
        """
        检查是否存在标题包含任一关键词的窗口
        
        Args:
            title_keywords: 标题关键词列表
        
        Returns:
            匹配的窗口标题，如果未找到返回 None
        """
        windows = self.enumerate_windows(visible_only=True)
        for w in windows:
            for keyword in title_keywords:
                if keyword.lower() in w.title.lower():
                    return w.title
        return None

    def get_active_window(self) -> Optional[WindowInfo]:
        """获取当前活动窗口"""
        self._init_desktop()
        if not self._desktop:
            return None

        try:
            import win32gui
            hwnd = win32gui.GetForegroundWindow()
            if hwnd:
                for w in self._desktop.windows():
                    if w.handle == hwnd:
                        title = w.window_text()
                        rect = w.rectangle()
                        return WindowInfo(
                            title=title,
                            class_name=w.class_name(),
                            handle=hwnd,
                            rect=(rect.left, rect.top, rect.right, rect.bottom),
                            is_visible=True,
                            is_minimized=w.is_minimized(),
                            is_maximized=w.is_maximized(),
                            pid=w.process_id(),
                        )
        except Exception as e:
            logger.warning(f"Failed to get active window: {e}")

        return None

    def get_window_text_content(self, title_keywords: List[str]) -> Optional[str]:
        """
        获取匹配窗口的文本内容（用于验证输入类目标）
        
        Args:
            title_keywords: 窗口标题关键词列表
        
        Returns:
            窗口文本内容，如果未找到窗口返回 None
        """
        self._init_desktop()
        if not self._desktop:
            return None
        
        windows = self.enumerate_windows(visible_only=True)
        for w in windows:
            for keyword in title_keywords:
                if keyword.lower() in w.title.lower():
                    try:
                        window_element = self._desktop.window(handle=w.handle)
                        text_content = ""
                        
                        if keyword.lower() in ["notepad", "记事本"]:
                            text_content = self._get_notepad_text(window_element)
                        else:
                            text_content = self._get_generic_window_text(window_element)
                        
                        if text_content:
                            logger.info(f"Got text content from '{w.title}': {text_content[:100]}...")
                        return text_content
                    except Exception as e:
                        logger.warning(f"Failed to get text from '{w.title}': {e}")
                        return None
        return None
    
    def _get_notepad_text(self, window_element) -> str:
        """获取记事本文本内容"""
        try:
            edit_control = window_element.child_window(control_type="Edit")
            if edit_control.exists(timeout=1.0):
                return edit_control.window_text()
        except Exception:
            pass
        
        try:
            return window_element.window_text()
        except Exception:
            return ""
    
    def _get_generic_window_text(self, window_element) -> str:
        """获取通用窗口文本内容"""
        try:
            return window_element.window_text()
        except Exception:
            return ""

    def print_window_tree(self, window: WindowInfo, max_depth: int = 3) -> str:
        """以文本格式打印窗口 UI 树（用于调试）"""
        elements = self.get_window_ui_tree(window, max_depth)
        return self._format_tree(elements, indent=0)

    def _format_tree(self, elements: List[UIElement], indent: int = 0) -> str:
        """格式化 UI 树为文本"""
        lines = []
        prefix = "  " * indent
        for elem in elements:
            info = f"{prefix}[{elem.control_type}] '{elem.name}'"
            if elem.bounding_rect != (0, 0, 0, 0):
                info += f" pos=({elem.bounding_rect[0]},{elem.bounding_rect[1]}) size=({elem.width}x{elem.height})"
            lines.append(info)
            if elem.children:
                lines.append(self._format_tree(elem.children, indent + 1))
        return "\n".join(lines)


# 全局单例
_ui_automation: Optional[UIWindowAutomation] = None


def get_ui_automation() -> UIWindowAutomation:
    """获取 UIWindowAutomation 单例"""
    global _ui_automation
    if _ui_automation is None:
        _ui_automation = UIWindowAutomation()
    return _ui_automation
