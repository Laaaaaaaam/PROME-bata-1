"""
Expected Outcome 工具函数

提供 expected_outcome 格式化和处理功能。
"""
from typing import Union, Dict, Any


def format_expected_outcome(expected_outcome: Union[str, Dict[str, Any]]) -> str:
    """
    格式化 expected_outcome 为字符串（兼容新旧格式）
    
    Args:
        expected_outcome: 字符串或 ExpectedOutcome 字典
        
    Returns:
        str: 格式化后的字符串
    """
    if isinstance(expected_outcome, dict):
        # 新格式：ExpectedOutcome 字典
        return expected_outcome.get("description", str(expected_outcome))
    else:
        # 旧格式：字符串
        return str(expected_outcome)
