"""
GUI界面模块

提供图形化用户界面
"""

from .app import GUIApplication, run_gui
from .widgets import (
    TaskInputWidget,
    ExecutionMonitorWidget,
    FeedbackWidget,
    ControlPanelWidget,
)
from .yolo_widgets import (
    YOLOMainWidget,
    YOLODatasetWidget,
    YOLOUploadWidget,
    YOLOTrainingWidget,
)
from .themes import ThemeManager, get_theme_manager

# 新增改进模块
from .message_handler import SafeMessageHandler
from .state_manager import UnifiedStateManager, AppState, StateChangeEvent
from .task_manager import TaskManager, TaskRecord, TaskPriority, TaskStatus
from .task_widgets import TaskQueueWidget, TaskHistoryWidget
from .config_editor import ConfigEditorWidget

# 屏幕适配模块
from .screen_adapter import ScreenAdapter, get_screen_adapter, ScreenInfo, WindowConfig, LayoutConfig

# macOS 主题模块
from .macos_theme import MacOSThemeManager, get_macos_theme_manager

__all__ = [
    "GUIApplication",
    "run_gui",
    "TaskInputWidget",
    "ExecutionMonitorWidget",
    "FeedbackWidget",
    "ControlPanelWidget",
    "YOLOMainWidget",
    "YOLODatasetWidget",
    "YOLOUploadWidget",
    "YOLOTrainingWidget",
    "ThemeManager",
    "get_theme_manager",
    # 新增
    "SafeMessageHandler",
    "UnifiedStateManager",
    "AppState",
    "StateChangeEvent",
    "TaskManager",
    "TaskRecord",
    "TaskPriority",
    "TaskStatus",
    "TaskQueueWidget",
    "TaskHistoryWidget",
    "ConfigEditorWidget",
    # 屏幕适配
    "ScreenAdapter",
    "get_screen_adapter",
    "ScreenInfo",
    "WindowConfig",
    "LayoutConfig",
    # macOS
    "MacOSThemeManager",
    "get_macos_theme_manager",
]
