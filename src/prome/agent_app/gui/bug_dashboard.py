"""
Bug 仪表盘视图

展示已知 Bug 与技术债务的实时状态追踪面板。
遵循 macOS HIG 流式状态卡片设计规范。
"""
import sys
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import ttk
    TK_AVAILABLE = True
except ImportError:
    TK_AVAILABLE = False


KNOWN_BUGS = [
    {"id": 1, "location": "controller.py:333", "desc": "planner.select() 缺少 await，返回 coroutine 对象", "severity": "critical"},
    {"id": 2, "location": "sandbox/simulator.py", "desc": "run_hypothesis() 硬编码成功计数", "severity": "critical"},
    {"id": 3, "location": "memory/manager.py", "desc": "query_graph_attribution() 返回硬编码 dummy 数据", "severity": "medium"},
    {"id": 4, "location": "core/unified_memory.py", "desc": "大量使用 hasattr 替代 Protocol 接口约束", "severity": "medium"},
    {"id": 5, "location": "core/unified_engine.py", "desc": "_perceive() 未传入 state 参数，state 信息被丢弃", "severity": "medium"},
    {"id": 6, "location": "core/unified_engine.py", "desc": "三种执行模式行为完全相同", "severity": "medium"},
    {"id": 7, "location": "llm/provider.py", "desc": "使用 deprecated asyncio.get_event_loop()", "severity": "low"},
    {"id": 8, "location": "perception/pipeline.py", "desc": "单例实现非线程安全；fallback_mode 不可恢复", "severity": "low"},
    {"id": 9, "location": "distillation/engine.py", "desc": "subscribe_sync 注册 async 回调", "severity": "low"},
    {"id": 10, "location": "loops/orchestrator.py", "desc": "store_hypothesis() 被重复调用", "severity": "low"},
]

SEVERITY_COLORS = {
    "critical": ("#FF453A", "#FFFFFF"),
    "medium": ("#FF9F0A", "#FFFFFF"),
    "low": ("#30D158", "#FFFFFF"),
}

SEVERITY_LABELS = {
    "critical": "🔴 高",
    "medium": "🟡 中",
    "low": "🟢 低",
}


class BugDashboardWidget(ttk.Frame):
    """Bug 仪表盘视图"""

    def __init__(self, parent, screen_adapter=None, **kwargs):
        super().__init__(parent, **kwargs)
        self._screen_adapter = screen_adapter
        self._bug_cards: Dict[int, ttk.Frame] = {}
        self._bug_status: Dict[int, str] = {b["id"]: "unfixed" for b in KNOWN_BUGS}
        self._setup_ui()

    def _setup_ui(self) -> None:
        lc = self._get_layout_config()
        font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"

        toolbar = ttk.Frame(self)
        toolbar.pack(fill=tk.X, padx=lc.item_spacing, pady=lc.half_spacing)

        ttk.Label(toolbar, text="已知 Bug 追踪", font=(font_family, lc.font_size_heading, "bold")).pack(side=tk.LEFT)

        self._filter_var = tk.StringVar(value="all")
        filter_combo = ttk.Combobox(
            toolbar,
            textvariable=self._filter_var,
            values=["全部", "🔴 高", "🟡 中", "🟢 低"],
            state="readonly",
            width=8,
            font=(font_family, lc.font_size_caption),
        )
        filter_combo.pack(side=tk.RIGHT)
        filter_combo.bind("<<ComboboxSelected>>", lambda e: self._apply_filter())

        ttk.Separator(self, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=lc.item_spacing, pady=lc.half_spacing)

        self._cards_frame = ttk.Frame(self)
        self._cards_frame.pack(fill=tk.BOTH, expand=True, padx=lc.item_spacing, pady=lc.half_spacing)

        canvas = tk.Canvas(self._cards_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self._cards_frame, orient="vertical", command=canvas.yview)
        self._scrollable_frame = ttk.Frame(canvas)

        self._scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.create_window((0, 0), window=self._scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self._canvas = canvas
        self._create_bug_cards()

    def _create_bug_cards(self) -> None:
        for bug in KNOWN_BUGS:
            card = self._create_single_bug_card(bug)
            self._bug_cards[bug["id"]] = card
            card.pack(fill=tk.X, pady=4)

    def _create_single_bug_card(self, bug: Dict) -> ttk.Frame:
        card = ttk.Frame(self._scrollable_frame)
        card._bug_id = bug["id"]
        card._severity = bug["severity"]

        lc = self._get_layout_config()
        font_body = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"

        header = ttk.Frame(card)
        header.pack(fill=tk.X, padx=lc.half_spacing, pady=lc.half_spacing)

        sev_label = ttk.Label(
            header,
            text=SEVERITY_LABELS[bug["severity"]],
            font=(font_body, lc.font_size_caption),
        )
        sev_label.pack(side=tk.LEFT, padx=(0, lc.half_spacing))

        id_label = ttk.Label(
            header,
            text=f"Bug #{bug['id']}",
            font=(font_body, lc.font_size_body, "bold"),
        )
        id_label.pack(side=tk.LEFT)

        loc_label = ttk.Label(
            header,
            text=bug["location"],
            font=(font_body, lc.font_size_caption),
            foreground="gray",
        )
        loc_label.pack(side=tk.RIGHT)

        desc_frame = ttk.Frame(card)
        desc_frame.pack(fill=tk.X, padx=lc.half_spacing, pady=(0, lc.half_spacing))

        desc_label = ttk.Label(
            desc_frame,
            text=bug["desc"],
            font=(font_body, lc.font_size_body),
            wraplength=500,
            justify=tk.LEFT,
        )
        desc_label.pack(fill=tk.X, anchor=tk.W)

        status_frame = ttk.Frame(card)
        status_frame.pack(fill=tk.X, padx=lc.half_spacing, pady=(0, lc.half_spacing))

        status_label = ttk.Label(
            status_frame,
            text="状态: 未修复",
            font=(font_body, lc.font_size_caption),
        )
        status_label.pack(side=tk.LEFT)
        card._status_label = status_label

        ttk.Separator(self._scrollable_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=lc.half_spacing, pady=2)

        return card

    def update_bug_status(self, bug_id: int, status: str, error_msg: Optional[str] = None) -> None:
        if bug_id not in self._bug_cards:
            return
        self._bug_status[bug_id] = status
        card = self._bug_cards[bug_id]
        status_label = card._status_label
        status_texts = {"unfixed": "未修复", "triggered": f"已触发: {error_msg or ''}", "fixed": "已修复"}
        status_label.configure(text=f"状态: {status_texts.get(status, status)}")

    def _apply_filter(self) -> None:
        filter_val = self._filter_var.get()
        severity_map = {"全部": "all", "🔴 高": "critical", "🟡 中": "medium", "🟢 低": "low"}
        target = severity_map.get(filter_val, "all")

        for card in self._bug_cards.values():
            if target == "all" or card._severity == target:
                card.pack(fill=tk.X, pady=4)
            else:
                card.pack_forget()

    def _get_layout_config(self):
        if self._screen_adapter:
            return self._screen_adapter.layout_config
        return type('LC', (), {
            "item_spacing": 12, "half_spacing": 6,
            "font_size_heading": 18, "font_size_body": 14, "font_size_caption": 12,
        })()
