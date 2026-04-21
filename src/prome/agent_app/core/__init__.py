"""
核心模块

包含类型定义、配置管理、状态管理和工作流引擎
"""

from .types import (
    TaskDescription,
    OperationPlan,
    OperationStep,
    ScreenInfo,
    ExecutionState,
    ExecutionResult,
    TaskTemplate,
    TaskStatus,
    StepStatus,
    ControlCommand,
    TaskPriority,
    LogEntry,
    ProgressInfo,
    UIElement,
)
from .config import AgentConfig, get_agent_config
from .state_manager import StateManager
from .workflow_engine import WorkflowEngine

__all__ = [
    "TaskDescription",
    "OperationPlan",
    "OperationStep",
    "ScreenInfo",
    "ExecutionState",
    "ExecutionResult",
    "TaskTemplate",
    "TaskStatus",
    "StepStatus",
    "ControlCommand",
    "TaskPriority",
    "LogEntry",
    "ProgressInfo",
    "UIElement",
    "AgentConfig",
    "get_agent_config",
    "StateManager",
    "WorkflowEngine",
]
