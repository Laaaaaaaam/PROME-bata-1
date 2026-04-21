"""
认知视图 - 三环循环 + 蒸馏管线 + 技能学习可视化

遵循 macOS HIG 流式状态卡片设计规范。
"""
import sys
import logging
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import ttk
    TK_AVAILABLE = True
except ImportError:
    TK_AVAILABLE = False


class CognitiveViewWidget(ttk.Frame):
    """认知视图：三环循环 / 蒸馏管线 / 技能学习"""

    def __init__(self, parent, screen_adapter=None, **kwargs):
        super().__init__(parent, **kwargs)
        self._screen_adapter = screen_adapter
        self._setup_ui()

    def _setup_ui(self) -> None:
        lc = self._get_layout_config()
        font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=lc.item_spacing, pady=lc.half_spacing)

        self._create_loop_tab(notebook, font_family, lc)
        self._create_distill_tab(notebook, font_family, lc)
        self._create_skills_tab(notebook, font_family, lc)

    def _create_loop_tab(self, notebook, font_family, lc) -> None:
        loop_frame = ttk.Frame(notebook)
        notebook.add(loop_frame, text="三环循环")

        self._loop_status = {}
        for phase_name, emoji in [("Inner Loop", "🔄"), ("Middle Loop", "🔬"), ("Outer Loop", "🧪")]:
            card = ttk.LabelFrame(loop_frame, text=f"{emoji} {phase_name}", padding=lc.half_spacing)
            card.pack(fill=tk.X, padx=lc.half_spacing, pady=lc.half_spacing)

            info_var = tk.StringVar(value="等待触发")
            ttk.Label(card, textvariable=info_var, font=(font_family, lc.font_size_body)).pack(fill=tk.X, anchor=tk.W, padx=lc.half_spacing, pady=lc.half_spacing)
            self._loop_status[phase_name] = {"var": info_var, "frame": card}

    def _create_distill_tab(self, notebook, font_family, lc) -> None:
        distill_frame = ttk.Frame(notebook)
        notebook.add(distill_frame, text="蒸馏管线")

        self._distill_cards = {}
        stages = [
            ("L0 → L1", "STATE_EXPLORED_ROOM"),
            ("L1 → L2", "GAME_SESSION_END"),
            ("L2 → L3", "GAME_SESSION_END"),
            ("Heartbeat", "定时积压检查"),
            ("confidence_decay", "知识回收"),
        ]
        for stage_name, trigger in stages:
            card = ttk.LabelFrame(distill_frame, text=stage_name, padding=lc.half_spacing)
            card.pack(fill=tk.X, padx=lc.half_spacing, pady=lc.half_spacing)

            ttk.Label(card, text=f"触发条件: {trigger}", font=(font_family, lc.font_size_caption), foreground="gray").pack(fill=tk.X, padx=lc.half_spacing)

            status_var = tk.StringVar(value="等待事件")
            ttk.Label(card, textvariable=status_var, font=(font_family, lc.font_size_body)).pack(fill=tk.X, padx=lc.half_spacing, pady=lc.half_spacing)
            self._distill_cards[stage_name] = {"var": status_var, "frame": card}

    def _create_skills_tab(self, notebook, font_family, lc) -> None:
        skills_frame = ttk.Frame(notebook)
        notebook.add(skills_frame, text="技能学习")

        columns = ("name", "hash", "status", "time")
        self._skill_tree = ttk.Treeview(skills_frame, columns=columns, show="headings", height=10)
        for col, text, width in [("name", "技能名称", 150), ("hash", "代码哈希", 120), ("status", "状态", 80), ("time", "学习时间", 150)]:
            self._skill_tree.heading(col, text=text)
            self._skill_tree.column(col, width=width, minwidth=80)
        self._skill_tree.pack(fill=tk.BOTH, expand=True, padx=lc.half_spacing, pady=lc.half_spacing)

    def update_loop_status(self, phase: str, message: str) -> None:
        if phase in self._loop_status:
            self._loop_status[phase]["var"].set(message)

    def update_distill_status(self, stage: str, message: str) -> None:
        if stage in self._distill_cards:
            self._distill_cards[stage]["var"].set(message)

    def add_skill(self, name: str, code_hash: str = "N/A") -> None:
        t = time.strftime("%H:%M:%S")
        self._skill_tree.insert("", tk.END, values=(name, code_hash[:10], "已注册", t))

    def _get_layout_config(self):
        if self._screen_adapter:
            return self._screen_adapter.layout_config
        return type('LC', (), {
            "item_spacing": 12, "half_spacing": 6,
            "font_size_heading": 18, "font_size_body": 14, "font_size_caption": 12,
        })()
