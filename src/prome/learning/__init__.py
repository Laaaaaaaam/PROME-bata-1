"""
学习系统模块
提供通用学习源框架，支持多种学习方式的即插即用
"""
from .types import LearningCapability, LearningEnvelope, LearningResult, LearningTask
from .sources.base import LearningSource
from .sources.web_learning import WebLearningSource
from .sources.local_doc_learning import LocalDocLearningSource
from .source_manager import LearningSourceManager
from .orchestrator import LearningOrchestrator

__all__ = [
    "LearningCapability",
    "LearningEnvelope",
    "LearningResult",
    "LearningTask",
    "LearningSource",
    "WebLearningSource",
    "LocalDocLearningSource",
    "LearningSourceManager",
    "LearningOrchestrator",
]
