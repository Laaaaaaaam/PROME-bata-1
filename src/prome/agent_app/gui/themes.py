"""
主题管理器

管理GUI主题
"""

from typing import Any, Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


DEFAULT_THEMES = {
    "dark": {
        "name": "dark",
        "bg": "#1e1e1e",
        "fg": "#ffffff",
        "styles": {
            "TFrame": {"background": "#1e1e1e"},
            "TLabel": {"background": "#1e1e1e", "foreground": "#ffffff"},
            "TButton": {"background": "#3c3c3c", "foreground": "#ffffff"},
            "TLabelframe": {"background": "#1e1e1e", "foreground": "#ffffff"},
            "TLabelframe.Label": {"background": "#1e1e1e", "foreground": "#ffffff"},
            "TNotebook": {"background": "#1e1e1e"},
            "TNotebook.Tab": {"background": "#2d2d2d", "foreground": "#ffffff"},
            "TCombobox": {"fieldbackground": "#3c3c3c", "background": "#3c3c3c", "foreground": "#ffffff"},
            "TProgressbar": {"background": "#0078d4", "troughcolor": "#3c3c3c"},
            "Horizontal.TProgressbar": {"background": "#0078d4", "troughcolor": "#3c3c3c"},
        },
    },
    "light": {
        "name": "light",
        "bg": "#ffffff",
        "fg": "#000000",
        "styles": {
            "TFrame": {"background": "#ffffff"},
            "TLabel": {"background": "#ffffff", "foreground": "#000000"},
            "TButton": {"background": "#f0f0f0", "foreground": "#000000"},
            "TLabelframe": {"background": "#ffffff", "foreground": "#000000"},
            "TLabelframe.Label": {"background": "#ffffff", "foreground": "#000000"},
            "TNotebook": {"background": "#ffffff"},
            "TNotebook.Tab": {"background": "#f0f0f0", "foreground": "#000000"},
            "TCombobox": {"fieldbackground": "#ffffff", "background": "#ffffff", "foreground": "#000000"},
            "TProgressbar": {"background": "#0078d4", "troughcolor": "#e0e0e0"},
            "Horizontal.TProgressbar": {"background": "#0078d4", "troughcolor": "#e0e0e0"},
        },
    },
    "blue": {
        "name": "blue",
        "bg": "#1a1a2e",
        "fg": "#eaeaea",
        "styles": {
            "TFrame": {"background": "#1a1a2e"},
            "TLabel": {"background": "#1a1a2e", "foreground": "#eaeaea"},
            "TButton": {"background": "#16213e", "foreground": "#eaeaea"},
            "TLabelframe": {"background": "#1a1a2e", "foreground": "#eaeaea"},
            "TLabelframe.Label": {"background": "#1a1a2e", "foreground": "#eaeaea"},
            "TNotebook": {"background": "#1a1a2e"},
            "TNotebook.Tab": {"background": "#16213e", "foreground": "#eaeaea"},
            "TCombobox": {"fieldbackground": "#16213e", "background": "#16213e", "foreground": "#eaeaea"},
            "TProgressbar": {"background": "#0f3460", "troughcolor": "#16213e"},
            "Horizontal.TProgressbar": {"background": "#0f3460", "troughcolor": "#16213e"},
        },
    },
}


class ThemeManager:
    """主题管理器"""
    
    def __init__(self):
        self._themes: Dict[str, Dict[str, Any]] = dict(DEFAULT_THEMES)
        self._current_theme: Optional[str] = None
    
    def get_theme(self, name: str) -> Optional[Dict[str, Any]]:
        return self._themes.get(name)
    
    def list_themes(self) -> List[str]:
        return list(self._themes.keys())
    
    def register_theme(self, name: str, theme: Dict[str, Any]) -> bool:
        if name in self._themes:
            logger.warning(f"主题已存在: {name}")
            return False
        
        self._themes[name] = theme
        logger.info(f"注册主题: {name}")
        return True
    
    def unregister_theme(self, name: str) -> bool:
        if name not in self._themes:
            return False
        
        del self._themes[name]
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


_theme_manager: Optional[ThemeManager] = None


def get_theme_manager() -> ThemeManager:
    global _theme_manager
    
    if _theme_manager is None:
        _theme_manager = ThemeManager()
    
    return _theme_manager
