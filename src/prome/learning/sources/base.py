"""
学习源抽象基类
定义所有学习源必须实现的接口
"""
from abc import ABC, abstractmethod
from typing import List

from ..types import LearningCapability, LearningEnvelope, LearningResult, LearningTask


class LearningSource(ABC):
    """
    学习源抽象基类
    
    所有学习源必须继承此类并实现抽象方法。
    设计原则：
    - 开闭原则：对扩展开放（添加新学习源），对修改封闭
    - 单一职责：每个学习源只负责一种学习方式
    - 依赖倒置：高层模块依赖抽象，不依赖具体实现
    """
    
    @property
    @abstractmethod
    def source_type(self) -> str:
        """
        学习源类型标识
        
        Returns:
            str: 学习源类型字符串（如 "web", "local_doc", "app_interaction"）
        """
        pass
    
    @abstractmethod
    async def can_handle(self, task: LearningTask) -> bool:
        """
        判断是否能处理该学习任务
        
        Args:
            task: 学习任务
            
        Returns:
            bool: 是否能处理
        """
        pass
    
    @abstractmethod
    async def learn(self, task: LearningTask) -> LearningResult:
        """
        执行学习任务
        
        Args:
            task: 学习任务
            
        Returns:
            LearningResult: 学习结果
        """
        pass
    
    def get_capabilities(self) -> List[LearningCapability]:
        """
        获取该学习源的能力列表
        
        子类可重写此方法返回具体的能力描述。
        默认返回空列表。
        
        Returns:
            List[LearningCapability]: 能力列表
        """
        return []
    
    def wrap_result(self, knowledge: any, metadata: dict = None) -> LearningEnvelope:
        """
        将学习结果包装为统一的信封格式
        
        Args:
            knowledge: 知识内容
            metadata: 元数据
            
        Returns:
            LearningEnvelope: 学习信封
        """
        return LearningEnvelope(
            source_type=self.source_type,
            knowledge=knowledge,
            metadata=metadata or {}
        )
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(source_type='{self.source_type}')"
