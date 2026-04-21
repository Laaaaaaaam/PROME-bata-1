from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from ..foundation.schemas import ExecutionLog, State

class MemoryManager(ABC):
    """
    认知记忆中枢的统一接口。
    封装 Context RAM (短期), VectorDB (语义检索), GraphDB (逻辑归因)。
    """
    
    @abstractmethod
    def store_log(self, log: ExecutionLog) -> None:
        """
        持久化执行日志。
        实现应将结构化数据存入常规 DB，将语义向量存入 Pinecone，并将实体因果关系更新至 Neo4j。
        """
        pass

    @abstractmethod
    def retrieve_context(self, current_state: State, top_k: int = 5) -> Dict[str, Any]:
        """
        基于当前状态，从短期记忆、向量相似度记忆和图谱关联中召回综合上下文。
        """
        pass

    @abstractmethod
    def query_graph_attribution(self, error_pattern: str) -> Dict[str, Any]:
        """
        专门为 Middle Loop 提供：查询图谱数据库，多层归因寻找类似错误的共同前置节点。
        """
        pass