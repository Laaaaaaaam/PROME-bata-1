"""
预期结果数据结构定义（验证机制阶段0）

定义结构化的预期结果，为后续验证机制提供数据基础。
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Literal


@dataclass
class ExpectedOutcome:
    """结构化的预期结果定义"""
    description: str  # 自然语言描述（向后兼容）
    verification_type: Literal["skip", "visual", "state", "custom"] = "skip"
    # 可选的结构化验证条件
    conditions: List[Dict[str, Any]] = field(default_factory=list)
    # 自定义验证函数名（仅当 verification_type="custom" 时使用）
    custom_verifier: Optional[str] = None
    
    @classmethod
    def from_string(cls, description: str) -> "ExpectedOutcome":
        """
        从字符串构造（向后兼容）
        
        Args:
            description: 预期结果描述
        
        Returns:
            ExpectedOutcome: 验证类型为 skip 的预期结果
        """
        return cls(description=description, verification_type="skip")
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "description": self.description,
            "verification_type": self.verification_type,
            "conditions": self.conditions,
            "custom_verifier": self.custom_verifier
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExpectedOutcome":
        """从字典构造"""
        return cls(
            description=data.get("description", ""),
            verification_type=data.get("verification_type", "skip"),
            conditions=data.get("conditions", []),
            custom_verifier=data.get("custom_verifier")
        )
