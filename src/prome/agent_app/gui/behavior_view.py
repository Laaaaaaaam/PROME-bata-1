"""
行为视图 - Actor 操作日志 / 沙盒评估结果
"""
import sys
import logging
import time
from typing import Any, Dict

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import ttk
    TK_AVAILABLE = True
except ImportError:
    TK_AVAILABLE = False


class BehaviorViewWidget(ttk.Frame):
    """行为视图"""

    def __init__(self, parent, screen_adapter=None, **kwargs):
        super().__init__(parent, **kwargs)
        self._screen_adapter = screen_adapter
        self._setup_ui()

    def _setup_ui(self) -> None:
        lc = self._get_layout_config()
        font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=lc.item_spacing, pady=lc.half_spacing)

        self._create_actor_tab(notebook, font_family, lc)
        self._create_sandbox_tab(notebook, font_family, lc)

    def _create_actor_tab(self, parent, font_family, lc) -> None:
        frame = ttk.Frame(parent)
        parent.add(frame, text="Actor 操作")

        columns = ("action", "params", "result", "timestamp")
        self._actor_tree = ttk.Treeview(frame, columns=columns, show="headings", height=15)
        for col, text, width in [("action", "操作", 120), ("params", "参数", 200), ("result", "结果", 80), ("timestamp", "时间", 150)]:
            self._actor_tree.heading(col, text=text)
            self._actor_tree.column(col, width=width, minwidth=60)
        self._actor_tree.pack(fill=tk.BOTH, expand=True, padx=lc.half_spacing, pady=lc.half_spacing)

    def _create_sandbox_tab(self, parent, font_family, lc) -> None:
        frame = ttk.Frame(parent)
        parent.add(frame, text="沙盒评估")

        columns = ("hypothesis", "score", "threshold", "status", "timestamp")
        self._sandbox_tree = ttk.Treeview(frame, columns=columns, show="headings", height=15)
        for col, text, width in [("hypothesis", "假设", 200), ("score", "评分", 80), ("threshold", "阈值", 80), ("status", "状态", 80), ("timestamp", "时间", 150)]:
            self._sandbox_tree.heading(col, text=text)
            self._sandbox_tree.column(col, width=width, minwidth=60)
        self._sandbox_tree.pack(fill=tk.BOTH, expand=True, padx=lc.half_spacing, pady=lc.half_spacing)

    def add_actor_action(self, action: str, params: str, success: bool) -> None:
        t = time.strftime("%H:%M:%S")
        self._actor_tree.insert("", tk.END, values=(action, params, "成功" if success else "失败", t))

    def add_sandbox_eval(self, hypothesis: str, score: float, threshold: float, passed: bool) -> None:
        t = time.strftime("%H:%M:%S")
        self._sandbox_tree.insert("", tk.END, values=(hypothesis[:40], f"{score:.2f}", f"{threshold:.2f}", "通过" if passed else "未通过", t))

    def _get_layout_config(self):
        if self._screen_adapter:
            return self._screen_adapter.layout_config
        return type('LC', (), {
            "item_spacing": 12, "half_spacing": 6,
            "font_size_heading": 18, "font_size_body": 14, "font_size_caption": 12,
        })()
