"""
任务模板管理器

管理预定义的任务模板
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import json
import os
import logging

from ..core.types import TaskTemplate, TaskDescription

logger = logging.getLogger(__name__)


DEFAULT_TEMPLATES = [
    TaskTemplate(
        template_id="open_website",
        name="打开网页",
        description="打开指定的网页地址",
        category="browser",
        goal_template="打开网页 {url}",
        parameters={
            "url": {"type": "string", "description": "网页地址", "required": True},
        },
        default_context={"action": "browser_open"},
        example_usage="open_website --url=https://www.example.com",
    ),
    TaskTemplate(
        template_id="search_web",
        name="网页搜索",
        description="在搜索引擎中搜索指定内容",
        category="browser",
        goal_template="搜索 {query}",
        parameters={
            "query": {"type": "string", "description": "搜索关键词", "required": True},
            "engine": {"type": "string", "description": "搜索引擎", "default": "baidu"},
        },
        default_context={"action": "browser_search"},
        example_usage="search_web --query=Python教程 --engine=google",
    ),
    TaskTemplate(
        template_id="click_element",
        name="点击元素",
        description="点击屏幕上的指定元素",
        category="automation",
        goal_template="点击 {target}",
        parameters={
            "target": {"type": "string", "description": "目标元素描述", "required": True},
            "x": {"type": "integer", "description": "X坐标"},
            "y": {"type": "integer", "description": "Y坐标"},
        },
        default_context={"action": "mouse_click"},
        example_usage="click_element --target=登录按钮",
    ),
    TaskTemplate(
        template_id="type_text",
        name="输入文本",
        description="在当前位置输入文本",
        category="automation",
        goal_template="输入文本: {text}",
        parameters={
            "text": {"type": "string", "description": "要输入的文本", "required": True},
        },
        default_context={"action": "keyboard_type"},
        example_usage="type_text --text=Hello World",
    ),
    TaskTemplate(
        template_id="fill_form",
        name="填写表单",
        description="填写网页或应用中的表单",
        category="automation",
        goal_template="填写表单",
        parameters={
            "fields": {"type": "dict", "description": "表单字段和值"},
        },
        default_context={"action": "form_fill"},
        example_usage="fill_form --fields={'username': 'user1', 'password': 'pass123'}",
    ),
    TaskTemplate(
        template_id="take_screenshot",
        name="截取屏幕",
        description="截取当前屏幕并保存",
        category="vision",
        goal_template="截取屏幕截图",
        parameters={
            "region": {"type": "string", "description": "截图区域 (full/active/custom)"},
            "save_path": {"type": "string", "description": "保存路径"},
        },
        default_context={"action": "screenshot"},
        example_usage="take_screenshot --region=full",
    ),
    TaskTemplate(
        template_id="analyze_screen",
        name="分析屏幕",
        description="分析当前屏幕内容",
        category="vision",
        goal_template="分析当前屏幕内容",
        parameters={
            "focus": {"type": "string", "description": "关注点"},
        },
        default_context={"action": "screen_analyze"},
        example_usage="analyze_screen --focus=按钮",
    ),
    TaskTemplate(
        template_id="file_operation",
        name="文件操作",
        description="执行文件相关操作",
        category="file",
        goal_template="{operation} {filepath}",
        parameters={
            "operation": {"type": "string", "description": "操作类型", "required": True},
            "filepath": {"type": "string", "description": "文件路径", "required": True},
        },
        default_context={"action": "file_operation"},
        example_usage="file_operation --operation=打开 --filepath=/path/to/file.txt",
    ),
    TaskTemplate(
        template_id="send_email",
        name="发送邮件",
        description="发送电子邮件",
        category="communication",
        goal_template="发送邮件给 {recipient}",
        parameters={
            "recipient": {"type": "string", "description": "收件人", "required": True},
            "subject": {"type": "string", "description": "邮件主题"},
            "body": {"type": "string", "description": "邮件内容"},
        },
        default_context={"action": "email_send"},
        example_usage="send_email --recipient=user@example.com --subject=测试邮件",
    ),
    TaskTemplate(
        template_id="custom_task",
        name="自定义任务",
        description="创建自定义任务",
        category="general",
        goal_template="{goal}",
        parameters={
            "goal": {"type": "string", "description": "任务目标", "required": True},
        },
        default_context={},
        example_usage="custom_task --goal=完成某项任务",
    ),
]


class TemplateManager:
    """模板管理器"""
    
    def __init__(self, template_dir: Optional[str] = None):
        self.template_dir = template_dir
        self._templates: Dict[str, TaskTemplate] = {}
        
        for template in DEFAULT_TEMPLATES:
            self._templates[template.template_id] = template
        
        if template_dir and os.path.exists(template_dir):
            self._load_custom_templates()
    
    def _load_custom_templates(self) -> None:
        if not self.template_dir:
            return
        
        for filename in os.listdir(self.template_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(self.template_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    template = TaskTemplate(
                        template_id=data["template_id"],
                        name=data["name"],
                        description=data["description"],
                        category=data["category"],
                        goal_template=data["goal_template"],
                        parameters=data.get("parameters", {}),
                        default_context=data.get("default_context", {}),
                        example_usage=data.get("example_usage", ""),
                    )
                    
                    self._templates[template.template_id] = template
                    logger.info(f"加载自定义模板: {template.template_id}")
                    
                except Exception as e:
                    logger.warning(f"加载模板失败 {filename}: {e}")
    
    def get_template(self, template_id: str) -> Optional[TaskTemplate]:
        return self._templates.get(template_id)
    
    def list_templates(self, category: Optional[str] = None) -> List[TaskTemplate]:
        templates = list(self._templates.values())
        
        if category:
            templates = [t for t in templates if t.category == category]
        
        return templates
    
    def get_categories(self) -> List[str]:
        categories = set(t.category for t in self._templates.values())
        return sorted(list(categories))
    
    def register_template(self, template: TaskTemplate) -> bool:
        if template.template_id in self._templates:
            logger.warning(f"模板已存在: {template.template_id}")
            return False
        
        self._templates[template.template_id] = template
        logger.info(f"注册模板: {template.template_id}")
        return True
    
    def unregister_template(self, template_id: str) -> bool:
        if template_id not in self._templates:
            return False
        
        del self._templates[template_id]
        logger.info(f"注销模板: {template_id}")
        return True
    
    def create_task_from_template(
        self,
        template_id: str,
        **kwargs,
    ) -> Optional[TaskDescription]:
        template = self.get_template(template_id)
        if template is None:
            return None
        
        return template.create_task(**kwargs)
    
    def search_templates(self, query: str) -> List[TaskTemplate]:
        query_lower = query.lower()
        results = []
        
        for template in self._templates.values():
            if (query_lower in template.name.lower() or
                query_lower in template.description.lower() or
                query_lower in template.category.lower()):
                results.append(template)
        
        return results
    
    def export_templates(self, filepath: str) -> bool:
        try:
            data = {
                template_id: template.to_dict()
                for template_id, template in self._templates.items()
            }
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"导出模板到: {filepath}")
            return True
        except Exception as e:
            logger.error(f"导出模板失败: {e}")
            return False


_template_manager: Optional[TemplateManager] = None


def get_template_manager(template_dir: Optional[str] = None) -> TemplateManager:
    global _template_manager
    
    if _template_manager is None:
        _template_manager = TemplateManager(template_dir)
    
    return _template_manager
