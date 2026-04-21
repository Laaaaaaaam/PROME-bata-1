"""
屏幕适配器

负责：
- 检测屏幕分辨率
- 检测 DPI 缩放比例
- 计算最佳窗口尺寸
- 提供响应式布局参数
"""

import sys
import logging
from typing import Dict, Tuple, Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ScreenInfo:
    """屏幕信息"""
    width: int = 1920
    height: int = 1080
    dpi_scale: float = 1.0
    is_retina: bool = False


@dataclass
class WindowConfig:
    """窗口配置"""
    width: int = 1200
    height: int = 750
    min_width: int = 900
    min_height: int = 600
    x: int = 0
    y: int = 0
    sidebar_width: int = 200


@dataclass
class LayoutConfig:
    """布局配置"""
    window_padding: int = 16
    section_spacing: int = 16
    item_spacing: int = 8
    half_spacing: int = 4
    row_height: int = 32
    toolbar_height: int = 52
    font_size_body: int = 13
    font_size_caption: int = 12
    font_size_heading: int = 17


class ScreenAdapter:
    """
    屏幕适配器
    
    功能：
    - 检测屏幕尺寸和 DPI
    - 计算最佳窗口尺寸
    - 提供响应式布局参数
    - DPI 感知的字体缩放
    """
    
    # 屏幕尺寸断点（macOS HIG 响应式断点）
    BREAKPOINTS = {
        "small": 1000,      # 小屏幕
        "medium": 1400,     # 中等屏幕
        "large": 1920,      # 大屏幕
        "xlarge": 2560,     # 超大屏幕
    }
    
    def __init__(self):
        self._screen_info: Optional[ScreenInfo] = None
        self._window_config: Optional[WindowConfig] = None
        self._layout_config: Optional[LayoutConfig] = None
        self._detect_screen()
    
    def _detect_screen(self) -> None:
        """检测屏幕信息"""
        self._screen_info = self._get_screen_info()
        self._window_config = self._calculate_window_config()
        self._layout_config = self._calculate_layout_config()
    
    def _get_screen_info(self) -> ScreenInfo:
        """获取屏幕信息"""
        screen_info = ScreenInfo()
        
        try:
            if sys.platform == "win32":
                screen_info = self._get_windows_screen_info()
            elif sys.platform == "darwin":
                screen_info = self._get_macos_screen_info()
            else:
                screen_info = self._get_linux_screen_info()
        except Exception as e:
            logger.warning(f"检测屏幕信息失败: {e}，使用默认值")
        
        return screen_info
    
    def _get_windows_screen_info(self) -> ScreenInfo:
        """获取 Windows 屏幕信息"""
        screen_info = ScreenInfo()
        
        try:
            import ctypes
            user32 = ctypes.windll.user32
            shcore = ctypes.windll.shcore
            
            # 获取屏幕尺寸
            screen_info.width = user32.GetSystemMetrics(0)
            screen_info.height = user32.GetSystemMetrics(1)
            
            # 获取 DPI 缩放
            try:
                # Windows 8.1+ 支持
                scale_factor = shcore.GetScaleFactorForDevice(0)
                screen_info.dpi_scale = scale_factor / 100.0
            except Exception:
                # 降级方案：使用逻辑像素
                screen_info.dpi_scale = 1.0
            
            logger.info(f"Windows 屏幕: {screen_info.width}x{screen_info.height}, DPI缩放: {screen_info.dpi_scale}")
            
        except Exception as e:
            logger.warning(f"获取 Windows 屏幕信息失败: {e}")
        
        return screen_info
    
    def _get_macos_screen_info(self) -> ScreenInfo:
        """获取 macOS 屏幕信息"""
        screen_info = ScreenInfo()
        
        try:
            import subprocess
            
            # 获取主屏幕尺寸
            result = subprocess.run(
                ["system_profiler", "SPDisplaysDataType"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            # 解析分辨率
            for line in result.stdout.split("\n"):
                if "Resolution" in line:
                    parts = line.split(":")[-1].strip()
                    if "x" in parts:
                        w, h = parts.split("x")
                        screen_info.width = int(w.strip())
                        screen_info.height = int(h.split("@")[0].strip())
                        break
            
            # 检测 Retina
            if "Retina" in result.stdout:
                screen_info.is_retina = True
                screen_info.dpi_scale = 2.0
            else:
                screen_info.dpi_scale = 1.0
            
            logger.info(f"macOS 屏幕: {screen_info.width}x{screen_info.height}, Retina: {screen_info.is_retina}")
            
        except Exception as e:
            logger.warning(f"获取 macOS 屏幕信息失败: {e}")
        
        return screen_info
    
    def _get_linux_screen_info(self) -> ScreenInfo:
        """获取 Linux 屏幕信息"""
        screen_info = ScreenInfo()
        
        try:
            import subprocess
            
            # 使用 xdpyinfo 获取屏幕尺寸
            result = subprocess.run(
                ["xdpyinfo"],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            for line in result.stdout.split("\n"):
                if "dimensions:" in line:
                    dims = line.split(":")[1].strip()
                    if "x" in dims:
                        w, h = dims.split("x")
                        screen_info.width = int(w.strip())
                        screen_info.height = int(h.split()[0].strip())
                        break
                elif "resolution:" in line:
                    res = line.split(":")[1].strip()
                    if "x" in res:
                        dpi = int(res.split("x")[0].strip())
                        screen_info.dpi_scale = dpi / 96.0
            
            logger.info(f"Linux 屏幕: {screen_info.width}x{screen_info.height}, DPI缩放: {screen_info.dpi_scale}")
            
        except Exception as e:
            logger.warning(f"获取 Linux 屏幕信息失败: {e}")
        
        return screen_info
    
    def _calculate_window_config(self) -> WindowConfig:
        """计算窗口配置"""
        config = WindowConfig()
        
        # 计算理想窗口尺寸（屏幕的 85%）
        ideal_width = int(self._screen_info.width * 0.85)
        ideal_height = int(self._screen_info.height * 0.85)
        
        # 限制最大尺寸
        config.width = min(ideal_width, 1920)
        config.height = min(ideal_height, 1200)
        
        # 计算最小尺寸（屏幕的 60%）
        config.min_width = max(900, int(self._screen_info.width * 0.6))
        config.min_height = max(600, int(self._screen_info.height * 0.6))
        
        # 确保最小尺寸不超过理想尺寸
        config.min_width = min(config.min_width, config.width)
        config.min_height = min(config.min_height, config.height)
        
        # 计算居中位置
        config.x = (self._screen_info.width - config.width) // 2
        config.y = (self._screen_info.height - config.height) // 2
        
        # 确保居中位置为正数
        config.x = max(0, config.x)
        config.y = max(0, config.y)
        
        # 根据屏幕宽度调整侧边栏
        if self._screen_info.width < self.BREAKPOINTS["small"]:
            config.sidebar_width = 160
        elif self._screen_info.width < self.BREAKPOINTS["medium"]:
            config.sidebar_width = 180
        else:
            config.sidebar_width = 220
        
        return config
    
    def _calculate_layout_config(self) -> LayoutConfig:
        """计算布局配置"""
        config = LayoutConfig()
        
        # DPI 缩放因子
        dpi_scale = self._screen_info.dpi_scale
        
        # 基础间距
        base_padding = 16
        base_section = 16
        base_item = 8
        
        # 根据屏幕尺寸调整间距
        screen_factor = min(self._screen_info.width / 1920.0, 1.5)
        
        # 应用 DPI 和屏幕尺寸缩放
        config.window_padding = int(base_padding * dpi_scale * screen_factor)
        config.section_spacing = int(base_section * dpi_scale * screen_factor)
        config.item_spacing = int(base_item * dpi_scale * screen_factor)
        config.half_spacing = config.item_spacing // 2
        
        # 行高
        config.row_height = int(32 * dpi_scale)
        config.toolbar_height = int(52 * dpi_scale)
        
        # 字体大小
        config.font_size_body = int(13 * dpi_scale)
        config.font_size_caption = int(12 * dpi_scale)
        config.font_size_heading = int(17 * dpi_scale)
        
        # 确保最小值
        config.window_padding = max(8, config.window_padding)
        config.section_spacing = max(8, config.section_spacing)
        config.item_spacing = max(4, config.item_spacing)
        config.font_size_body = max(11, config.font_size_body)
        config.font_size_caption = max(10, config.font_size_caption)
        config.font_size_heading = max(13, config.font_size_heading)
        
        return config
    
    @property
    def screen_info(self) -> ScreenInfo:
        return self._screen_info
    
    @property
    def window_config(self) -> WindowConfig:
        return self._window_config
    
    @property
    def layout_config(self) -> LayoutConfig:
        return self._layout_config
    
    def get_screen_type(self) -> str:
        """获取屏幕类型"""
        width = self._screen_info.width
        
        if width < self.BREAKPOINTS["small"]:
            return "small"
        elif width < self.BREAKPOINTS["medium"]:
            return "medium"
        elif width < self.BREAKPOINTS["large"]:
            return "large"
        else:
            return "xlarge"
    
    def is_small_screen(self) -> bool:
        """是否小屏幕"""
        return self._screen_info.width < self.BREAKPOINTS["small"]
    
    def is_medium_screen(self) -> bool:
        """是否中等屏幕"""
        return (
            self.BREAKPOINTS["small"] <= self._screen_info.width 
            < self.BREAKPOINTS["medium"]
        )
    
    def is_large_screen(self) -> bool:
        """是否大屏幕"""
        return (
            self.BREAKPOINTS["medium"] <= self._screen_info.width 
            < self.BREAKPOINTS["large"]
        )
    
    def is_xlarge_screen(self) -> bool:
        """是否超大屏幕"""
        return self._screen_info.width >= self.BREAKPOINTS["large"]
    
    def get_sidebar_width(self) -> int:
        """获取侧边栏宽度"""
        return self._window_config.sidebar_width
    
    def should_hide_sidebar_by_default(self) -> bool:
        """小屏幕是否默认隐藏侧边栏"""
        return self.is_small_screen()
    
    def get_font(self, size_type: str = "body") -> Tuple[str, int, str]:
        """
        获取字体配置
        
        Args:
            size_type: 字体大小类型 ("body", "caption", "heading")
            
        Returns:
            (字体族, 字号, 字重)
        """
        font_map = {
            "body": ("SF Pro Text", self._layout_config.font_size_body, "normal"),
            "caption": ("SF Pro Text", self._layout_config.font_size_caption, "normal"),
            "heading": ("SF Pro Display", self._layout_config.font_size_heading, "bold"),
        }
        
        return font_map.get(size_type, font_map["body"])
    
    def get_spacing(self, spacing_type: str = "item") -> int:
        """
        获取间距值
        
        Args:
            spacing_type: 间距类型 ("window", "section", "item", "half")
            
        Returns:
            间距值（像素）
        """
        spacing_map = {
            "window": self._layout_config.window_padding,
            "section": self._layout_config.section_spacing,
            "item": self._layout_config.item_spacing,
            "half": self._layout_config.half_spacing,
        }
        
        return spacing_map.get(spacing_type, self._layout_config.item_spacing)
    
    def get_geometry_string(self) -> str:
        """获取窗口几何字符串"""
        return f"{self._window_config.width}x{self._window_config.height}+{self._window_config.x}+{self._window_config.y}"
    
    def adapt_for_window_width(self, width: int) -> LayoutConfig:
        """
        根据窗口宽度自适应布局
        
        Args:
            width: 当前窗口宽度
            
        Returns:
            调整后的布局配置
        """
        config = LayoutConfig()
        
        # 计算缩放因子
        factor = min(width / 1200.0, 1.5)
        dpi_scale = self._screen_info.dpi_scale
        
        # 基础间距
        base_padding = 16
        base_section = 16
        base_item = 8
        
        # 应用缩放
        config.window_padding = max(8, int(base_padding * dpi_scale * factor))
        config.section_spacing = max(8, int(base_section * dpi_scale * factor))
        config.item_spacing = max(4, int(base_item * dpi_scale * factor))
        config.half_spacing = config.item_spacing // 2
        
        # 行高
        config.row_height = int(32 * dpi_scale * factor)
        config.toolbar_height = int(52 * dpi_scale * factor)
        
        # 字体大小
        config.font_size_body = max(11, int(13 * dpi_scale * factor))
        config.font_size_caption = max(10, int(12 * dpi_scale * factor))
        config.font_size_heading = max(13, int(17 * dpi_scale * factor))
        
        return config
    
    def print_screen_info(self) -> str:
        """打印屏幕信息（用于调试）"""
        info = []
        info.append(f"屏幕类型: {self.get_screen_type()}")
        info.append(f"屏幕尺寸: {self._screen_info.width}x{self._screen_info.height}")
        info.append(f"DPI缩放: {self._screen_info.dpi_scale}")
        info.append(f"窗口尺寸: {self._window_config.width}x{self._window_config.height}")
        info.append(f"窗口位置: {self._window_config.x},{self._window_config.y}")
        info.append(f"最小尺寸: {self._window_config.min_width}x{self._window_config.min_height}")
        info.append(f"侧边栏宽度: {self._window_config.sidebar_width}")
        info.append(f"字体大小: body={self._layout_config.font_size_body}, heading={self._layout_config.font_size_heading}")
        info.append(f"间距: window={self._layout_config.window_padding}, section={self._layout_config.section_spacing}")
        
        return "\n".join(info)


# 全局单例
_adapter: Optional[ScreenAdapter] = None


def get_screen_adapter() -> ScreenAdapter:
    global _adapter
    if _adapter is None:
        _adapter = ScreenAdapter()
    return _adapter
