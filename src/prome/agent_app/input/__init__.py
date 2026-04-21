"""
任务输入模块

提供任务描述的输入、解析和验证功能
"""

from .parser import TaskParser, ParseResult
from .validator import TaskValidator, ValidationResult
from .templates import TemplateManager, get_template_manager

__all__ = [
    "TaskParser",
    "ParseResult",
    "TaskValidator",
    "ValidationResult",
    "TemplateManager",
    "get_template_manager",
]
