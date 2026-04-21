"""
macOS 主题系统

完全遵循 Apple Human Interface Guidelines (HIG) 设计规范
支持 macOS 26 Tahoe Liquid Glass 设计风格
"""

from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)


# macOS HIG 标准配色（基于 Apple 设计系统）
MACOS_COLORS = {
    # 系统强调色（用户可自定义）
    "systemBlue": "#007AFF",
    "systemPurple": "#AF52DE",
    "systemGreen": "#34C759",
    "systemRed": "#FF3B30",
    "systemOrange": "#FF9500",
    "systemYellow": "#FFCC00",
    "systemPink": "#FF2D55",
    "systemTeal": "#5AC8FA",
    "systemIndigo": "#5856D6",
    
    # 语义颜色
    "label": "#000000",           # 主要文本
    "secondaryLabel": "#3C3C43",  # 次要文本（60%不透明度）
    "tertiaryLabel": "#3C3C43",   # 第三级文本（30%不透明度）
    "quaternaryLabel": "#3C3C43", # 第四级文本（10%不透明度）
    
    # 分隔线
    "separator": "#3C3C43",       # 18%不透明度
    
    # 填充色
    "fill": "#787880",            # 5%不透明度
    "secondaryFill": "#787880",   # 8%不透明度
    "tertiaryFill": "#787880",    # 5%不透明度
    
    # 强调色填充
    "accent": "#007AFF",
}

# 暗色模式配色
MACOS_DARK_COLORS = {
    "label": "#FFFFFF",
    "secondaryLabel": "#EBEBF5",
    "tertiaryLabel": "#EBEBF5",
    "quaternaryLabel": "#EBEBF5",
    "separator": "#F5F5F7",
    "fill": "#F5F5F7",
    "secondaryFill": "#F5F5F7",
    "tertiaryFill": "#F5F5F7",
}

# macOS HIG 字体规范
MACOS_FONTS = {
    "largeTitle": ("SF Pro Display", 34, "normal"),
    "title1": ("SF Pro Display", 28, "normal"),
    "title2": ("SF Pro Display", 22, "normal"),
    "title3": ("SF Pro Display", 20, "normal"),
    "headline": ("SF Pro Text", 17, "semibold"),
    "body": ("SF Pro Text", 13, "normal"),
    "callout": ("SF Pro Text", 16, "normal"),
    "subheadline": ("SF Pro Text", 15, "normal"),
    "footnote": ("SF Pro Text", 13, "normal"),
    "caption1": ("SF Pro Text", 12, "normal"),
    "caption2": ("SF Pro Text", 11, "normal"),
}

# macOS HIG 间距规范（以 pt 为单位）
MACOS_SPACING = {
    "windowPadding": 16,        # 窗口内边距
    "sectionSpacing": 16,       # 区块间距
    "itemSpacing": 8,           # 元素间距
    "halfSpacing": 4,           # 半间距
    "sidebarWidth": 200,        # 侧边栏默认宽度
    "toolbarHeight": 52,        # 工具栏高度
    "rowHeight": 32,            # 列表行高
    "smallRowHeight": 24,       # 小列表行高
}

# macOS 标准圆角
MACOS_CORNER_RADIUS = {
    "window": 10,               # 窗口圆角
    "button": 6,                # 按钮圆角
    "input": 6,                 # 输入框圆角
    "card": 10,                 # 卡片圆角
    "popover": 12,              # 弹出框圆角
}


# macOS 暗色主题（基于 HIG 暗色模式规范）
DARK_MACOS = {
    "name": "macOS Dark",
    "bg": "#1E1E1E",
    "fg": "#FFFFFF",
    "accent": "#0A84FF",
    "sidebar_bg": "#2D2D2D",
    "content_bg": "#1E1E1E",
    "toolbar_bg": "#3B3B3B",
    "separator": "#48484A",
    "hover_bg": "#48484A",
    "selected_bg": "#0A84FF",
    "text_primary": "#FFFFFF",
    "text_secondary": "#98989D",
    "text_tertiary": "#636366",
    "border": "#48484A",
    "button_bg": "#48484A",
    "button_hover": "#636366",
    "button_primary": "#0A84FF",
    "button_primary_hover": "#409CFF",
    "input_bg": "#3B3B3B",
    "input_border": "#48484A",
    "card_bg": "#2D2D2D",
    "card_border": "#48484A",
    "tab_bg": "#2D2D2D",
    "tab_selected": "#1E1E1E",
    "progress_bg": "#48484A",
    "progress_fill": "#0A84FF",
    "error": "#FF453A",
    "warning": "#FFD60A",
    "success": "#30D158",
    "info": "#64D2FF",
    "styles": {
        "TFrame": {"background": "#1E1E1E"},
        "TLabel": {"background": "#1E1E1E", "foreground": "#FFFFFF", "font": ("SF Pro Text", 13)},
        "TButton": {
            "background": "#48484A",
            "foreground": "#FFFFFF",
            "relief": "flat",
            "borderwidth": 0,
            "font": ("SF Pro Text", 13),
        },
        "TLabelframe": {"background": "#2D2D2D", "foreground": "#FFFFFF"},
        "TLabelframe.Label": {"background": "#2D2D2D", "foreground": "#FFFFFF", "font": ("SF Pro Text", 13, "bold")},
        "TNotebook": {"background": "#2D2D2D", "tabmargins": [2, 5, 2, 0]},
        "TNotebook.Tab": {
            "background": "#2D2D2D",
            "foreground": "#98989D",
            "padding": [12, 6],
            "font": ("SF Pro Text", 13),
        },
        "TCombobox": {
            "fieldbackground": "#3B3B3B",
            "background": "#3B3B3B",
            "foreground": "#FFFFFF",
            "bordercolor": "#48484A",
            "lightcolor": "#48484A",
            "darkcolor": "#48484A",
            "font": ("SF Pro Text", 13),
        },
        "TProgressbar": {"background": "#0A84FF", "troughcolor": "#48484A"},
        "Horizontal.TProgressbar": {"background": "#0A84FF", "troughcolor": "#48484A"},
        "TScrollbar": {
            "background": "#48484A",
            "troughcolor": "#2D2D2D",
            "bordercolor": "#48484A",
            "arrowcolor": "#98989D",
        },
        "Treeview": {
            "background": "#1E1E1E",
            "foreground": "#FFFFFF",
            "fieldbackground": "#1E1E1E",
            "font": ("SF Pro Text", 13),
        },
        "Treeview.Heading": {
            "background": "#3B3B3B",
            "foreground": "#98989D",
            "font": ("SF Pro Text", 12),
        },
    },
}


# macOS 亮色主题（基于 HIG 亮色模式规范）
LIGHT_MACOS = {
    "name": "macOS Light",
    "bg": "#F5F5F7",
    "fg": "#1D1D1F",
    "accent": "#007AFF",
    "sidebar_bg": "#F0F0F2",
    "content_bg": "#F5F5F7",
    "toolbar_bg": "#E8E8ED",
    "separator": "#D1D1D6",
    "hover_bg": "#E8E8ED",
    "selected_bg": "#007AFF",
    "text_primary": "#1D1D1F",
    "text_secondary": "#6E6E73",
    "text_tertiary": "#AEAEB2",
    "border": "#D1D1D6",
    "button_bg": "#E8E8ED",
    "button_hover": "#D1D1D6",
    "button_primary": "#007AFF",
    "button_primary_hover": "#0066D6",
    "input_bg": "#FFFFFF",
    "input_border": "#D1D1D6",
    "card_bg": "#FFFFFF",
    "card_border": "#D1D1D6",
    "tab_bg": "#E8E8ED",
    "tab_selected": "#F5F5F7",
    "progress_bg": "#D1D1D6",
    "progress_fill": "#007AFF",
    "error": "#FF3B30",
    "warning": "#FFCC00",
    "success": "#34C759",
    "info": "#5AC8FA",
    "styles": {
        "TFrame": {"background": "#F5F5F7"},
        "TLabel": {"background": "#F5F5F7", "foreground": "#1D1D1F", "font": ("SF Pro Text", 13)},
        "TButton": {
            "background": "#E8E8ED",
            "foreground": "#1D1D1F",
            "relief": "flat",
            "borderwidth": 0,
            "font": ("SF Pro Text", 13),
        },
        "TLabelframe": {"background": "#FFFFFF", "foreground": "#1D1D1F"},
        "TLabelframe.Label": {"background": "#FFFFFF", "foreground": "#1D1D1F", "font": ("SF Pro Text", 13, "bold")},
        "TNotebook": {"background": "#E8E8ED", "tabmargins": [2, 5, 2, 0]},
        "TNotebook.Tab": {
            "background": "#E8E8ED",
            "foreground": "#6E6E73",
            "padding": [12, 6],
            "font": ("SF Pro Text", 13),
        },
        "TCombobox": {
            "fieldbackground": "#FFFFFF",
            "background": "#FFFFFF",
            "foreground": "#1D1D1F",
            "bordercolor": "#D1D1D6",
            "lightcolor": "#D1D1D6",
            "darkcolor": "#D1D1D6",
            "font": ("SF Pro Text", 13),
        },
        "TProgressbar": {"background": "#007AFF", "troughcolor": "#D1D1D6"},
        "Horizontal.TProgressbar": {"background": "#007AFF", "troughcolor": "#D1D1D6"},
        "TScrollbar": {
            "background": "#D1D1D6",
            "troughcolor": "#F0F0F2",
            "bordercolor": "#D1D1D6",
            "arrowcolor": "#6E6E73",
        },
        "Treeview": {
            "background": "#F5F5F7",
            "foreground": "#1D1D1F",
            "fieldbackground": "#F5F5F7",
            "font": ("SF Pro Text", 13),
        },
        "Treeview.Heading": {
            "background": "#E8E8ED",
            "foreground": "#6E6E73",
            "font": ("SF Pro Text", 12),
        },
    },
}


# macOS 主题集合
MACOS_THEMES = {
    "macOS Dark": DARK_MACOS,
    "macOS Light": LIGHT_MACOS,
}


class MacOSThemeManager:
    """macOS 主题管理器"""
    
    def __init__(self):
        self._themes: Dict[str, Dict[str, Any]] = dict(MACOS_THEMES)
        self._current_theme: Optional[str] = None
    
    def get_theme(self, name: str) -> Optional[Dict[str, Any]]:
        return self._themes.get(name)
    
    def list_themes(self) -> list:
        return list(self._themes.keys())
    
    def register_theme(self, name: str, theme: Dict[str, Any]) -> bool:
        if name in self._themes:
            logger.warning(f"主题已存在: {name}")
            return False
        self._themes[name] = theme
        logger.info(f"注册主题: {name}")
        return True
    
    def set_current_theme(self, name: str) -> bool:
        if name not in self._themes:
            return False
        self._current_theme = name
        return True
    
    def get_current_theme(self) -> Optional[Dict[str, Any]]:
        if self._current_theme:
            return self._themes.get(self._current_theme)
        return None
    
    def detect_system_theme(self) -> str:
        """检测系统主题（支持 macOS 和 Windows）"""
        import sys
        
        if sys.platform == "darwin":
            # macOS 主题检测
            try:
                import subprocess
                result = subprocess.run(
                    ["defaults", "read", "-g", "AppleInterfaceStyle"],
                    capture_output=True,
                    text=True
                )
                if result.returncode == 0 and result.stdout.strip() == "Dark":
                    return "macOS Dark"
                return "macOS Light"
            except Exception:
                logger.debug("主题检测失败", exc_info=True)
        
        elif sys.platform == "win32":
            # Windows 主题检测
            try:
                import winreg
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
                )
                value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
                # AppsUseLightTheme = 0 表示暗色，= 1 表示亮色
                return "macOS Light" if value else "macOS Dark"
            except Exception:
                pass
        
        # Linux 主题检测（通过环境变量）
        elif sys.platform.startswith("linux"):
            try:
                import subprocess
                result = subprocess.run(
                    ["gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"],
                    capture_output=True,
                    text=True
                )
                theme_name = result.stdout.strip().strip("'\"").lower()
                if "dark" in theme_name:
                    return "macOS Dark"
                return "macOS Light"
            except Exception:
                pass
        
        # 默认暗色
        return "macOS Dark"


# 全局单例
_theme_manager: Optional[MacOSThemeManager] = None


def get_macos_theme_manager() -> MacOSThemeManager:
    global _theme_manager
    if _theme_manager is None:
        _theme_manager = MacOSThemeManager()
    return _theme_manager
