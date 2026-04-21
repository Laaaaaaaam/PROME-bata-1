"""
网页学习源 - 命令行轻量版
通过 requests 直接获取 HTML 内容，不依赖 OCR 和键鼠操作
"""
import asyncio
import logging
import time
from typing import Any, Dict, List, Optional

from .command_web_learning import CommandBasedWebLearningTask
from .base import LearningSource
from ..types import (
    LearningCapability,
    LearningResult,
    LearningTask,
    LearningSourceType,
    LearningTaskType
)

logger = logging.getLogger(__name__)


class WebLearningSource(LearningSource):
    """
    网页学习源（命令行轻量版）
    
    通过 HTTP 请求直接获取网页 HTML 内容
    使用 BeautifulSoup 解析，LLM 理解
    不需要 OCR、键鼠操作或浏览器自动化
    """
    
    def __init__(
        self,
        llm_provider: Any = None,
        memory_manager: Any = None,
        skill_writer: Any = None,
        event_bus: Any = None,
        distillation_engine: Any = None,
        log_store: Any = None,
        config: Optional[Dict] = None
    ):
        self._llm_provider = llm_provider
        self._memory_manager = memory_manager
        self._skill_writer = skill_writer
        self._event_bus = event_bus
        self._distillation_engine = distillation_engine
        self._log_store = log_store
        self._config = config or {}
    
    @property
    def source_type(self) -> str:
        return LearningSourceType.WEB.value
    
    async def can_handle(self, task: LearningTask) -> bool:
        """判断是否能处理该学习任务"""
        return task.learning_type in [
            LearningTaskType.TUTORIAL.value,
            LearningTaskType.GUIDE.value,
            LearningTaskType.DOCUMENTATION.value
        ]
    
    async def learn(self, task: LearningTask) -> LearningResult:
        """执行网页学习任务"""
        if self._llm_provider is None:
            return LearningResult(
                success=False,
                source_type=self.source_type,
                target_name=task.target_name,
                errors=["LLM provider 未初始化"]
            )
        
        # 创建命令式网页学习任务
        web_task = CommandBasedWebLearningTask(
            llm_provider=self._llm_provider,
            memory_manager=self._memory_manager,
            skill_writer=self._skill_writer,
            event_bus=self._event_bus,
            distillation_engine=self._distillation_engine,
            log_store=self._log_store,
            config=self._config
        )
        
        start_time = time.time()
        try:
            original_result = await web_task.run(
                game_name=task.target_name,
                start_url=task.source_url,
                max_pages=task.max_pages
            )
            
            duration = time.time() - start_time
            
            tutorials = web_task.get_tutorials()
            
            return LearningResult(
                success=original_result.success,
                source_type=self.source_type,
                target_name=task.target_name,
                knowledge_items=[
                    {"title": t.title, "steps": len(t.steps)}
                    for t in tutorials
                ],
                skills_generated=original_result.skills_generated,
                skills_registered=original_result.skills_registered,
                pages_visited=original_result.pages_visited,
                duration_seconds=duration,
                errors=original_result.errors,
                metadata={
                    "tutorial_urls": original_result.tutorial_urls,
                    "source_url": task.source_url
                }
            )
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"网页学习失败: {e}", exc_info=True)
            
            return LearningResult(
                success=False,
                source_type=self.source_type,
                target_name=task.target_name,
                errors=[str(e)],
                duration_seconds=duration
            )
    
    def get_capabilities(self) -> List[LearningCapability]:
        """返回网页学习源的能力列表"""
        return [
            LearningCapability(
                name="网页教程学习（命令行版）",
                source_type=self.source_type,
                description="通过 HTTP 直接获取网页 HTML 内容，解析教程步骤，生成自动化技能",
                supported_formats=["html", "web_page"],
                supported_task_types=[
                    LearningTaskType.TUTORIAL.value,
                    LearningTaskType.GUIDE.value,
                    LearningTaskType.DOCUMENTATION.value
                ]
            )
        ]
