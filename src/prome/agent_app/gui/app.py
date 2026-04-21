"""
GUI应用程序主文件（macOS 风格重构版 + 屏幕适配 + 事件驱动扩展）

完全遵循 Apple Human Interface Guidelines (HIG) 设计规范
支持 macOS 26 Tahoe Liquid Glass 设计风格
支持不同尺寸屏幕的响应式布局

重构内容：
- Split View 布局（侧边栏 + 主内容区）
- macOS 标准工具栏
- SF Pro 字体 + 8pt 间距系统
- 系统配色方案（亮色/暗色模式）
- 屏幕自适应（DPI感知、响应式布局）
- 事件驱动架构（UnifiedEventBus 订阅）
- 分层可见性（浅层用户视图 + 深层开发者视图）
- 认知视图（三环循环/蒸馏管线/技能学习）
- 记忆视图（状态图/日志/知识层级）
- Bug 仪表盘（已知 Bug 追踪）
- 调试视图（事件流浏览器/Protocol 测试面板）
"""

import threading
import sys
import time
from typing import Any, Callable, Dict, Optional, List
import logging
import queue
from pathlib import Path

from ..core.config import AgentConfig, get_agent_config
from ..core.types import (
    TaskDescription,
    TaskStatus,
    ControlCommand,
    ExecutionResult,
    ProgressInfo,
)
from ..core.workflow_engine import WorkflowEngine
from ..core.state_manager import StateManager
from ..input.parser import TaskParser
from ..input.validator import TaskValidator
from ..input.templates import TemplateManager, get_template_manager
from ..feedback.presenter import ResultPresenter
from ..monitor.logger import ExecutionLogger

from .widgets import (
    TaskInputWidget,
    ExecutionMonitorWidget,
    FeedbackWidget,
    ControlPanelWidget,
)
from .yolo_widgets import YOLOMainWidget
from .themes import ThemeManager, get_theme_manager
from .macos_theme import get_macos_theme_manager, MacOSThemeManager, MACOS_SPACING, MACOS_FONTS
from .macos_widgets import MacOSSidebar, MacOSToolbar, MacOSSearchField, MacOSTable, MacOSStatusBar
from .screen_adapter import get_screen_adapter, ScreenAdapter

# 新增改进模块
from .message_handler import SafeMessageHandler
from .state_manager import UnifiedStateManager, AppState, StateChangeEvent
from .task_manager import TaskManager, TaskPriority as TMPriority, TaskStatus as TMStatus
from .task_widgets import TaskQueueWidget, TaskHistoryWidget
from .config_editor import ConfigEditorWidget
from .event_subscriber import GuiEventSubscriber
from .bug_dashboard import BugDashboardWidget
from .cognitive_view import CognitiveViewWidget
from .memory_view import MemoryViewWidget
from .behavior_view import BehaviorViewWidget
from .debug_view import DebugViewWidget

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False
    logger.warning("tkinter未安装，GUI不可用")


class ViewLevel:
    """视图层级枚举"""
    USER = "user"
    DEVELOPER = "developer"


class MacOSApplication:
    """
    macOS 风格 GUI 应用程序
    
    遵循 Apple Human Interface Guidelines 设计规范
    支持屏幕自适应和响应式布局
    """
    
    SHALLOW_ITEMS = [
        {"id": "tasks", "name": "任务", "icon": "📋", "view": "tasks"},
        {"id": "monitor", "name": "监控", "icon": "📊", "view": "monitor"},
        {"id": "feedback", "name": "反馈", "icon": "💬", "view": "feedback"},
        {"id": "history", "name": "历史", "icon": "📜", "view": "history"},
        {"id": "yolo", "name": "YOLO训练", "icon": "🎯", "view": "yolo"},
        {"id": "settings", "name": "设置", "icon": "⚙️", "view": "settings"},
    ]
    
    DEEP_ITEMS = [
        {"id": "cognitive", "name": "认知", "icon": "🧠", "view": "cognitive"},
        {"id": "memory", "name": "记忆", "icon": "💾", "view": "memory"},
        {"id": "bug_dashboard", "name": "Bug 仪表盘", "icon": "🐛", "view": "bug_dashboard"},
        {"id": "debug", "name": "调试", "icon": "🔧", "view": "debug"},
    ]
    
    def __init__(self, config: Optional[AgentConfig] = None):
        if not TKINTER_AVAILABLE:
            raise RuntimeError("tkinter未安装，无法启动GUI")
        
        self.screen_adapter = get_screen_adapter()
        logger.info(f"屏幕适配信息:\n{self.screen_adapter.print_screen_info()}")
        
        self.config = config or get_agent_config()
        
        self.state_manager = StateManager(
            checkpoint_dir=self.config.error_handling.checkpoint_dir
        )
        self.workflow_engine = WorkflowEngine(
            config=self.config,
            state_manager=self.state_manager,
        )
        self.parser = TaskParser()
        self.validator = TaskValidator()
        self.template_manager = get_template_manager()
        self.presenter = ResultPresenter()
        self.logger = ExecutionLogger(self.config)
        self.theme_manager = get_theme_manager()
        self.macos_theme_manager = get_macos_theme_manager()
        
        self.gui_state_manager = UnifiedStateManager()
        
        checkpoint_dir = getattr(self.config.error_handling, 'checkpoint_dir', 'data/checkpoints')
        storage_path = str(Path(checkpoint_dir) / "task_history.json")
        self.task_manager = TaskManager(storage_path=storage_path)
        
        self._root: Optional[tk.Tk] = None
        self._current_task_id = None
        self._message_queue = queue.Queue()
        self._update_scheduled = False
        self._current_view = "tasks"
        self._message_handler: Optional[SafeMessageHandler] = None
        
        # 响应式布局相关
        self._resize_timer = None
        self._current_layout_config = None
        self._sidebar_visible = not self.screen_adapter.should_hide_sidebar_by_default()
        
        self._view_level = ViewLevel.USER
        self._sidebar_items: list = []
        
        self._setup_macos_window()
        self._setup_ui()
        self._setup_callbacks()
        self._init_message_handler()
        self._setup_state_listeners()
        self._init_event_subscriber()
        self._bind_resize_events()
    
    def _setup_macos_window(self) -> None:
        """设置 macOS 风格窗口（带屏幕自适应）"""
        if not TKINTER_AVAILABLE:
            return
        
        self._root = tk.Tk()
        
        # 使用 ScreenAdapter 计算的窗口尺寸
        wc = self.screen_adapter.window_config
        self._root.title("任务管理")
        self._root.geometry(self.screen_adapter.get_geometry_string())
        self._root.minsize(wc.min_width, wc.min_height)
        
        # macOS 风格
        if sys.platform == "darwin":
            pass
        
        # DPI 感知（Windows）
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                logger.debug("DPI感知设置失败", exc_info=True)
        
        system_theme = self.macos_theme_manager.detect_system_theme()
        self.config.ui.theme = system_theme
        self._apply_macos_theme(system_theme)
    
    def _apply_macos_theme(self, theme_name: str) -> None:
        """应用 macOS 风格主题"""
        theme = self.macos_theme_manager.get_theme(theme_name)
        if not theme:
            return
        
        self._root.configure(bg=theme["bg"])
        
        style = ttk.Style()
        style.theme_use('clam')
        
        for widget_name, widget_style in theme.get("styles", {}).items():
            style.configure(widget_name, **widget_style)
        
        # 应用 DPI 感知的字体大小
        self._apply_dpi_fonts(style, theme)
        
        # macOS 特定样式
        style.configure("MacOS.TFrame", background=theme.get("content_bg", theme["bg"]))
        style.configure("Sidebar.TFrame", background=theme.get("sidebar_bg", theme["bg"]))
        style.configure("Toolbar.TFrame", background=theme.get("toolbar_bg", theme["bg"]))
        style.configure("Statusbar.TFrame", background=theme.get("toolbar_bg", theme["bg"]))
    
    def _apply_dpi_fonts(self, style: ttk.Style, theme: Dict) -> None:
        """应用 DPI 感知的字体配置"""
        lc = self.screen_adapter.layout_config
        
        # 基础字体配置
        base_font = ("Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text", lc.font_size_body)
        caption_font = ("Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text", lc.font_size_caption)
        heading_font = ("Microsoft YaHei" if sys.platform == "win32" else "SF Pro Display", lc.font_size_heading, "bold")
        
        style.configure("TLabel", font=base_font)
        style.configure("TButton", font=base_font)
        style.configure("TEntry", font=base_font)
        style.configure("TCheckbutton", font=base_font)
        style.configure("TLabelframe.Label", font=heading_font)
        style.configure("TNotebook.Tab", font=caption_font)
        
        # Treeview 使用基础字体，确保与内容匹配
        style.configure("Treeview", font=base_font, rowheight=lc.font_size_body + 8)
        style.configure("Treeview.Heading", font=base_font)
    
    def _setup_ui(self) -> None:
        """设置主界面"""
        self._create_split_view()
        self._create_macos_status_bar()
        self._create_macos_menu()
        self._root.protocol("WM_DELETE_WINDOW", self._on_close)
    
    def _create_split_view(self) -> None:
        """创建 Split View 布局（响应式）"""
        wc = self.screen_adapter.window_config
        
        main_paned = ttk.PanedWindow(self._root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        # 左侧：侧边栏
        self._sidebar = ttk.Frame(main_paned, style="Sidebar.TFrame", width=wc.sidebar_width)
        self._sidebar.pack_propagate(False)
        main_paned.add(self._sidebar, weight=1)
        
        # 右侧：主内容区
        content_frame = ttk.Frame(main_paned, style="MacOS.TFrame")
        main_paned.add(content_frame, weight=3)
        
        self._create_sidebar()
        self._create_content_area(content_frame)
    
    def _create_sidebar(self) -> None:
        """创建 macOS 风格侧边栏（响应式 + 分层可见性）"""
        lc = self.screen_adapter.layout_config
        
        font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Display"
        
        sidebar_title = ttk.Label(
            self._sidebar,
            text="PROME",
            font=(font_family, lc.font_size_heading, "bold"),
            padding=(lc.item_spacing, lc.half_spacing),
        )
        sidebar_title.pack(fill=tk.X, anchor=tk.NW)
        
        ttk.Separator(self._sidebar, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=lc.item_spacing, pady=lc.half_spacing)
        
        self._sidebar_items = []
        self._render_sidebar_items(self.SHALLOW_ITEMS)
        
        ttk.Separator(self._sidebar, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=lc.item_spacing, pady=lc.item_spacing)
        self._create_view_level_selector()
        self._theme_frame = ttk.Frame(self._sidebar, style="Sidebar.TFrame")
        self._theme_frame.pack(fill=tk.X, padx=lc.item_spacing, pady=lc.item_spacing)
        self._create_theme_selector_widgets(self._theme_frame)
    
    def _create_view_level_selector(self) -> None:
        """创建视图层级切换器"""
        lc = self.screen_adapter.layout_config
        font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"
        
        self._view_level_frame = ttk.Frame(self._sidebar, style="Sidebar.TFrame")
        self._view_level_frame.pack(fill=tk.X, padx=lc.item_spacing, pady=lc.item_spacing)
        
        ttk.Label(
            self._view_level_frame,
            text="视图层级:",
            font=(font_family, lc.font_size_caption),
        ).pack(side=tk.LEFT)
        
        self._view_level_var = tk.StringVar(value="浅层")
        level_combo = ttk.Combobox(
            self._view_level_frame,
            textvariable=self._view_level_var,
            values=["浅层", "深层"],
            state="readonly",
            width=8,
            font=(font_family, lc.font_size_caption),
        )
        level_combo.pack(side=tk.RIGHT)
        level_combo.bind("<<ComboboxSelected>>", lambda e: self._switch_view_level())
    
    def _switch_view_level(self) -> None:
        """切换视图层级"""
        if self._view_level_var.get() == "深层":
            self._view_level = ViewLevel.DEVELOPER
            self._create_deep_views()
        else:
            self._view_level = ViewLevel.USER
        self._update_sidebar_for_view_level()
    
    def _create_theme_selector_widgets(self, parent) -> None:
        """创建主题选择器控件"""
        lc = self.screen_adapter.layout_config
        font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"
        
        ttk.Label(
            parent,
            text="主题:",
            font=(font_family, lc.font_size_caption),
        ).pack(side=tk.LEFT)
        
        theme_var = tk.StringVar(value=self.config.ui.theme)
        theme_combo = ttk.Combobox(
            parent,
            textvariable=theme_var,
            values=self.macos_theme_manager.list_themes(),
            state="readonly",
            width=10,
            font=(font_family, lc.font_size_caption),
        )
        theme_combo.pack(side=tk.RIGHT)
        theme_combo.bind("<<ComboboxSelected>>", lambda e: self._change_theme(theme_var.get()))
    
    def _render_sidebar_items(self, items: list) -> None:
        """渲染侧边栏项"""
        self._sidebar_items = []
        for item in items:
            self._create_sidebar_item(item)
    
    def _update_sidebar_for_view_level(self) -> None:
        """根据视图层级更新侧边栏"""
        for w in self._sidebar.winfo_children():
            if w not in (getattr(self, '_view_level_frame', None), getattr(self, '_theme_frame', None)):
                if hasattr(w, '_data') or w.winfo_class() in ('TFrame', 'TLabel', 'TSeparator'):
                    w.destroy()
        
        self._sidebar_items = []
        all_items = list(self.SHALLOW_ITEMS)
        if self._view_level == ViewLevel.DEVELOPER:
            all_items.extend(self.DEEP_ITEMS)
        self._render_sidebar_items(all_items)
    
    def _get_sidebar_items(self) -> list:
        """获取当前视图层级下的侧边栏项"""
        items = list(self.SHALLOW_ITEMS)
        if self._view_level == ViewLevel.DEVELOPER:
            items.extend(self.DEEP_ITEMS)
        return items
    
    def _create_sidebar_item(self, item: Dict[str, Any]) -> None:
        """创建侧边栏导航项（响应式）"""
        lc = self.screen_adapter.layout_config
        
        item_frame = ttk.Frame(self._sidebar, style="Sidebar.TFrame")
        
        icon_label = ttk.Label(
            item_frame,
            text=item["icon"],
            padding=(lc.item_spacing, lc.half_spacing, lc.half_spacing, lc.half_spacing),
        )
        icon_label.pack(side=tk.LEFT)
        
        # 小屏幕时隐藏文字
        text_label = None
        if not self.screen_adapter.is_small_screen():
            font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"
            text_label = ttk.Label(
                item_frame,
                text=item["name"],
                font=(font_family, lc.font_size_body),
                padding=(0, lc.half_spacing, lc.item_spacing, lc.half_spacing),
            )
            text_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # 绑定点击事件（包括文本标签）
        item_frame.bind("<Button-1>", lambda e, i=item: self._on_sidebar_select(i))
        icon_label.bind("<Button-1>", lambda e, i=item: self._on_sidebar_select(i))
        if text_label:
            text_label.bind("<Button-1>", lambda e, i=item: self._on_sidebar_select(i))
        
        item_frame.pack(fill=tk.X, padx=0, pady=0)
        item_frame._data = item
        if not hasattr(self, '_sidebar_items'):
            self._sidebar_items = []
        self._sidebar_items.append(item_frame)
    
    def _create_theme_selector(self) -> None:
        """创建主题选择器"""
        lc = self.screen_adapter.layout_config
        font_family = "Microsoft YaHei" if sys.platform == "win32" else "SF Pro Text"
        
        theme_frame = ttk.Frame(self._sidebar, style="Sidebar.TFrame")
        theme_frame.pack(fill=tk.X, padx=lc.item_spacing, pady=lc.item_spacing)
        
        ttk.Label(
            theme_frame,
            text="主题:",
            font=(font_family, lc.font_size_caption),
        ).pack(side=tk.LEFT)
        
        theme_var = tk.StringVar(value=self.config.ui.theme)
        theme_combo = ttk.Combobox(
            theme_frame,
            textvariable=theme_var,
            values=self.macos_theme_manager.list_themes(),
            state="readonly",
            width=10,
            font=(font_family, lc.font_size_caption),
        )
        theme_combo.pack(side=tk.RIGHT)
        theme_combo.bind("<<ComboboxSelected>>", lambda e: self._change_theme(theme_var.get()))
    
    def _create_content_area(self, parent) -> None:
        """创建主内容区"""
        lc = self.screen_adapter.layout_config
        
        self._notebook = ttk.Notebook(parent)
        self._notebook.pack(fill=tk.BOTH, expand=True, padx=lc.window_padding, pady=lc.window_padding)
        
        self._create_tasks_view()
        self._create_monitor_view()
        self._create_feedback_view()
        self._create_history_view()
        self._create_yolo_view()
        self._create_settings_view()
        
        self._notebook.select(0)
        
        self._deep_views_created = False
    
    def _create_deep_views(self) -> None:
        """按需创建深层视图"""
        if self._deep_views_created:
            return
        self._deep_views_created = True
        
        self._create_cognitive_view()
        self._create_memory_view()
        self._create_bug_dashboard()
        self._create_debug_view()
    
    def _create_tasks_view(self) -> None:
        tasks_frame = ttk.Frame(self._notebook)
        self._notebook.add(tasks_frame, text="")
        
        lc = self.screen_adapter.layout_config
        input_frame = ttk.LabelFrame(tasks_frame, text="任务输入", padding=lc.window_padding)
        input_frame.pack(fill=tk.BOTH, expand=False, padx=0, pady=lc.section_spacing)
        
        self.task_input_widget = TaskInputWidget(
            input_frame,
            template_manager=self.template_manager,
            on_submit=self._on_task_submit,
        )
        self.task_input_widget.pack(fill=tk.BOTH, expand=True)
        
        queue_frame = ttk.LabelFrame(tasks_frame, text="任务队列", padding=lc.window_padding)
        queue_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=lc.section_spacing)
        
        self.task_queue_widget = TaskQueueWidget(
            queue_frame,
            task_manager=self.task_manager,
            on_select_task=self._on_select_task,
            on_start_task=self._on_start_task_from_queue,
        )
        self.task_queue_widget.pack(fill=tk.BOTH, expand=True)
    
    def _create_monitor_view(self) -> None:
        monitor_frame = ttk.Frame(self._notebook)
        self._notebook.add(monitor_frame, text="")
        
        lc = self.screen_adapter.layout_config
        control_frame = ttk.LabelFrame(monitor_frame, text="执行控制", padding=lc.window_padding)
        control_frame.pack(fill=tk.X, padx=0, pady=lc.section_spacing)
        
        self.control_widget = ControlPanelWidget(
            control_frame,
            on_start=self._on_start,
            on_pause=self._on_pause,
            on_resume=self._on_resume,
            on_stop=self._on_stop,
        )
        self.control_widget.pack(fill=tk.BOTH, expand=True)
        
        exec_frame = ttk.LabelFrame(monitor_frame, text="执行监控", padding=lc.window_padding)
        exec_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=lc.section_spacing)
        
        self.monitor_widget = ExecutionMonitorWidget(exec_frame)
        self.monitor_widget.pack(fill=tk.BOTH, expand=True)
    
    def _create_feedback_view(self) -> None:
        feedback_frame = ttk.Frame(self._notebook)
        self._notebook.add(feedback_frame, text="")
        
        lc = self.screen_adapter.layout_config
        self.feedback_widget = FeedbackWidget(feedback_frame)
        self.feedback_widget.pack(fill=tk.BOTH, expand=True, padx=lc.window_padding, pady=lc.window_padding)
    
    def _create_history_view(self) -> None:
        history_frame = ttk.Frame(self._notebook)
        self._notebook.add(history_frame, text="")
        
        lc = self.screen_adapter.layout_config
        self.task_history_widget = TaskHistoryWidget(history_frame, task_manager=self.task_manager)
        self.task_history_widget.pack(fill=tk.BOTH, expand=True, padx=lc.window_padding, pady=lc.window_padding)
    
    def _create_yolo_view(self) -> None:
        yolo_frame = ttk.Frame(self._notebook)
        self._notebook.add(yolo_frame, text="")
        
        lc = self.screen_adapter.layout_config
        self.yolo_widget = YOLOMainWidget(yolo_frame)
        self.yolo_widget.pack(fill=tk.BOTH, expand=True, padx=lc.window_padding, pady=lc.window_padding)
    
    def _create_settings_view(self) -> None:
        settings_frame = ttk.Frame(self._notebook)
        self._notebook.add(settings_frame, text="")
        
        lc = self.screen_adapter.layout_config
        self.config_editor = ConfigEditorWidget(
            settings_frame,
            config=self.config,
            on_save=self._on_config_save,
        )
        self.config_editor.pack(fill=tk.BOTH, expand=True, padx=lc.window_padding, pady=lc.window_padding)
    
    def _create_cognitive_view(self) -> None:
        cognitive_frame = ttk.Frame(self._notebook)
        self._notebook.add(cognitive_frame, text="")
        lc = self.screen_adapter.layout_config
        self.cognitive_widget = CognitiveViewWidget(cognitive_frame, screen_adapter=self.screen_adapter)
        self.cognitive_widget.pack(fill=tk.BOTH, expand=True, padx=lc.window_padding, pady=lc.window_padding)
    
    def _create_memory_view(self) -> None:
        memory_frame = ttk.Frame(self._notebook)
        self._notebook.add(memory_frame, text="")
        lc = self.screen_adapter.layout_config
        self.memory_widget = MemoryViewWidget(memory_frame, screen_adapter=self.screen_adapter)
        self.memory_widget.pack(fill=tk.BOTH, expand=True, padx=lc.window_padding, pady=lc.window_padding)
    
    def _create_bug_dashboard(self) -> None:
        bug_frame = ttk.Frame(self._notebook)
        self._notebook.add(bug_frame, text="")
        lc = self.screen_adapter.layout_config
        self.bug_dashboard_widget = BugDashboardWidget(bug_frame, screen_adapter=self.screen_adapter)
        self.bug_dashboard_widget.pack(fill=tk.BOTH, expand=True, padx=lc.window_padding, pady=lc.window_padding)
    
    def _create_debug_view(self) -> None:
        debug_frame = ttk.Frame(self._notebook)
        self._notebook.add(debug_frame, text="")
        lc = self.screen_adapter.layout_config
        self.debug_widget = DebugViewWidget(debug_frame, screen_adapter=self.screen_adapter)
        self.debug_widget.pack(fill=tk.BOTH, expand=True, padx=lc.window_padding, pady=lc.window_padding)
    
    def _create_macos_status_bar(self) -> None:
        self.status_bar = MacOSStatusBar(self._root)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        self.status_var = self.status_bar.status_var
        self.progress_var = self.status_bar.progress_var
    
    def _create_macos_menu(self) -> None:
        menubar = tk.Menu(self._root)
        self._root.config(menu=menubar)
        
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="新建任务", command=self._new_task, accelerator="Ctrl+N")
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self._on_close, accelerator="Ctrl+Q")
        
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="编辑", menu=edit_menu)
        edit_menu.add_command(label="配置", command=self._show_config)
        
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="视图", menu=view_menu)
        view_menu.add_command(label="显示/隐藏侧边栏", command=self._toggle_sidebar, accelerator="Ctrl+B")
        view_menu.add_separator()
        for theme_name in self.macos_theme_manager.list_themes():
            view_menu.add_command(label=theme_name, command=lambda t=theme_name: self._change_theme(t))
        
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="帮助", menu=help_menu)
        help_menu.add_command(label="关于 PROME", command=self._show_about)
    
    def _bind_resize_events(self) -> None:
        """绑定窗口 resize 事件（带防抖）"""
        self._root.bind("<Configure>", self._on_window_configure)
    
    def _on_window_configure(self, event) -> None:
        """窗口配置变化事件"""
        # 只处理根窗口的 resize 事件
        if event.widget != self._root:
            return
        
        # 防抖：延迟处理 resize
        if self._resize_timer:
            self._root.after_cancel(self._resize_timer)
        
        self._resize_timer = self._root.after(200, lambda: self._handle_resize(event))
    
    def _handle_resize(self, event) -> None:
        """处理窗口 resize"""
        new_width = event.width
        new_height = event.height
        
        # 更新布局配置
        new_layout = self.screen_adapter.adapt_for_window_width(new_width)
        
        # 只有当布局参数发生变化时才更新
        if self._current_layout_config != (new_layout.window_padding, new_layout.section_spacing, 
                                          new_layout.item_spacing, new_layout.font_size_body):
            self._current_layout_config = (new_layout.window_padding, new_layout.section_spacing, 
                                          new_layout.item_spacing, new_layout.font_size_body)
            
            logger.debug(f"窗口 resize: {new_width}x{new_height}, 更新布局")
            self._update_layout_for_size(new_layout)
    
    def _update_layout_for_size(self, layout_config) -> None:
        """根据新布局配置更新 UI"""
        # 更新侧边栏可见性
        should_hide = self.screen_adapter.should_hide_sidebar_by_default()
        if should_hide and self._sidebar_visible:
            self._sidebar.pack_forget()
            self._sidebar_visible = False
        elif not should_hide and not self._sidebar_visible:
            if hasattr(self, '_sidebar') and self._sidebar.winfo_exists():
                # 需要重新添加到 PanedWindow
                pass
    
    def _on_sidebar_select(self, item: Dict[str, Any]) -> None:
        view_id = item.get("view", "tasks")
        self._current_view = view_id
        
        for sf in getattr(self, '_sidebar_items', []):
            if sf._data.get("id") == item["id"]:
                sf.configure(style="SidebarItem.Selected.TFrame")
            else:
                sf.configure(style="SidebarItem.TFrame")
        
        view_map = {
            "tasks": 0, "monitor": 1, "feedback": 2,
            "history": 3, "yolo": 4, "settings": 5,
            "cognitive": 6, "memory": 7, "bug_dashboard": 8, "debug": 9,
        }
        
        if view_id in view_map:
            self._notebook.select(view_map[view_id])
            self._root.title(item["name"])
    
    def _toggle_sidebar(self) -> None:
        if self._sidebar.winfo_ismapped():
            self._sidebar.pack_forget()
            self._sidebar_visible = False
        else:
            self._sidebar.pack(side=tk.LEFT, fill=tk.Y)
            self._sidebar_visible = True
    
    def _init_message_handler(self) -> None:
        self._message_handler = SafeMessageHandler(self._root)
        self._message_handler.register_handler("progress", self._handle_progress)
        self._message_handler.register_handler("step", self._handle_step)
        self._message_handler.register_handler("error", self._handle_error)
        self._message_handler.register_handler("complete", self._handle_complete)
        self._message_handler.schedule_update()
    
    def _setup_state_listeners(self) -> None:
        def on_state_change(event: StateChangeEvent):
            logger.info(f"GUI状态变更: {event.old_state.value} -> {event.new_state.value}")
            self._update_status_bar()
        self.gui_state_manager.add_listener(on_state_change)
    
    def _init_event_subscriber(self) -> None:
        """初始化事件订阅器"""
        self.event_subscriber = GuiEventSubscriber()
        
        self.event_subscriber.register_handler("error.occurred", self._on_error_event)
        self.event_subscriber.register_handler("skill.learned", self._on_skill_learned_event)
        self.event_subscriber.register_handler("inner_step_completed", self._on_inner_loop_event)
        self.event_subscriber.register_handler("inner_step_failed", self._on_inner_loop_failed_event)
        self.event_subscriber.register_handler("middle_analysis_completed", self._on_middle_loop_event)
        self.event_subscriber.register_handler("outer_validation_completed", self._on_outer_loop_event)
        self.event_subscriber.register_handler("loop.cycle_completed", self._on_loop_cycle_event)
        self.event_subscriber.register_handler("distill.l0_l1", self._on_distill_l0_l1)
        self.event_subscriber.register_handler("distill.l1_l2", self._on_distill_l1_l2)
        self.event_subscriber.register_handler("distill.l2_l3", self._on_distill_l2_l3)
        
        self.event_subscriber.start()
    
    def _on_error_event(self, data):
        if hasattr(self, 'bug_dashboard_widget'):
            self.bug_dashboard_widget.update_bug_status(data.get("bug_id", 0), "triggered", data.get("message", str(data)))
        if hasattr(self, 'debug_widget'):
            self.debug_widget.add_event("error.occurred", data.get("source", ""), data)
    
    def _on_skill_learned_event(self, data):
        if hasattr(self, 'cognitive_widget'):
            self.cognitive_widget.add_skill(data.get("skill_name", "unknown"))
    
    def _on_inner_loop_event(self, data):
        if hasattr(self, 'cognitive_widget'):
            self.cognitive_widget.update_loop_status("Inner Loop", f"步骤完成 (步骤{data.get('step', '')}, 奖励={data.get('reward', 0):.2f})")
    
    def _on_inner_loop_failed_event(self, data):
        if hasattr(self, 'cognitive_widget'):
            self.cognitive_widget.update_loop_status("Inner Loop", f"失败 (失败数: {data.get('failed_count', 0)})")
    
    def _on_middle_loop_event(self, data):
        if hasattr(self, 'cognitive_widget'):
            self.cognitive_widget.update_loop_status("Middle Loop", f"假设生成完成 (数量: {data.get('hypotheses_count', 0)})")
    
    def _on_outer_loop_event(self, data):
        if hasattr(self, 'cognitive_widget'):
            skills = data.get("new_skills", [])
            self.cognitive_widget.update_loop_status("Outer Loop", f"验证完成 (新技能: {len(skills)}, 蒸馏: {data.get('distilled', 0)})")
    
    def _on_loop_cycle_event(self, data):
        cycle = data.get("cycle", 0)
        if hasattr(self, 'cognitive_widget'):
            self.cognitive_widget.update_loop_status("Inner Loop", f"第 {cycle} 轮循环完成")
    
    def _on_distill_l0_l1(self, data):
        if hasattr(self, 'cognitive_widget'):
            self.cognitive_widget.update_distill_status("L0 → L1", f"完成 (state: {data.get('state_id', '')})")
    
    def _on_distill_l1_l2(self, data):
        if hasattr(self, 'cognitive_widget'):
            self.cognitive_widget.update_distill_status("L1 → L2", f"完成 (session: {data.get('session_id', '')})")
    
    def _on_distill_l2_l3(self, data):
        if hasattr(self, 'cognitive_widget'):
            self.cognitive_widget.update_distill_status("L2 → L3", "完成 (跨会话知识生成)")
    
    def _update_status_bar(self) -> None:
        state = self.gui_state_manager.current_state
        duration = self.gui_state_manager.get_state_duration()
        status_text = {
            AppState.IDLE: "就绪",
            AppState.TASK_SUBMITTED: "任务已提交",
            AppState.RUNNING: f"执行中... ({duration:.0f}s)",
            AppState.PAUSED: "已暂停",
            AppState.COMPLETED: "已完成",
            AppState.FAILED: "执行失败",
            AppState.STOPPED: "已停止",
        }
        self.status_bar.set_status(status_text.get(state, state.value))
    
    def _setup_callbacks(self) -> None:
        def on_progress(task_id, progress: ProgressInfo):
            self._message_queue.put(("progress", task_id, progress))
            self._schedule_update()
        def on_step_complete(task_id, step, result):
            self._message_queue.put(("step", task_id, step, result))
            self._schedule_update()
        def on_error(task_id, error):
            self._message_queue.put(("error", task_id, error))
            self._schedule_update()
        def on_complete(task_id, result: ExecutionResult):
            self._message_queue.put(("complete", task_id, result))
            self._schedule_update()
        
        self.workflow_engine.set_callbacks(
            on_progress=on_progress,
            on_step_complete=on_step_complete,
            on_error=on_error,
            on_complete=on_complete,
        )
    
    def _schedule_update(self) -> None:
        if self._message_handler:
            self._message_handler.schedule_update()
    
    def _process_messages(self) -> None:
        self._update_scheduled = False
        while not self._message_queue.empty():
            try:
                message = self._message_queue.get_nowait()
                self._handle_message(message)
            except queue.Empty:
                break
    
    def _handle_message(self, message: tuple) -> None:
        msg_type = message[0]
        if msg_type == "progress":
            _, task_id, progress = message
            self.status_bar.set_progress(progress.percent)
            self.status_bar.set_status(f"执行中: {progress.current}/{progress.total}")
            self.monitor_widget.update_progress(progress)
        elif msg_type == "step":
            _, task_id, step, result = message
            self.monitor_widget.add_log(f"步骤 {step.step_id}: {step.operation}")
            self.feedback_widget.update_step(step)
        elif msg_type == "error":
            _, task_id, error = message
            self.monitor_widget.add_log(f"错误: {error}")
            self._root.after(0, lambda: messagebox.showerror("错误", str(error)))
        elif msg_type == "complete":
            _, task_id, result = message
            self.status_bar.set_progress(100 if result.success else 0)
            self.status_bar.set_status("完成" if result.success else "失败")
            self.feedback_widget.show_result(result)
            self.control_widget.set_state("completed")
    
    def _handle_progress(self, task_id, progress: ProgressInfo) -> None:
        try:
            self.status_bar.set_progress(progress.percent)
            self.status_bar.set_status(f"执行中: {progress.current}/{progress.total}")
            self.monitor_widget.update_progress(progress)
        except Exception as e:
            logger.error(f"处理进度消息失败: {e}")
    
    def _handle_step(self, task_id, step, result) -> None:
        try:
            self.monitor_widget.add_log(f"步骤 {step.step_id}: {step.operation}")
            self.feedback_widget.update_step(step)
        except Exception as e:
            logger.error(f"处理步骤消息失败: {e}")
    
    def _handle_error(self, task_id, error) -> None:
        try:
            self.monitor_widget.add_log(f"错误: {error}")
            self._root.after(0, lambda: messagebox.showerror("错误", str(error)))
        except Exception as e:
            logger.error(f"处理错误消息失败: {e}")
    
    def _handle_complete(self, task_id, result: ExecutionResult) -> None:
        try:
            self.status_bar.set_progress(100 if result.success else 0)
            self.status_bar.set_status("完成" if result.success else "失败")
            self.feedback_widget.show_result(result)
            self.control_widget.set_state("completed")
            if self.task_manager:
                self.task_manager.complete_task(task_id, None if result.success else str(result))
            if result.success:
                self.gui_state_manager.set_state(AppState.COMPLETED)
            else:
                self.gui_state_manager.set_state(AppState.FAILED)
        except Exception as e:
            logger.error(f"处理完成消息失败: {e}")
    
    def _on_task_submit(self, task_text: str, template_id: Optional[str] = None) -> None:
        template = None
        if template_id:
            template = self.template_manager.get_template(template_id)
        
        parse_result = self.parser.parse(task_text, template)
        if not parse_result.success:
            messagebox.showerror("解析错误", "\n".join(parse_result.errors))
            return
        
        validation_result = self.validator.validate(parse_result.task)
        if not validation_result.valid:
            messagebox.showerror("验证错误", "\n".join(validation_result.errors))
            return
        
        task_id = self.task_manager.submit_task(
            title=parse_result.task.description if hasattr(parse_result.task, 'description') else task_text[:50],
            priority=TMPriority.NORMAL
        )
        
        self._current_task_id = task_id
        self.workflow_engine.submit_task(parse_result.task)
        self.gui_state_manager.set_state(AppState.TASK_SUBMITTED, {'task_id': task_id})
        self.status_bar.set_status(f"任务已提交: {task_id}")
        self.control_widget.set_state("ready")
    
    def _on_start(self) -> None:
        if self._current_task_id is None:
            messagebox.showwarning("警告", "请先提交任务")
            return
        
        self.task_manager.start_task(self._current_task_id)
        self.gui_state_manager.set_state(AppState.RUNNING)
        self.control_widget.set_state("running")
        self.status_bar.set_status("执行中...")
        
        def run_task():
            try:
                self.workflow_engine.execute(self._current_task_id)
            except Exception as e:
                self._message_queue.put(("error", self._current_task_id, str(e)))
        
        thread = threading.Thread(target=run_task, daemon=True)
        thread.start()
    
    def _on_pause(self) -> None:
        self.workflow_engine.send_control(ControlCommand.PAUSE)
        self.control_widget.set_state("paused")
        self.status_bar.set_status("已暂停")
    
    def _on_resume(self) -> None:
        self.workflow_engine.send_control(ControlCommand.RESUME)
        self.control_widget.set_state("running")
        self.status_bar.set_status("执行中...")
    
    def _on_stop(self) -> None:
        self.workflow_engine.send_control(ControlCommand.STOP)
        self.control_widget.set_state("stopped")
        self.status_bar.set_status("已停止")
    
    def _on_select_task(self, task_id: str) -> None:
        self._current_task_id = task_id
        self.status_bar.set_status(f"已选择任务: {task_id}")
    
    def _on_start_task_from_queue(self, task_id: str) -> None:
        self._current_task_id = task_id
        self._on_start()
    
    def _new_task(self) -> None:
        self._current_task_id = None
        self.status_bar.set_progress(0)
        self.status_bar.set_status("就绪")
        self.control_widget.set_state("idle")
        self.monitor_widget.clear()
        self.feedback_widget.clear()
        self.gui_state_manager.set_state(AppState.IDLE)
    
    def _show_config(self) -> None:
        config_window = tk.Toplevel(self._root)
        config_window.title("配置")
        config_window.geometry("600x500")
        editor = ConfigEditorWidget(config_window, config=self.config, on_save=self._on_config_save)
        editor.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def _on_config_save(self, values: Dict) -> None:
        try:
            for key, value in values.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)
            messagebox.showinfo("成功", "配置已保存")
        except Exception as e:
            messagebox.showerror("错误", f"保存配置失败:\n{str(e)}")
    
    def _change_theme(self, theme_name: str) -> None:
        self.config.ui.theme = theme_name
        self._apply_macos_theme(theme_name)
    
    def _show_about(self) -> None:
        si = self.screen_adapter.screen_info
        messagebox.showinfo(
            "关于 PROME",
            f"PROME Agent Application\n\n"
            f"智能代理应用程序\n"
            f"macOS 风格重构版 + 屏幕适配\n\n"
            f"屏幕信息:\n"
            f"- 分辨率: {si.width}x{si.height}\n"
            f"- DPI缩放: {si.dpi_scale}x\n"
            f"- 屏幕类型: {self.screen_adapter.get_screen_type()}\n\n"
            f"遵循 Apple Human Interface Guidelines"
        )
    
    def _on_close(self) -> None:
        if self._message_handler:
            self._message_handler.stop()
        
        if self.workflow_engine.is_running():
            if messagebox.askyesno("确认", "任务正在执行，确定要退出吗？"):
                self.workflow_engine.send_control(ControlCommand.STOP)
            else:
                return
        
        try:
            checkpoint_dir = getattr(self.config.error_handling, 'checkpoint_dir', 'data/checkpoints')
            self.gui_state_manager.save_state(str(Path(checkpoint_dir) / "gui_state.json"))
        except Exception as e:
            logger.warning(f"保存GUI状态失败: {e}")
        
        self._root.destroy()
    
    def run(self) -> None:
        self._root.mainloop()


# 别名保持向后兼容
GUIApplication = MacOSApplication


def run_gui(config: Optional[AgentConfig] = None) -> None:
    app = MacOSApplication(config)
    app.run()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    run_gui()
