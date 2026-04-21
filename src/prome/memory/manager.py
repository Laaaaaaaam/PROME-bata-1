from typing import List, Optional, Dict, Any
from ..interfaces.memory_abc import MemoryManager
from ..foundation.schemas import ExecutionLog, State, Hypothesis
from ..skills.bandit_models import BanditStat
from .context_ram import ContextRAM
from .vector_db import VectorDB
from .graph_db import GraphDB

class MemoryManagerImpl(MemoryManager):
    """Memory manager implementation"""
    
    def __init__(self):
        self.context = ContextRAM()
        self.vector_db = VectorDB()
        self.graph_db = GraphDB()
    
    def store_log(self, log: ExecutionLog) -> None:
        """
        持久化执行日志。
        实现应将结构化数据存入常规 DB，将语义向量存入 Pinecone，并将实体因果关系更新至 Neo4j。
        """
        # Store in context (short-term memory)
        self.context.add_execution_log(log)
        
        # Store in vector DB (for similarity search)
        self.vector_db.store_execution_log(log)
        
        # Store in graph DB (for relationship tracking)
        self.graph_db.store_execution_log(log)
    
    def retrieve_context(self, current_state: State, top_k: int = 5) -> Dict[str, Any]:
        """
        基于当前状态，从短期记忆、向量相似度记忆和图谱关联中召回综合上下文。
        """
        # Get recent execution logs from context
        recent_logs = self.context.get_recent_execution_logs(top_k)
        
        # Get similar logs from vector DB
        similar_ids = self.vector_db.retrieve_similar(str(current_state.features), top_k)
        similar_logs = []
        for log_id in similar_ids:
            log = self.context.get_execution_log_by_id(log_id)
            if log:
                similar_logs.append(log)
        
        # Get related items from graph DB
        related_ids = []
        if recent_logs:
            # Get related items for the most recent log
            recent_log_id = str(recent_logs[0].log_id)
            related_ids = self.graph_db.retrieve_related(recent_log_id, top_k)
        
        return {
            "recent_logs": recent_logs,
            "similar_logs": similar_logs,
            "related_ids": related_ids
        }
    
    def query_graph_attribution(self, error_pattern: str) -> Dict[str, Any]:
        """
        专门为 Middle Loop 提供：查询图谱数据库，多层归因寻找类似错误的共同前置节点。
        """
        # For now, return dummy data
        # In a real implementation, would query Neo4j for error patterns
        return {
            "common_causes": ["Parameter validation error", "API rate limit exceeded"],
            "confidence": 0.85,
            "recommendations": ["Add parameter validation", "Implement exponential backoff"]
        }
    
    # Additional methods for backward compatibility
    def store_execution_log(self, log: ExecutionLog) -> str:
        """Store an execution log"""
        self.store_log(log)
        return str(log.log_id)
    
    def retrieve_execution_logs(self, query: str, limit: int = 10) -> List[ExecutionLog]:
        """Retrieve execution logs based on query"""
        return self.context.get_recent_execution_logs(limit)
    
    def store_hypothesis(self, hypothesis: Hypothesis) -> str:
        """Store a hypothesis"""
        # Store in context
        self.context.add_hypothesis(hypothesis)
        
        # Store in vector DB
        self.vector_db.store_hypothesis(hypothesis)
        
        # Store in graph DB
        self.graph_db.store_hypothesis(hypothesis)
        
        return str(hypothesis.hypothesis_id)
    
    def retrieve_hypotheses(self, status: Optional[str] = None) -> List[Hypothesis]:
        """Retrieve hypotheses based on status"""
        return self.context.get_hypotheses_by_status(status)
    
    def update_hypothesis_status(self, hypothesis_id: str, status: str) -> bool:
        """Update hypothesis status"""
        hypothesis = self.context.get_hypothesis_by_id(hypothesis_id)
        if hypothesis:
            hypothesis.status = status
        return self.graph_db.update_hypothesis_status(hypothesis_id, status)

    def get_memory_stats(self) -> Dict[str, Any]:
        """获取记忆系统统计信息，避免外部访问内部属性"""
        return {
            "short_term": {
                "execution_logs": len(self.context.execution_logs),
                "hypotheses": len(self.context.hypotheses),
                "capacity": self.context.capacity,
            },
            "vector_db": {
                "enabled": self.vector_db.enabled if hasattr(self.vector_db, 'enabled') else False,
            },
            "graph_db": {
                "enabled": self.graph_db.enabled if hasattr(self.graph_db, 'enabled') else False,
            },
        }

    def get_recent_execution_logs(self, limit: int) -> List[ExecutionLog]:
        """委托方法，避免外部访问内部context"""
        return self.context.get_recent_execution_logs(limit)

    def search_similar_memories(self, query: str, limit: int) -> List[str]:
        """委托方法，避免外部访问内部vector_db"""
        return self.vector_db.retrieve_similar(query, limit)

    def get_short_term_memory_count(self) -> int:
        """获取短期记忆中的执行日志数量"""
        return len(self.context.execution_logs)

    def store_bandit_stat(self, stat: BanditStat) -> str:
        """存储 Bandit 统计到短期记忆"""
        return self.context.store_bandit_stat(stat)

    def retrieve_bandit_stat(self, key: str) -> Optional[BanditStat]:
        """从短期记忆检索 Bandit 统计"""
        return self.context.retrieve_bandit_stat(key)

    def retrieve_skill_evaluation(self, skill_id: str, version: str) -> Optional[dict]:
        """
        检索 SkillEvaluator 的沙盒评估结果（用作 UCB prior）。
        MVP 阶段返回 None（Phase 2 实现）。
        """
        return None