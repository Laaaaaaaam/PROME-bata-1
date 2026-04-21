from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from ..foundation.schemas import Action

class SkillRegistry(ABC):
    """
    动作技能库管理器。
    负责高层指令的解析、执行以及 Outer Loop 生成的新技能的动态注入。
    """
    
    @abstractmethod
    def execute_skill(self, action: Action) -> Dict[str, Any]:
        """
        执行具体的动作基元，返回包含成功与否及环境反馈的字典。
        """
        pass

    @abstractmethod
    def get_available_skills(self) -> List[Dict[str, Any]]:
        """
        获取当前智能体可用的所有技能及其 Schema 描述，用于提供给 LLM 组装 prompt。
        """
        pass

    @abstractmethod
    def register_new_skill(self, skill_name: str, code_impl: str, schema_doc: str) -> bool:
        """
        Outer Loop 成功验证后 (Skill Distillation)，动态编译并注册新技能到库中。
        """
        pass