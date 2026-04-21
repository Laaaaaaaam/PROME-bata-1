"""
记忆视图 - 状态图浏览器 / 日志查看器 / 知识层级展示
"""
import sys
import logging
import time
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import ttk
    TK_AVAILABLE = True
except ImportError:
    TK_AVAILABLE = False


class MemoryViewWidget(ttk.Frame):
    """记忆视图"""

    def __init__(self, parent, screen_adapter=None, **kwargs):
        super().__init__(parent, **kwargs)
        self._screen_adapter = screen_adapter
        self._setup_ui()

    def _setup_ui(self) -> None:
        lc = self._get_layout_config()
        font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=lc.item_spacing, pady=lc.half_spacing)

        self._create_state_graph_tab(notebook, font_family, lc)
        self._create_log_tab(notebook, font_family, lc)
        self._create_knowledge_tab(notebook, font_family, lc)

    def _create_state_graph_tab(self, parent, font_family, lc) -> None:
        frame = ttk.Frame(parent)
        parent.add(frame, text="状态图")

        ttk.Label(frame, text="状态图浏览器（待接入 world_state 模块）", font=(font_family, lc.font_size_body)).pack(pady=lc.section_spacing)

        columns = ("state_id", "env", "visited", "created_at")
        self._state_tree = ttk.Treeview(frame, columns=columns, show="headings", height=12)
        for col, text, width in [("state_id", "状态ID", 150), ("env", "环境", 200), ("visited", "访问次数", 80), ("created_at", "创建时间", 150)]:
            self._state_tree.heading(col, text=text)
            self._state_tree.column(col, width=width, minwidth=60)
        self._state_tree.pack(fill=tk.BOTH, expand=True, padx=lc.half_spacing, pady=lc.half_spacing)

    def _create_log_tab(self, parent, font_family, lc) -> None:
        frame = ttk.Frame(parent)
        parent.add(frame, text="执行日志")

        columns = ("log_id", "action", "success", "timestamp")
        self._log_tree = ttk.Treeview(frame, columns=columns, show="headings", height=12)
        for col, text, width in [("log_id", "日志ID", 120), ("action", "动作", 200), ("success", "成功", 60), ("timestamp", "时间", 150)]:
            self._log_tree.heading(col, text=text)
            self._log_tree.column(col, width=width, minwidth=60)
        self._log_tree.pack(fill=tk.BOTH, expand=True, padx=lc.half_spacing, pady=lc.half_spacing)

    def _create_knowledge_tab(self, parent, font_family, lc) -> None:
        frame = ttk.Frame(parent)
        parent.add(frame, text="知识层级")

        for level, name in [("L1", "房间级知识"), ("L2", "会话级知识"), ("L3", "跨会话知识")]:
            card = ttk.LabelFrame(frame, text=f"{level} - {name}", padding=lc.half_spacing)
            card.pack(fill=tk.X, padx=lc.half_spacing, pady=lc.half_spacing)

            status_var = tk.StringVar(value="等待蒸馏")
            ttk.Label(card, textvariable=status_var, font=(font_family, lc.font_size_body)).pack(fill=tk.X, padx=lc.half_spacing, pady=lc.half_spacing)
            card._status_var = status_var

        self._knowledge_cards = {c.winfo_name(): c for c in frame.winfo_children() if hasattr(c, '_status_var')}
        self._knowledge_cards = {}

    def add_log_entry(self, log_id: str, action: str, success: bool) -> None:
        t = time.strftime("%H:%M:%S")
        self._log_tree.insert("", tk.END, values=(log_id[:10], action, "是" if success else "否", t))

    def add_state_entry(self, state_id: str, env: str, visited: int) -> None:
        t = time.strftime("%H:%M:%S")
        self._state_tree.insert("", tk.END, values=(state_id[:12], env, visited, t))

    def _get_layout_config(self):
        if self._screen_adapter:
            return self._screen_adapter.layout_config
        return type('LC', (), {
            "item_spacing": 12, "half_spacing": 6, "section_spacing": 16,
            "font_size_heading": 18, "font_size_body": 14, "font_size_caption": 12,
        })()
