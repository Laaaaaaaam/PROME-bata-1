"""
任务验证器

验证任务描述的有效性和完整性
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
import re
import logging

from ..core.types import TaskDescription, TaskPriority

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """验证结果"""
    valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    score: float = 0.0


class TaskValidator:
    """任务验证器"""
    
    MIN_GOAL_LENGTH = 5
    MAX_GOAL_LENGTH = 500
    MAX_DESCRIPTION_LENGTH = 2000
    
    FORBIDDEN_PATTERNS = [
        re.compile(r'rm\s+-rf', re.IGNORECASE),
        re.compile(r'del\s+/', re.IGNORECASE),
        re.compile(r'format\s+', re.IGNORECASE),
        re.compile(r'sudo\s+', re.IGNORECASE),
        re.compile(r'chmod\s+777', re.IGNORECASE),
    ]
    
    REQUIRED_ELEMENTS = {
        "action": ["打开", "关闭", "点击", "输入", "搜索", "创建", "删除", "修改", "保存",
                   "open", "close", "click", "type", "search", "create", "delete", "modify", "save"],
        "target": ["文件", "网页", "应用", "窗口", "按钮", "链接", "文档", "文件夹",
                   "file", "webpage", "app", "window", "button", "link", "document", "folder"],
    }
    
    def __init__(self):
        self._custom_rules: List[callable] = []
    
    def add_rule(self, rule: callable) -> None:
        self._custom_rules.append(rule)
    
    def validate(self, task: TaskDescription) -> ValidationResult:
        errors = []
        warnings = []
        suggestions = []
        score = 100.0
        
        goal_result = self._validate_goal(task.goal)
        errors.extend(goal_result["errors"])
        warnings.extend(goal_result["warnings"])
        suggestions.extend(goal_result["suggestions"])
        score -= goal_result["penalty"]
        
        desc_result = self._validate_description(task.description)
        errors.extend(desc_result["errors"])
        warnings.extend(desc_result["warnings"])
        suggestions.extend(desc_result["suggestions"])
        score -= desc_result["penalty"]
        
        context_result = self._validate_context(task.context)
        errors.extend(context_result["errors"])
        warnings.extend(context_result["warnings"])
        suggestions.extend(context_result["suggestions"])
        score -= context_result["penalty"]
        
        security_result = self._validate_security(task)
        errors.extend(security_result["errors"])
        warnings.extend(security_result["warnings"])
        score -= security_result["penalty"]
        
        completeness_result = self._validate_completeness(task)
        warnings.extend(completeness_result["warnings"])
        suggestions.extend(completeness_result["suggestions"])
        score -= completeness_result["penalty"]
        
        for rule in self._custom_rules:
            try:
                rule_result = rule(task)
                if rule_result:
                    errors.extend(rule_result.get("errors", []))
                    warnings.extend(rule_result.get("warnings", []))
                    suggestions.extend(rule_result.get("suggestions", []))
                    score -= rule_result.get("penalty", 0)
            except Exception as e:
                logger.warning(f"自定义规则执行失败: {e}")
        
        score = max(0.0, min(100.0, score))
        
        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            suggestions=suggestions,
            score=score,
        )
    
    def _validate_goal(self, goal: str) -> Dict[str, Any]:
        result = {
            "errors": [],
            "warnings": [],
            "suggestions": [],
            "penalty": 0.0,
        }
        
        if not goal or not goal.strip():
            result["errors"].append("任务目标不能为空")
            result["penalty"] = 50.0
            return result
        
        if len(goal) < self.MIN_GOAL_LENGTH:
            result["errors"].append(f"任务目标太短，至少需要 {self.MIN_GOAL_LENGTH} 个字符")
            result["penalty"] = 20.0
        elif len(goal) > self.MAX_GOAL_LENGTH:
            result["warnings"].append(f"任务目标过长，建议不超过 {self.MAX_GOAL_LENGTH} 个字符")
            result["penalty"] = 5.0
        
        if goal.strip() == goal:
            pass
        else:
            result["warnings"].append("任务目标首尾有多余空格")
            result["penalty"] = 2.0
        
        has_action = any(
            action in goal.lower()
            for action in self.REQUIRED_ELEMENTS["action"]
        )
        if not has_action:
            result["suggestions"].append("建议在目标中包含明确的动作词（如：打开、点击、搜索等）")
            result["penalty"] += 5.0
        
        has_target = any(
            target in goal.lower()
            for target in self.REQUIRED_ELEMENTS["target"]
        )
        if not has_target:
            result["suggestions"].append("建议在目标中指明操作对象（如：文件、网页、应用等）")
            result["penalty"] += 5.0
        
        return result
    
    def _validate_description(self, description: str) -> Dict[str, Any]:
        result = {
            "errors": [],
            "warnings": [],
            "suggestions": [],
            "penalty": 0.0,
        }
        
        if description and len(description) > self.MAX_DESCRIPTION_LENGTH:
            result["warnings"].append(f"任务描述过长，建议不超过 {self.MAX_DESCRIPTION_LENGTH} 个字符")
            result["penalty"] = 5.0
        
        return result
    
    def _validate_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        result = {
            "errors": [],
            "warnings": [],
            "suggestions": [],
            "penalty": 0.0,
        }
        
        if not context:
            result["suggestions"].append("建议添加上下文信息以帮助系统更好地理解任务")
            result["penalty"] = 3.0
            return result
        
        for key, value in context.items():
            if not isinstance(key, str):
                result["errors"].append(f"上下文键必须是字符串类型: {key}")
                result["penalty"] += 5.0
            
            if value is None:
                result["warnings"].append(f"上下文键 '{key}' 的值为空")
                result["penalty"] += 1.0
        
        return result
    
    def _validate_security(self, task: TaskDescription) -> Dict[str, Any]:
        result = {
            "errors": [],
            "warnings": [],
            "penalty": 0.0,
        }
        
        full_text = f"{task.goal} {task.description}"
        
        for pattern in self.FORBIDDEN_PATTERNS:
            if pattern.search(full_text):
                result["errors"].append(f"检测到潜在的危险操作模式")
                result["penalty"] = 100.0
                break
        
        return result
    
    def _validate_completeness(self, task: TaskDescription) -> Dict[str, Any]:
        result = {
            "warnings": [],
            "suggestions": [],
            "penalty": 0.0,
        }
        
        if task.priority == TaskPriority.CRITICAL:
            if not task.description:
                result["warnings"].append("紧急任务建议添加详细描述")
                result["penalty"] += 5.0
        
        if task.template_id:
            result["suggestions"].append(f"使用模板 '{task.template_id}' 可确保任务格式规范")
        
        return result
    
    def quick_validate(self, text: str) -> bool:
        if not text or len(text.strip()) < self.MIN_GOAL_LENGTH:
            return False
        
        for pattern in self.FORBIDDEN_PATTERNS:
            if pattern.search(text):
                return False
        
        return True
