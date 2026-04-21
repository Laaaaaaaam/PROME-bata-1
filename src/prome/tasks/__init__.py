"""
PROME任务模块
"""
from .web_learning_task import (
    WebLearningGoal,
    WebLearningTaskAdapter,
    create_web_learning_task,
)

__all__ = [
    "WebLearningGoal",
    "WebLearningTaskAdapter",
    "create_web_learning_task",
]
