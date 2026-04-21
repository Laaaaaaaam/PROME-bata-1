"""
接口层导出——统一接口访问入口

双轨接口体系：
- ABC 基类：用于需要强制实例化的场景（严格名义子类型）
- typing.Protocol：用于核心层和brains层的轻量级协议（结构化子类型）
"""

from .memory_abc import MemoryManager
from .skill_abc import SkillRegistry
from .sandbox_abc import SimulationSandbox

__all__ = [
    "MemoryManager",
    "SkillRegistry",
    "SimulationSandbox",
]
