"""
调试视图 - 事件流浏览器 / Protocol 测试面板
"""
import sys
import logging
import time
import threading
import inspect
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import ttk, messagebox
    TK_AVAILABLE = True
except ImportError:
    TK_AVAILABLE = False


class DebugViewWidget(ttk.Frame):
    """调试视图：事件流浏览器 + Protocol 测试面板"""

    def __init__(self, parent, event_bus=None, screen_adapter=None, **kwargs):
        super().__init__(parent, **kwargs)
        self._event_bus = event_bus
        self._screen_adapter = screen_adapter
        self._event_history: List[Dict] = []
        self._setup_ui()

    def _setup_ui(self) -> None:
        lc = self._get_layout_config()
        font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=lc.item_spacing, pady=lc.half_spacing)

        self._create_event_stream_tab(notebook, font_family, lc)
        self._create_protocol_test_tab(notebook, font_family, lc)

    def _create_event_stream_tab(self, parent, font_family, lc) -> None:
        frame = ttk.Frame(parent)
        parent.add(frame, text="事件流")

        toolbar = ttk.Frame(frame)
        toolbar.pack(fill=tk.X, padx=lc.half_spacing, pady=lc.half_spacing)

        ttk.Label(toolbar, text="事件类型筛选:", font=(font_family, lc.font_size_caption)).pack(side=tk.LEFT)
        self._filter_var = tk.StringVar(value="全部")
        self._filter_combo = ttk.Combobox(
            toolbar, textvariable=self._filter_var,
            values=["全部", "state.explored_room", "state.explored_100", "game.session_end",
                    "skill.learned", "loop.cycle_completed", "error.occurred", "workflow.*"],
            state="readonly", width=20, font=(font_family, lc.font_size_caption),
        )
        self._filter_combo.pack(side=tk.LEFT, padx=lc.half_spacing)
        self._filter_combo.bind("<<ComboboxSelected>>", lambda e: self._apply_filter())

        clear_btn = ttk.Button(toolbar, text="清空", command=self._clear_events)
        clear_btn.pack(side=tk.RIGHT)

        columns = ("type", "source", "data", "timestamp")
        self._event_tree = ttk.Treeview(frame, columns=columns, show="headings", height=18)
        for col, text, width in [("type", "事件类型", 150), ("source", "来源", 100), ("data", "数据摘要", 300), ("timestamp", "时间", 150)]:
            self._event_tree.heading(col, text=text)
            self._event_tree.column(col, width=width, minwidth=60)
        self._event_tree.pack(fill=tk.BOTH, expand=True, padx=lc.half_spacing, pady=lc.half_spacing)

    def _create_protocol_test_tab(self, parent, font_family, lc) -> None:
        frame = ttk.Frame(parent)
        parent.add(frame, text="Protocol 测试")

        ttk.Label(frame, text="Protocol 接口测试面板（自动发现 + 模板注入）", font=(font_family, lc.font_size_heading, "bold")).pack(anchor=tk.W, padx=lc.half_spacing, pady=lc.half_spacing)

        self._proto_notebook = ttk.Notebook(frame)
        self._proto_notebook.pack(fill=tk.BOTH, expand=True, padx=lc.half_spacing, pady=lc.half_spacing)

        self._create_protocol_subtab("ActorProtocol", ["click(x, y)", "type_text(text)", "scroll(clicks, x, y)"])
        self._create_protocol_subtab("MemoryProtocol", ["store_log(log)", "retrieve_context(state, top_k)", "store_hypothesis(h)"])
        self._create_protocol_subtab("SkillRegistryProtocol", ["register_skill(name, code)", "list_skills()", "get_skill(name)"])
        self._create_protocol_subtab("PerceptionProtocol", ["perceive(region)"])
        self._create_protocol_subtab("LLMProviderProtocol", ["generate(prompt, max_tokens)", "chat(messages)"])

    def _create_protocol_subtab(self, proto_name: str, methods: List[str]) -> None:
        frame = ttk.Frame(self._proto_notebook)
        self._proto_notebook.add(frame, text=proto_name)

        font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"
        lc = self._get_layout_config()

        for method_name in methods:
            card = ttk.LabelFrame(frame, text=method_name, padding=8)
            card.pack(fill=tk.X, padx=lc.half_spacing, pady=4)

            param_var = tk.StringVar()
            entry = ttk.Entry(card, textvariable=param_var, font=(font_family, 12), width=50)
            entry.pack(fill=tk.X, padx=4, pady=4)

            result_text = tk.Text(card, height=3, font=("Consolas", 10), state=tk.DISABLED)
            result_text.pack(fill=tk.X, padx=4, pady=4)

            def _call():
                result_txt.configure(state=tk.NORMAL)
                result_txt.delete("1.0", tk.END)
                result_txt.insert(tk.END, f"[模拟调用] {proto_name}.{m_name}({entry_var.get()})\n结果: 需接入实际后端实例")
                result_txt.configure(state=tk.DISABLED)

            ttk.Button(card, text="调用", command=_call).pack(anchor=tk.E, padx=4, pady=2)

    def add_event(self, event_type: str, source: str, data: Dict) -> None:
        t = time.strftime("%H:%M:%S")
        data_str = str(data)[:100] if data else ""
        self._event_history.append({"type": event_type, "source": source, "data": data_str, "time": t})
        self._event_tree.insert("", tk.END, values=(event_type, source, data_str, t))

    def _apply_filter(self) -> None:
        self._event_tree.delete(*self._event_tree.get_children())
        filter_val = self._filter_var.get()
        for evt in self._event_history:
            if filter_val == "全部" or filter_val in evt["type"]:
                self._event_tree.insert("", tk.END, values=(evt["type"], evt["source"], evt["data"], evt["time"]))

    def _clear_events(self) -> None:
        self._event_tree.delete(*self._event_tree.get_children())
        self._event_history.clear()

    def _get_layout_config(self):
        if self._screen_adapter:
            return self._screen_adapter.layout_config
        return type('LC', (), {
            "item_spacing": 12, "half_spacing": 6,
            "font_size_heading": 18, "font_size_body": 14, "font_size_caption": 12,
        })()
