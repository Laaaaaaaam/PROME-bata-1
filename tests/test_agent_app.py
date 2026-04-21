"""
PROME Agent Application 测试模块
"""

import unittest
from uuid import uuid4

from prome.agent_app.core.types import (
    TaskDescription,
    TaskPriority,
    TaskStatus,
    OperationPlan,
    OperationStep,
    StepStatus,
    ExecutionState,
    ScreenInfo,
    LogEntry,
    ProgressInfo,
)
from prome.agent_app.core.config import AgentConfig
from prome.agent_app.input.parser import TaskParser
from prome.agent_app.input.validator import TaskValidator
from prome.agent_app.input.templates import TemplateManager


class TestTypes(unittest.TestCase):
    """测试核心类型"""
    
    def test_task_description(self):
        task = TaskDescription(
            goal="测试任务",
            priority=TaskPriority.HIGH,
        )
        
        self.assertEqual(task.goal, "测试任务")
        self.assertEqual(task.priority, TaskPriority.HIGH)
        self.assertIsNotNone(task.task_id)
        
        task_dict = task.to_dict()
        self.assertIn("goal", task_dict)
        self.assertIn("priority", task_dict)
    
    def test_operation_step(self):
        step = OperationStep(
            step_id=1,
            action_type="click",
            target="按钮",
            operation="点击",
            expected_result="成功点击",
        )
        
        self.assertEqual(step.step_id, 1)
        self.assertEqual(step.status, StepStatus.PENDING)
        
        step_dict = step.to_dict()
        self.assertIn("step_id", step_dict)
        self.assertIn("action_type", step_dict)
    
    def test_execution_state(self):
        state = ExecutionState(
            task_id=uuid4(),
            status=TaskStatus.RUNNING,
            current_step=5,
            total_steps=10,
        )
        
        self.assertEqual(state.status, TaskStatus.RUNNING)
        self.assertEqual(state.progress_percent, 0)
        
        state_dict = state.to_dict()
        self.assertIn("task_id", state_dict)
        self.assertIn("status", state_dict)


class TestParser(unittest.TestCase):
    """测试任务解析器"""
    
    def setUp(self):
        self.parser = TaskParser()
    
    def test_parse_simple_task(self):
        result = self.parser.parse("打开浏览器")
        
        self.assertTrue(result.success)
        self.assertIsNotNone(result.task)
        self.assertEqual(result.task.goal, "打开浏览器")
    
    def test_parse_with_priority(self):
        result = self.parser.parse("[高] 打开浏览器")
        
        self.assertTrue(result.success)
        self.assertEqual(result.task.priority, TaskPriority.HIGH)
    
    def test_parse_with_params(self):
        result = self.parser.parse("搜索 --query=Python教程")
        
        self.assertTrue(result.success)
        self.assertIn("query", result.extracted_info["params"])
    
    def test_parse_empty(self):
        result = self.parser.parse("")
        
        self.assertFalse(result.success)
        self.assertIn("输入不能为空", result.errors)


class TestValidator(unittest.TestCase):
    """测试任务验证器"""
    
    def setUp(self):
        self.validator = TaskValidator()
    
    def test_validate_valid_task(self):
        task = TaskDescription(
            goal="打开浏览器并搜索Python教程",
        )
        
        result = self.validator.validate(task)
        
        self.assertTrue(result.valid)
    
    def test_validate_empty_goal(self):
        task = TaskDescription(goal="")
        
        result = self.validator.validate(task)
        
        self.assertFalse(result.valid)
    
    def test_validate_short_goal(self):
        task = TaskDescription(goal="测试")
        
        result = self.validator.validate(task)
        
        self.assertFalse(result.valid)


class TestTemplates(unittest.TestCase):
    """测试模板管理器"""
    
    def setUp(self):
        self.manager = TemplateManager()
    
    def test_list_templates(self):
        templates = self.manager.list_templates()
        
        self.assertGreater(len(templates), 0)
    
    def test_get_template(self):
        template = self.manager.get_template("open_website")
        
        self.assertIsNotNone(template)
        self.assertEqual(template.name, "打开网页")
    
    def test_create_task_from_template(self):
        task = self.manager.create_task_from_template(
            "open_website",
            url="https://example.com",
        )
        
        self.assertIsNotNone(task)
        self.assertIn("example.com", task.goal)


class TestConfig(unittest.TestCase):
    """测试配置管理"""
    
    def test_default_config(self):
        config = AgentConfig()
        
        self.assertIsNotNone(config.llm)
        self.assertIsNotNone(config.vision)
        self.assertIsNotNone(config.workflow)
        self.assertIsNotNone(config.ui)
    
    def test_config_to_dict(self):
        config = AgentConfig()
        config_dict = config.to_dict()
        
        self.assertIn("llm", config_dict)
        self.assertIn("vision", config_dict)
        self.assertIn("workflow", config_dict)


if __name__ == "__main__":
    unittest.main()
