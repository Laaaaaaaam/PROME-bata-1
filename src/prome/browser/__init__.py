"""
浏览器学习模块
使用PROME六大核心模块实现自主浏览网页学习游戏教程
"""

from .learning import (
    WebLearningTask,
    WebBrowserController,
    ContentExtractor,
    TutorialParser,
    SkillGenerator,
    GameTutorial,
    TutorialStep,
    WebLearningResult,
)

__all__ = [
    "WebLearningTask",
    "WebBrowserController",
    "ContentExtractor",
    "TutorialParser",
    "SkillGenerator",
    "GameTutorial",
    "TutorialStep",
    "WebLearningResult",
]
