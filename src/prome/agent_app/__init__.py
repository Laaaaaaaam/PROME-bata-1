"""
PROME Agent Application - 集成CLI与GUI的智能代理应用程序

该模块提供完整的任务执行框架，包含：
- 任务输入模块：文本输入、语法解析、模板选择
- 执行监控模块：状态显示、进度指示、日志记录
- 过程反馈模块：方案展示、结果可视化
- 闭环工作流引擎：推理-执行-反馈循环

统一系统集成:
- UnifiedSkillExecutor: 统一技能执行
- UnifiedPerceptionSystem: 统一感知系统
- UnifiedMemorySystem: 统一记忆系统
- UnifiedExecutionEngine: 统一执行引擎
- UnifiedConfig: 统一配置系统
"""

from .core.types import (
    TaskDescription,
    OperationPlan,
    OperationStep,
    ScreenInfo,
    ExecutionState,
    ExecutionResult,
    TaskTemplate,
    ControlCommand,
)
from .core.config import AgentConfig, get_agent_config
from .core.workflow_engine import WorkflowEngine
from .core.state_manager import StateManager
from ..core.unified_executor import UnifiedSkillExecutor
from ..core.unified_perception import UnifiedPerceptionSystem, PerceptionMode
from ..core.unified_memory import UnifiedMemorySystem
from ..core.unified_engine import UnifiedExecutionEngine, ExecutionMode, ExecutionStatus
from ..core.unified_config import UnifiedConfig, get_unified_config

__all__ = [
    "TaskDescription",
    "OperationPlan",
    "OperationStep",
    "ScreenInfo",
    "ExecutionState",
    "ExecutionResult",
    "TaskTemplate",
    "ControlCommand",
    "AgentConfig",
    "get_agent_config",
    "WorkflowEngine",
    "StateManager",
    "UnifiedSkillExecutor",
    "UnifiedPerceptionSystem",
    "PerceptionMode",
    "UnifiedMemorySystem",
    "UnifiedExecutionEngine",
    "ExecutionMode",
    "ExecutionStatus",
    "UnifiedConfig",
    "get_unified_config",
]
