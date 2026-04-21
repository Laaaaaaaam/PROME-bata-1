"""
学习系统数据类型定义
定义学习源、学习结果、学习能力等核心数据结构
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class LearningSourceType(str, Enum):
    """学习源类型枚举"""
    WEB = "web"                    # 网页学习
    LOCAL_DOC = "local_doc"        # 本地文档学习
    APP_INTERACTION = "app_interaction"  # 应用操作学习
    API = "api"                    # API文档学习
    VIDEO = "video"                # 视频学习
    CUSTOM = "custom"              # 自定义学习源


class LearningTaskType(str, Enum):
    """学习任务类型枚举"""
    TUTORIAL = "tutorial"          # 教程学习
    GUIDE = "guide"                # 指南学习
    DOCUMENTATION = "documentation"  # 文档学习
    APP_WORKFLOW = "app_workflow"  # 应用工作流学习
    API_REFERENCE = "api_reference"  # API参考学习
    VIDEO_TUTORIAL = "video_tutorial"  # 视频教程学习


@dataclass
class LearningCapability:
    """学习能力描述"""
    name: str                    # 能力名称
    source_type: str             # 学习源类型
    description: str             # 能力描述
    supported_formats: List[str] = field(default_factory=list)  # 支持的格式
    supported_task_types: List[str] = field(default_factory=list)  # 支持的任务类型
    
    def can_handle(self, task_type: str) -> bool:
        """判断是否能处理指定任务类型"""
        return task_type in self.supported_task_types


@dataclass
class LearningTask:
    """学习任务"""
    task_id: str
    description: str             # 任务描述
    learning_type: str           # 学习类型（对应LearningTaskType）
    target_name: str             # 学习目标名称（如游戏名、应用名）
    source_url: Optional[str] = None  # 学习源URL（可选）
    local_path: Optional[str] = None  # 本地路径（可选）
    keywords: List[str] = field(default_factory=list)  # 学习关键词
    max_pages: int = 10          # 最多访问页面数
    timeout: float = 300.0       # 超时时间（秒）
    metadata: Dict[str, Any] = field(default_factory=dict)  # 额外元数据


@dataclass
class LearningResult:
    """学习结果"""
    success: bool
    source_type: str             # 学习源类型
    target_name: str             # 学习目标名称
    knowledge_items: List[Dict[str, Any]] = field(default_factory=list)  # 学到的知识项
    skills_generated: int = 0    # 生成的技能数
    skills_registered: int = 0   # 注册的技能数
    pages_visited: int = 0       # 访问的页面数
    duration_seconds: float = 0.0  # 学习耗时
    errors: List[str] = field(default_factory=list)  # 错误列表
    metadata: Dict[str, Any] = field(default_factory=dict)  # 元数据


@dataclass
class LearningEnvelope:
    """学习结果信封 - 统一包装格式"""
    source_type: str             # 学习源类型
    knowledge: Any               # 知识内容（任意类型，由各学习源自行定义）
    metadata: Dict[str, Any] = field(default_factory=dict)  # 元数据
    timestamp: datetime = field(default_factory=datetime.utcnow)  # 时间戳
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "source_type": self.source_type,
            "knowledge": self.knowledge if isinstance(self.knowledge, dict) else str(self.knowledge),
            "metadata": self.metadata,
            "timestamp": self.timestamp.isoformat()
        }
