"""
屏幕捕获服务

提供高性能的屏幕截图捕获功能
"""

import base64
import io
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
import logging

from ..core.config import AgentConfig
from ..core.types import ScreenInfo

logger = logging.getLogger(__name__)


class ScreenCaptureService:
    """屏幕捕获服务"""
    
    def __init__(self, config: AgentConfig):
        self.config = config
        self._capture = None
        self._init_capture()
        
        if config.vision.save_screenshots:
            self.screenshot_dir = Path(config.vision.screenshot_dir)
            self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        else:
            self.screenshot_dir = None
    
    def _init_capture(self) -> None:
        try:
            import mss
            self._capture = mss.mss()
            logger.info("MSS屏幕捕获已初始化")
        except ImportError:
            logger.warning("mss未安装，尝试使用PIL")
            try:
                from PIL import ImageGrab
                self._capture = "pil"
                logger.info("PIL屏幕捕获已初始化")
            except ImportError:
                logger.error("无法初始化屏幕捕获")
    
    def capture(
        self,
        region: Optional[Tuple[int, int, int, int]] = None,
        monitor: int = 0,
    ) -> Dict[str, Any]:
        start_time = time.time()
        
        try:
            if self._capture is None:
                raise RuntimeError("屏幕捕获未初始化")
            
            if self._capture == "pil":
                from PIL import ImageGrab
                
                if region:
                    img = ImageGrab.grab(bbox=region)
                else:
                    img = ImageGrab.grab()
                
                import numpy as np
                image = np.array(img)
            else:
                if region:
                    monitor_dict = {
                        "left": region[0],
                        "top": region[1],
                        "width": region[2] - region[0],
                        "height": region[3] - region[1],
                    }
                else:
                    monitor_dict = self._capture.monitors[monitor + 1]
                
                screenshot = self._capture.grab(monitor_dict)
                
                from PIL import Image
                img = Image.frombytes('RGB', screenshot.size, screenshot.rgb)
                
                import numpy as np
                image = np.array(img)
            
            capture_time = (time.time() - start_time) * 1000
            
            if capture_time > self.config.vision.capture_timeout_ms:
                logger.warning(f"截图延迟: {capture_time:.0f}ms")
            
            return {
                "success": True,
                "image": image,
                "capture_time_ms": capture_time,
                "resolution": image.shape[:2][::-1],
            }
            
        except Exception as e:
            logger.error(f"截图失败: {e}")
            return {
                "success": False,
                "error": str(e),
            }
    
    def capture_to_base64(
        self,
        region: Optional[Tuple[int, int, int, int]] = None,
        format: str = "PNG",
    ) -> Optional[str]:
        result = self.capture(region)
        
        if not result.get("success"):
            return None
        
        image = result["image"]
        
        from PIL import Image
        img = Image.fromarray(image)
        
        buffer = io.BytesIO()
        img.save(buffer, format=format)
        img_bytes = buffer.getvalue()
        
        return base64.b64encode(img_bytes).decode('utf-8')
    
    def capture_and_save(
        self,
        filename: Optional[str] = None,
        region: Optional[Tuple[int, int, int, int]] = None,
    ) -> Optional[str]:
        if self.screenshot_dir is None:
            logger.warning("截图保存未启用")
            return None
        
        result = self.capture(region)
        
        if not result.get("success"):
            return None
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            filename = f"screenshot_{timestamp}.png"
        
        filepath = self.screenshot_dir / filename
        
        from PIL import Image
        img = Image.fromarray(result["image"])
        img.save(filepath)
        
        logger.info(f"截图已保存: {filepath}")
        return str(filepath)
    
    def get_screen_info(self) -> Dict[str, Any]:
        if self._capture is None:
            return {"available": False}
        
        try:
            if self._capture == "pil":
                from PIL import ImageGrab
                img = ImageGrab.grab()
                return {
                    "available": True,
                    "method": "PIL",
                    "monitors": 1,
                    "primary_resolution": img.size,
                }
            else:
                monitors = self._capture.monitors
                return {
                    "available": True,
                    "method": "MSS",
                    "monitors": len(monitors) - 1,
                    "primary_resolution": (
                        monitors[1]["width"],
                        monitors[1]["height"],
                    ),
                    "all_monitors": monitors[1:],
                }
        except Exception as e:
            return {"available": False, "error": str(e)}
    
    def interactive_select_region(self) -> Optional[Tuple[int, int, int, int]]:
        try:
            import tkinter as tk
            from tkinter import Canvas
        except ImportError:
            logger.error("tkinter未安装，无法进行交互式选择")
            return None
        
        selected_region = None
        
        root = tk.Tk()
        root.attributes('-fullscreen', True)
        root.attributes('-alpha', 0.3)
        root.attributes('-topmost', True)
        
        canvas = Canvas(root, bg='black', highlightthickness=0)
        canvas.pack(fill='both', expand=True)
        
        start_x = start_y = 0
        rect_id = None
        
        def on_mouse_down(event):
            nonlocal start_x, start_y, rect_id
            start_x = event.x
            start_y = event.y
            rect_id = canvas.create_rectangle(
                start_x, start_y, start_x, start_y,
                outline='red', width=2
            )
        
        def on_mouse_move(event):
            nonlocal rect_id
            if rect_id:
                canvas.coords(rect_id, start_x, start_y, event.x, event.y)
        
        def on_mouse_up(event):
            nonlocal selected_region
            end_x, end_y = event.x, event.y
            x1, x2 = min(start_x, end_x), max(start_x, end_x)
            y1, y2 = min(start_y, end_y), max(start_y, end_y)
            selected_region = (x1, y1, x2, y2)
            root.destroy()
        
        def on_escape(event):
            root.destroy()
        
        canvas.bind('<Button-1>', on_mouse_down)
        canvas.bind('<B1-Motion>', on_mouse_move)
        canvas.bind('<ButtonRelease-1>', on_mouse_up)
        root.bind('<Escape>', on_escape)
        
        root.mainloop()
        
        return selected_region
    
    def close(self) -> None:
        if self._capture and self._capture != "pil":
            try:
                self._capture.close()
            except Exception:
                logger.debug("关闭屏幕捕获资源时出错")
        self._capture = None
