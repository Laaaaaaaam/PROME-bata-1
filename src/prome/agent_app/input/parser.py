"""
任务解析器

解析用户输入的任务描述，提取关键信息
"""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import logging

from ..core.types import TaskDescription, TaskPriority, TaskTemplate

logger = logging.getLogger(__name__)


@dataclass
class ParseResult:
    """解析结果"""
    success: bool
    task: Optional[TaskDescription] = None
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    extracted_info: Dict[str, Any] = field(default_factory=dict)


class TaskParser:
    """任务解析器"""
    
    PATTERNS = {
        "priority": re.compile(r'\[(?P<level>低|中|高|紧急|LOW|MEDIUM|HIGH|CRITICAL)\]', re.IGNORECASE),
        "template": re.compile(r'@(?P<template>\w+)'),
        "param": re.compile(r'--(?P<key>\w+)=(?P<value>[^\s]+)'),
        "context": re.compile(r'\{(?P<context>[^}]+)\}'),
        "target": re.compile(r'目标[：:]\s*(?P<goal>[^\n]+)'),
        "description": re.compile(r'描述[：:]\s*(?P<desc>[^\n]+)'),
    }
    
    PRIORITY_MAP = {
        "低": TaskPriority.LOW,
        "low": TaskPriority.LOW,
        "中": TaskPriority.MEDIUM,
        "medium": TaskPriority.MEDIUM,
        "高": TaskPriority.HIGH,
        "high": TaskPriority.HIGH,
        "紧急": TaskPriority.CRITICAL,
        "critical": TaskPriority.CRITICAL,
    }
    
    def __init__(self):
        self._custom_patterns: Dict[str, re.Pattern] = {}
    
    def add_pattern(self, name: str, pattern: str) -> None:
        self._custom_patterns[name] = re.compile(pattern)
    
    def parse(self, text: str, template: Optional[TaskTemplate] = None) -> ParseResult:
        if not text or not text.strip():
            return ParseResult(
                success=False,
                errors=["输入不能为空"],
            )
        
        text = text.strip()
        errors = []
        warnings = []
        extracted_info = {}
        
        priority = TaskPriority.MEDIUM
        priority_match = self.PATTERNS["priority"].search(text)
        if priority_match:
            level = priority_match.group("level").lower()
            priority = self.PRIORITY_MAP.get(level, TaskPriority.MEDIUM)
            extracted_info["priority_raw"] = priority_match.group("level")
        
        template_id = None
        template_match = self.PATTERNS["template"].search(text)
        if template_match:
            template_id = template_match.group("template")
            extracted_info["template_id"] = template_id
        
        params = {}
        for param_match in self.PATTERNS["param"].finditer(text):
            key = param_match.group("key")
            value = param_match.group("value")
            params[key] = value
        extracted_info["params"] = params
        
        context = {}
        for context_match in self.PATTERNS["context"].finditer(text):
            context_str = context_match.group("context")
            try:
                import json
                parsed_context = json.loads(f"{{{context_str}}}")
                context.update(parsed_context)
            except json.JSONDecodeError:
                warnings.append(f"无法解析上下文: {context_str}")
        extracted_info["context"] = context
        
        goal = ""
        goal_match = self.PATTERNS["target"].search(text)
        if goal_match:
            goal = goal_match.group("goal").strip()
        else:
            clean_text = self._clean_text(text)
            goal = clean_text
        
        description = ""
        desc_match = self.PATTERNS["description"].search(text)
        if desc_match:
            description = desc_match.group("desc").strip()
        
        if template:
            task = template.create_task(**params)
            task.goal = goal or task.goal
            task.description = description or task.description
            task.priority = priority
            task.context.update(context)
        else:
            task = TaskDescription(
                goal=goal,
                description=description,
                context=context,
                priority=priority,
                template_id=template_id,
                parameters=params,
            )
        
        if not task.goal:
            errors.append("未能提取任务目标")
        
        return ParseResult(
            success=len(errors) == 0,
            task=task if len(errors) == 0 else None,
            errors=errors,
            warnings=warnings,
            extracted_info=extracted_info,
        )
    
    def _clean_text(self, text: str) -> str:
        for pattern in self.PATTERNS.values():
            text = pattern.sub("", text)
        
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    def parse_multiline(self, lines: List[str]) -> ParseResult:
        full_text = "\n".join(lines)
        return self.parse(full_text)
    
    def extract_keywords(self, text: str) -> List[str]:
        keywords = []
        
        action_keywords = [
            "打开", "关闭", "点击", "输入", "搜索", "查找",
            "复制", "粘贴", "删除", "创建", "修改", "保存",
            "open", "close", "click", "type", "search", "find",
            "copy", "paste", "delete", "create", "modify", "save",
        ]
        
        target_keywords = [
            "文件", "文件夹", "网页", "应用", "窗口", "按钮",
            "输入框", "链接", "图片", "视频", "文档",
            "file", "folder", "webpage", "app", "window", "button",
            "input", "link", "image", "video", "document",
        ]
        
        text_lower = text.lower()
        
        for keyword in action_keywords:
            if keyword.lower() in text_lower:
                keywords.append(keyword)
        
        for keyword in target_keywords:
            if keyword.lower() in text_lower:
                keywords.append(keyword)
        
        return list(set(keywords))
    
    def suggest_improvements(self, text: str) -> List[str]:
        suggestions = []
        
        if not re.search(r'目标[：:]', text) and not re.search(r'goal[：:]', text, re.IGNORECASE):
            suggestions.append("建议使用 '目标: xxx' 格式明确任务目标")
        
        if not self.PATTERNS["priority"].search(text):
            suggestions.append("可以使用 '[高/中/低]' 标记任务优先级")
        
        if not self.PATTERNS["context"].search(text):
            suggestions.append("可以使用 '{key: value}' 格式添加上下文信息")
        
        keywords = self.extract_keywords(text)
        if not keywords:
            suggestions.append("建议添加具体的操作动词和目标对象")
        
        return suggestions
