"""
本地文档学习源
从本地Markdown/PDF文档提取知识并生成技能
"""
import asyncio
import logging
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import LearningSource
from ..types import (
    LearningCapability,
    LearningResult,
    LearningTask,
    LearningSourceType,
    LearningTaskType
)

logger = logging.getLogger(__name__)


class LocalDocLearningSource(LearningSource):
    """
    本地文档学习源
    
    从本地Markdown或文本文档中提取知识，
    解析操作步骤，生成自动化技能。
    
    支持格式：
    - Markdown (.md)
    - 纯文本 (.txt)
    """
    
    def __init__(self, llm_provider: Any = None):
        self._llm_provider = llm_provider
        self._supported_extensions = {".md", ".txt"}
    
    @property
    def source_type(self) -> str:
        return LearningSourceType.LOCAL_DOC.value
    
    async def can_handle(self, task: LearningTask) -> bool:
        """
        判断是否能处理该学习任务
        
        本地文档学习源支持：
        - documentation（文档学习）
        - 且需要提供本地路径
        """
        if task.learning_type not in [
            LearningTaskType.DOCUMENTATION.value,
        ]:
            return False
        
        # 需要有本地路径
        if task.local_path:
            path = Path(task.local_path)
            return path.exists() and path.suffix.lower() in self._supported_extensions
        
        return False
    
    async def learn(self, task: LearningTask) -> LearningResult:
        """
        执行本地文档学习任务
        
        Args:
            task: 学习任务
            
        Returns:
            LearningResult: 学习结果
        """
        if not task.local_path:
            return LearningResult(
                success=False,
                source_type=self.source_type,
                target_name=task.target_name,
                errors=["local_path is required"]
            )
        
        path = Path(task.local_path)
        if not path.exists():
            return LearningResult(
                success=False,
                source_type=self.source_type,
                target_name=task.target_name,
                errors=[f"文件不存在: {task.local_path}"]
            )
        
        start_time = time.time()
        try:
            # 读取文档内容
            content = path.read_text(encoding="utf-8")
            
            if not content.strip():
                return LearningResult(
                    success=False,
                    source_type=self.source_type,
                    target_name=task.target_name,
                    errors=["文档内容为空"]
                )
            
            # 解析文档结构
            knowledge_items = await self._parse_document(content)
            
            # 如果有LLM，尝试生成技能
            skills_generated = 0
            if self._llm_provider and knowledge_items:
                skills_generated = await self._generate_skills(knowledge_items)
            
            duration = time.time() - start_time
            
            return LearningResult(
                success=True,
                source_type=self.source_type,
                target_name=task.target_name,
                knowledge_items=knowledge_items,
                skills_generated=skills_generated,
                skills_registered=skills_generated,
                duration_seconds=duration,
                metadata={
                    "file_path": str(path),
                    "file_size": path.stat().st_size,
                    "word_count": len(content.split())
                }
            )
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"本地文档学习失败: {e}", exc_info=True)
            
            return LearningResult(
                success=False,
                source_type=self.source_type,
                target_name=task.target_name,
                errors=[str(e)],
                duration_seconds=duration
            )
    
    async def _parse_document(self, content: str) -> List[Dict[str, Any]]:
        """
        解析文档内容，提取知识点
        
        Args:
            content: 文档内容
            
        Returns:
            List[Dict]: 知识点列表
        """
        knowledge_items = []
        lines = content.split("\n")
        
        current_heading = ""
        current_steps = []
        
        for line in lines:
            line = line.strip()
            
            # 识别标题（Markdown风格）
            if line.startswith("#"):
                # 保存之前的章节
                if current_heading and current_steps:
                    knowledge_items.append({
                        "title": current_heading,
                        "steps": current_steps.copy(),
                        "type": "section"
                    })
                    current_steps = []
                
                current_heading = line.lstrip("#").strip()
            
            # 识别列表项（步骤）
            elif line.startswith(("-", "*", "+")) or (line and line[0].isdigit() and ". " in line[:4]):
                step = line.lstrip("-*+").strip()
                if line[0].isdigit():
                    step = line.split(". ", 1)[-1].strip() if ". " in line else line.strip()
                
                if step:
                    current_steps.append(step)
        
        # 保存最后一个章节
        if current_heading and current_steps:
            knowledge_items.append({
                "title": current_heading,
                "steps": current_steps,
                "type": "section"
            })
        
        # 如果没有解析出任何内容，返回整个文档
        if not knowledge_items:
            knowledge_items.append({
                "title": "完整文档",
                "content_preview": content[:500],
                "type": "raw"
            })
        
        return knowledge_items
    
    async def _generate_skills(self, knowledge_items: List[Dict]) -> int:
        """
        基于知识点生成技能
        
        Args:
            knowledge_items: 知识点列表
            
        Returns:
            int: 生成的技能数
        """
        if not self._llm_provider:
            return 0
        
        skills_count = 0
        for item in knowledge_items:
            try:
                # 构建技能生成的prompt
                prompt = self._build_skill_generation_prompt(item)
                
                # 调用LLM生成技能代码
                # 注意：这里简化处理，实际需要根据技能注册流程实现
                response = await self._llm_provider.generate(prompt)
                
                if response:
                    skills_count += 1
                    
            except Exception as e:
                logger.warning(f"生成技能失败: {e}")
        
        return skills_count
    
    def _build_skill_generation_prompt(self, knowledge_item: Dict) -> str:
        """
        构建技能生成的prompt
        
        Args:
            knowledge_item: 单个知识点
            
        Returns:
            str: prompt文本
        """
        title = knowledge_item.get("title", "未知")
        steps = knowledge_item.get("steps", [])
        
        steps_text = "\n".join(f"{i+1}. {step}" for i, step in enumerate(steps))
        
        return f"""
请根据以下操作步骤，生成自动化技能代码。

技能名称: {title}
操作步骤:
{steps_text}

请生成Python代码，使用pyautogui库模拟这些操作。
只生成代码，不要解释。
"""
    
    def get_capabilities(self) -> List[LearningCapability]:
        """返回本地文档学习源的能力列表"""
        return [
            LearningCapability(
                name="本地文档学习",
                source_type=self.source_type,
                description="从本地Markdown/文本文档提取知识并生成技能",
                supported_formats=["markdown", "text", ".md", ".txt"],
                supported_task_types=[
                    LearningTaskType.DOCUMENTATION.value,
                ]
            )
        ]
