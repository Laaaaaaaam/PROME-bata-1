"""
LLM响应解析器——会谈架构的防御性编程组件

负责解析LLM输出的JSON格式响应，处理各种异常情况：
- 非JSON文本
- JSON格式错误
- 字段缺失
- 空响应
"""

import json
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class ResponseParser:
    """LLM响应解析器"""
    
    @staticmethod
    def parse_opinion(raw_response: str) -> Dict[str, Any]:
        """
        解析角色评审意见响应
        
        期望格式：
        {
            "opinion": "评审意见文本",
            "confidence": 0.8,
            "suggested_modifications": ["修改项1", "修改项2"],
            "approved": true
        }
        
        Args:
            raw_response: LLM原始响应文本
        
        Returns:
            标准化的评审意见字典
        """
        default = {
            "opinion": "无法解析评审意见",
            "confidence": 0.3,
            "suggested_modifications": [],
            "approved": False,
            "parse_error": True,
        }
        
        if not raw_response or not raw_response.strip():
            logger.warning("LLM评审意见响应为空")
            return default
        
        # 尝试提取JSON块
        json_str = ResponseParser._extract_json(raw_response)
        if not json_str:
            logger.warning(f"LLM评审意见中未找到JSON块: {raw_response[:100]}")
            return default
        
        try:
            parsed = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning(f"LLM评审意见JSON解析失败: {e}")
            return default
        
        # 字段验证和补全
        result = {
            "opinion": parsed.get("opinion", default["opinion"]),
            "confidence": _clamp_float(parsed.get("confidence"), 0.0, 1.0),
            "suggested_modifications": parsed.get("suggested_modifications", []),
            "approved": parsed.get("approved", False),
            "parse_error": False,
        }
        
        # 类型校验
        if not isinstance(result["opinion"], str):
            result["opinion"] = str(result["opinion"])
        if not isinstance(result["suggested_modifications"], list):
            result["suggested_modifications"] = []
        
        return result
    
    @staticmethod
    def parse_arbitration(raw_response: str) -> Dict[str, Any]:
        """
        解析仲裁者裁决响应
        
        期望格式：
        {
            "final_decision": "approved",
            "final_proposal": "最终方案描述",
            "reasoning": "裁决理由",
            "confidence": 0.9
        }
        
        Args:
            raw_response: LLM原始响应文本
        
        Returns:
            标准化的裁决字典
        """
        default = {
            "final_decision": "rejected",
            "final_proposal": "无法解析裁决结果",
            "reasoning": "LLM响应格式错误",
            "confidence": 0.2,
            "parse_error": True,
        }
        
        if not raw_response or not raw_response.strip():
            logger.warning("LLM裁决响应为空")
            return default
        
        json_str = ResponseParser._extract_json(raw_response)
        if not json_str:
            logger.warning(f"LLM裁决中未找到JSON块: {raw_response[:100]}")
            return default
        
        try:
            parsed = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning(f"LLM裁决JSON解析失败: {e}")
            return default
        
        result = {
            "final_decision": parsed.get("final_decision", default["final_decision"]),
            "final_proposal": parsed.get("final_proposal", default["final_proposal"]),
            "reasoning": parsed.get("reasoning", default["reasoning"]),
            "confidence": _clamp_float(parsed.get("confidence"), 0.0, 1.0),
            "parse_error": False,
        }
        
        # 类型校验
        if not isinstance(result["final_decision"], str):
            result["final_decision"] = str(result["final_decision"])
        if not isinstance(result["final_proposal"], str):
            result["final_proposal"] = str(result["final_proposal"])
        if not isinstance(result["reasoning"], str):
            result["reasoning"] = str(result["reasoning"])
        
        return result
    
    @staticmethod
    def _extract_json(text: str) -> Optional[str]:
        """
        从文本中提取JSON块
        
        支持以下格式：
        1. 纯JSON: {...}
        2. Markdown代码块: ```json {...} ```
        3. 嵌入JSON: 一些文本 {...} 更多文本
        """
        text = text.strip()
        
        # 尝试Markdown代码块
        if "```" in text:
            start = text.find("```json")
            if start == -1:
                start = text.find("```")
            if start != -1:
                start += text[start:].find("\n") + 1
                end = text[start:].find("```")
                if end != -1:
                    return text[start:start + end].strip()
        
        # 尝试查找第一个 { 和最后一个 }
        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace > first_brace:
            return text[first_brace:last_brace + 1]
        
        return None


def _clamp_float(value: Any, min_val: float, max_val: float) -> float:
    """将值钳位到指定范围"""
    try:
        f = float(value)
        return max(min_val, min(max_val, f))
    except (TypeError, ValueError):
        return min_val
