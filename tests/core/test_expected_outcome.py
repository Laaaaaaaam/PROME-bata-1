"""
预期结果数据结构单元测试（验证机制阶段0）
"""
import pytest
from src.prome.core.expected_outcome import ExpectedOutcome


class TestExpectedOutcome:
    """测试 ExpectedOutcome 数据类"""
    
    def test_create_from_string(self):
        """测试从字符串构造"""
        outcome = ExpectedOutcome.from_string("文件下载成功")
        
        assert outcome.description == "文件下载成功"
        assert outcome.verification_type == "skip"
        assert outcome.conditions == []
        assert outcome.custom_verifier is None
    
    def test_create_direct(self):
        """测试直接构造"""
        outcome = ExpectedOutcome(
            description="文件已下载",
            verification_type="state",
            conditions=[{"type": "file_exists", "path": "report.pdf"}]
        )
        
        assert outcome.description == "文件已下载"
        assert outcome.verification_type == "state"
        assert len(outcome.conditions) == 1
        assert outcome.conditions[0]["type"] == "file_exists"
    
    def test_create_visual(self):
        """测试创建视觉验证类型"""
        outcome = ExpectedOutcome(
            description="按钮已点击",
            verification_type="visual",
            conditions=[{"type": "element_visible", "selector": "#btn"}]
        )
        
        assert outcome.verification_type == "visual"
    
    def test_create_custom(self):
        """测试创建自定义验证类型"""
        outcome = ExpectedOutcome(
            description="自定义验证",
            verification_type="custom",
            custom_verifier="my_custom_verifier"
        )
        
        assert outcome.verification_type == "custom"
        assert outcome.custom_verifier == "my_custom_verifier"
    
    def test_to_dict(self):
        """测试转换为字典"""
        outcome = ExpectedOutcome(
            description="测试描述",
            verification_type="state",
            conditions=[{"type": "file_exists", "path": "test.txt"}],
            custom_verifier=None
        )
        
        result = outcome.to_dict()
        
        assert result["description"] == "测试描述"
        assert result["verification_type"] == "state"
        assert result["conditions"] == [{"type": "file_exists", "path": "test.txt"}]
        assert result["custom_verifier"] is None
    
    def test_from_dict(self):
        """测试从字典构造"""
        data = {
            "description": "字典构造",
            "verification_type": "visual",
            "conditions": [{"type": "text_present", "text": "成功"}],
            "custom_verifier": None
        }
        
        outcome = ExpectedOutcome.from_dict(data)
        
        assert outcome.description == "字典构造"
        assert outcome.verification_type == "visual"
        assert len(outcome.conditions) == 1
        assert outcome.conditions[0]["text"] == "成功"
    
    def test_from_dict_minimal(self):
        """测试从最小字典构造"""
        data = {"description": "最小构造"}
        
        outcome = ExpectedOutcome.from_dict(data)
        
        assert outcome.description == "最小构造"
        assert outcome.verification_type == "skip"
        assert outcome.conditions == []
        assert outcome.custom_verifier is None
    
    def test_round_trip(self):
        """测试字典往返转换"""
        original = ExpectedOutcome(
            description="往返测试",
            verification_type="state",
            conditions=[{"type": "file_exists", "path": "test.pdf"}]
        )
        
        data = original.to_dict()
        restored = ExpectedOutcome.from_dict(data)
        
        assert restored.description == original.description
        assert restored.verification_type == original.verification_type
        assert restored.conditions == original.conditions
        assert restored.custom_verifier == original.custom_verifier


class TestInferVerificationType:
    """测试 infer_verification_type 函数"""
    
    def test_infer_verification_type(self):
        """测试验证类型推断"""
        from src.prome.brains.planner import infer_verification_type
        
        # 文件/数据操作 → state
        assert infer_verification_type("打开文件") == "state"
        assert infer_verification_type("创建新文档") == "state"
        assert infer_verification_type("下载报告") == "state"
        assert infer_verification_type("保存配置") == "state"
        assert infer_verification_type("生成PDF") == "state"
        
        # UI交互操作 → visual
        assert infer_verification_type("点击按钮") == "visual"
        assert infer_verification_type("选择下拉框") == "visual"
        assert infer_verification_type("输入文本") == "visual"
        assert infer_verification_type("滚动页面") == "visual"
        assert infer_verification_type("拖拽元素") == "visual"
        
        # 确定性配置操作 → skip
        assert infer_verification_type("设置参数") == "skip"
        assert infer_verification_type("配置选项") == "skip"
        assert infer_verification_type("修改设置") == "skip"
        assert infer_verification_type("切换模式") == "skip"
        
        # 时间操作 → skip
        assert infer_verification_type("等待5秒") == "skip"
        assert infer_verification_type("延迟执行") == "skip"
        assert infer_verification_type("暂停操作") == "skip"
        
        # 默认 → skip
        assert infer_verification_type("普通操作") == "skip"
        assert infer_verification_type("") == "skip"


class TestPlannerGenerateExpectedOutcome:
    """测试 Planner.generate_expected_outcome 方法"""
    
    def test_generate_from_action_description(self):
        """测试从动作描述生成"""
        from src.prome.brains.planner import Planner
        
        outcome = Planner.generate_expected_outcome("点击下载报告")
        
        assert outcome.description == "点击下载报告"
        assert outcome.verification_type == "state"  # "下载"匹配state规则
    
    def test_generate_with_custom_description(self):
        """测试自定义描述"""
        from src.prome.brains.planner import Planner
        
        outcome = Planner.generate_expected_outcome(
            action_description="打开文件",
            description="文件应该已经打开并显示内容"
        )
        
        assert outcome.description == "文件应该已经打开并显示内容"
        assert outcome.verification_type == "state"  # 基于 action_description 推断
    
    def test_generate_skip_type(self):
        """测试生成 skip 类型"""
        from src.prome.brains.planner import Planner
        
        outcome = Planner.generate_expected_outcome("设置参数为默认值")
        
        assert outcome.verification_type == "skip"


class TestNormalizeExpectedOutcome:
    """测试 _normalize_expected_outcome 函数"""
    
    def test_normalize_string(self):
        """测试标准化字符串"""
        from src.prome.loops.inner import _normalize_expected_outcome
        
        result = _normalize_expected_outcome("文件下载成功")
        
        assert isinstance(result, ExpectedOutcome)
        assert result.description == "文件下载成功"
        assert result.verification_type == "skip"
    
    def test_normalize_expected_outcome(self):
        """测试标准化 ExpectedOutcome 对象"""
        from src.prome.loops.inner import _normalize_expected_outcome
        
        original = ExpectedOutcome(
            description="测试",
            verification_type="state",
            conditions=[{"type": "file_exists", "path": "test.txt"}]
        )
        
        result = _normalize_expected_outcome(original)
        
        assert result is original  # 同一个对象
        assert result.verification_type == "state"
    
    def test_normalize_dict(self):
        """测试标准化字典"""
        from src.prome.loops.inner import _normalize_expected_outcome
        
        data = {
            "description": "字典格式",
            "verification_type": "visual",
            "conditions": []
        }
        
        result = _normalize_expected_outcome(data)
        
        assert isinstance(result, ExpectedOutcome)
        assert result.description == "字典格式"
        assert result.verification_type == "visual"
    
    def test_normalize_none(self):
        """测试标准化 None"""
        from src.prome.loops.inner import _normalize_expected_outcome
        
        result = _normalize_expected_outcome(None)
        
        assert isinstance(result, ExpectedOutcome)
        assert result.description == ""
        assert result.verification_type == "skip"
    
    def test_normalize_other_type(self):
        """测试标准化其他类型"""
        from src.prome.loops.inner import _normalize_expected_outcome
        
        result = _normalize_expected_outcome(123)
        
        assert isinstance(result, ExpectedOutcome)
        assert result.description == "123"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
