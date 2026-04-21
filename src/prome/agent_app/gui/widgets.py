"""
GUI组件

提供各种UI组件
"""

from typing import Any, Callable, Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import ttk, scrolledtext
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False


class TaskInputWidget(ttk.Frame):
    """任务输入组件"""
    
    def __init__(
        self,
        parent,
        template_manager=None,
        on_submit: Optional[Callable] = None,
    ):
        super().__init__(parent)
        
        self.template_manager = template_manager
        self._on_submit = on_submit
        
        self._create_widgets()
    
    def _create_widgets(self) -> None:
        template_frame = ttk.LabelFrame(self, text="任务模板")
        template_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.template_var = tk.StringVar()
        
        if self.template_manager:
            templates = self.template_manager.list_templates()
            template_names = ["无"] + [t.name for t in templates]
            
            template_combo = ttk.Combobox(
                template_frame,
                textvariable=self.template_var,
                values=template_names,
                state="readonly",
            )
            template_combo.pack(fill=tk.X, padx=5, pady=5)
            template_combo.set("无")
            
            self._template_map = {t.name: t.template_id for t in templates}
        
        input_frame = ttk.LabelFrame(self, text="任务描述")
        input_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.text_input = scrolledtext.ScrolledText(
            input_frame,
            wrap=tk.WORD,
            height=10,
        )
        self.text_input.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        button_frame = ttk.Frame(self)
        button_frame.pack(fill=tk.X, padx=5, pady=5)
        
        clear_btn = ttk.Button(button_frame, text="清空", command=self._clear)
        clear_btn.pack(side=tk.RIGHT, padx=5)
        
        submit_btn = ttk.Button(button_frame, text="提交", command=self._submit)
        submit_btn.pack(side=tk.RIGHT)
    
    def _clear(self) -> None:
        self.text_input.delete(1.0, tk.END)
        self.template_var.set("无")
    
    def _submit(self) -> None:
        text = self.text_input.get(1.0, tk.END).strip()
        
        if not text:
            return
        
        template_id = None
        if self.template_manager and self.template_var.get() != "无":
            template_id = self._template_map.get(self.template_var.get())
        
        if self._on_submit:
            self._on_submit(text, template_id)


class ExecutionMonitorWidget(ttk.Frame):
    """执行监控组件"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self._create_widgets()
    
    def _create_widgets(self) -> None:
        status_frame = ttk.LabelFrame(self, text="执行状态")
        status_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.status_var = tk.StringVar(value="等待任务")
        status_label = ttk.Label(status_frame, textvariable=self.status_var)
        status_label.pack(padx=5, pady=5)
        
        progress_frame = ttk.LabelFrame(self, text="进度")
        progress_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
        )
        self.progress_bar.pack(fill=tk.X, padx=5, pady=5)
        
        self.progress_label = ttk.Label(progress_frame, text="0%")
        self.progress_label.pack(padx=5)
        
        log_frame = ttk.LabelFrame(self, text="执行日志")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def update_progress(self, progress) -> None:
        self.progress_var.set(progress.percent)
        self.progress_label.config(text=f"{progress.percent:.1f}%")
        self.status_var.set(f"步骤 {progress.current}/{progress.total}")
    
    def add_log(self, message: str) -> None:
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def clear(self) -> None:
        self.progress_var.set(0)
        self.progress_label.config(text="0%")
        self.status_var.set("等待任务")
        
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)


class FeedbackWidget(ttk.Frame):
    """过程反馈组件"""
    
    def __init__(self, parent):
        super().__init__(parent)
        
        self._create_widgets()
    
    def _create_widgets(self) -> None:
        plan_frame = ttk.LabelFrame(self, text="操作方案")
        plan_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.plan_text = scrolledtext.ScrolledText(
            plan_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.plan_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        result_frame = ttk.LabelFrame(self, text="执行结果")
        result_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.result_text = scrolledtext.ScrolledText(
            result_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.result_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def update_step(self, step) -> None:
        status_map = {
            "pending": "⏳",
            "running": "🔄",
            "success": "✅",
            "failed": "❌",
            "skipped": "⏭️",
        }
        
        icon = status_map.get(step.status.value, "❓")
        
        self.plan_text.config(state=tk.NORMAL)
        self.plan_text.insert(tk.END, f"{icon} 步骤 {step.step_id}: {step.operation}\n")
        self.plan_text.insert(tk.END, f"   目标: {step.target}\n")
        self.plan_text.insert(tk.END, f"   预期: {step.expected_result}\n\n")
        self.plan_text.see(tk.END)
        self.plan_text.config(state=tk.DISABLED)
    
    def show_result(self, result) -> None:
        from ..feedback.presenter import ResultPresenter
        
        presenter = ResultPresenter()
        text = presenter.present(result, "text")
        
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        self.result_text.insert(tk.END, text)
        self.result_text.config(state=tk.DISABLED)
    
    def clear(self) -> None:
        self.plan_text.config(state=tk.NORMAL)
        self.plan_text.delete(1.0, tk.END)
        self.plan_text.config(state=tk.DISABLED)
        
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        self.result_text.config(state=tk.DISABLED)


class ControlPanelWidget(ttk.Frame):
    """控制面板组件"""
    
    def __init__(
        self,
        parent,
        on_start: Optional[Callable] = None,
        on_pause: Optional[Callable] = None,
        on_resume: Optional[Callable] = None,
        on_stop: Optional[Callable] = None,
    ):
        super().__init__(parent)
        
        self._on_start = on_start
        self._on_pause = on_pause
        self._on_resume = on_resume
        self._on_stop = on_stop
        
        self._create_widgets()
        self.set_state("idle")
    
    def _create_widgets(self) -> None:
        control_frame = ttk.LabelFrame(self, text="执行控制")
        control_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.start_btn = ttk.Button(
            control_frame,
            text="▶ 开始",
            command=self._on_start,
        )
        self.start_btn.pack(fill=tk.X, padx=5, pady=2)
        
        self.pause_btn = ttk.Button(
            control_frame,
            text="⏸ 暂停",
            command=self._on_pause,
        )
        self.pause_btn.pack(fill=tk.X, padx=5, pady=2)
        
        self.resume_btn = ttk.Button(
            control_frame,
            text="▶ 继续",
            command=self._on_resume,
        )
        self.resume_btn.pack(fill=tk.X, padx=5, pady=2)
        
        self.stop_btn = ttk.Button(
            control_frame,
            text="⏹ 停止",
            command=self._on_stop,
        )
        self.stop_btn.pack(fill=tk.X, padx=5, pady=2)
        
        info_frame = ttk.LabelFrame(self, text="任务信息")
        info_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.info_text = scrolledtext.ScrolledText(
            info_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
            height=10,
        )
        self.info_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def set_state(self, state: str) -> None:
        if state == "idle":
            self.start_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.DISABLED)
            self.resume_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.DISABLED)
        
        elif state == "ready":
            self.start_btn.config(state=tk.NORMAL)
            self.pause_btn.config(state=tk.DISABLED)
            self.resume_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.DISABLED)
        
        elif state == "running":
            self.start_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.NORMAL)
            self.resume_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
        
        elif state == "paused":
            self.start_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.DISABLED)
            self.resume_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.NORMAL)
        
        elif state in ["completed", "stopped", "failed"]:
            self.start_btn.config(state=tk.DISABLED)
            self.pause_btn.config(state=tk.DISABLED)
            self.resume_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.DISABLED)
    
    def update_info(self, info: Dict[str, Any]) -> None:
        import json
        
        self.info_text.config(state=tk.NORMAL)
        self.info_text.delete(1.0, tk.END)
        self.info_text.insert(tk.END, json.dumps(info, indent=2, ensure_ascii=False))
        self.info_text.config(state=tk.DISABLED)
