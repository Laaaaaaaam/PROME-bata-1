from dataclasses import dataclass
from typing import Optional, Any, Dict
import threading

import numpy as np


class ScreenCapture:
    def __init__(self):
        self._local = threading.local()
        self._init_mss()

    def _init_mss(self) -> None:
        try:
            import mss
            self._local.mss = mss.mss()
        except ImportError:
            raise RuntimeError("mss未安装，请执行: pip install mss")

    def _get_mss(self):
        if not hasattr(self._local, 'mss') or self._local.mss is None:
            import mss
            self._local.mss = mss.mss()
        return self._local.mss

    def grab(self, region: Optional[Dict[str, int]] = None) -> np.ndarray:
        mss_instance = self._get_mss()
        
        if region:
            monitor = region
        else:
            monitor = mss_instance.monitors[1]
        
        screenshot = mss_instance.grab(monitor)
        img = np.frombuffer(screenshot.rgb, dtype=np.uint8)
        img = img.reshape((screenshot.height, screenshot.width, 3))
        img = img[:, :, ::-1].copy()
        
        return img

    def get_monitors(self) -> list:
        return self._get_mss().monitors

    def close(self) -> None:
        if hasattr(self._local, 'mss') and self._local.mss:
            self._local.mss.close()
            self._local.mss = None
