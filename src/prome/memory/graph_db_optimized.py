"""
Graph database integration for Neo4j with connection pool support
"""
from typing import List, Optional
from ..foundation.schemas import ExecutionLog, Hypothesis
from ..core.config import settings
from ..database.neo4j_pool import get_neo4j_pool, Neo4jConnectionError
import logging

logger = logging.getLogger(__name__)


class GraphDB:
    """Graph database integration for Neo4j with connection pool"""
    
    def __init__(self):
        self.enabled = bool(settings.neo4j_uri and settings.neo4j_username and settings.neo4j_password)
        
        if not self.enabled:
            logger.warning("Neo4j配置不完整，图谱功能将不可用")
            return
        
        try:
            self._pool = get_neo4j_pool()
            logger.info("GraphDB初始化成功，使用连接池")
        except Exception as e:
            logger.error(f"GraphDB初始化失败: {e}")
            self.enabled = False
    
    def store_execution_log(self, log: ExecutionLog) -> str:
        """Store execution log in graph database"""
        if not self.enabled:
            return str(log.log_id)
        
        try:
            query = """
            CREATE (el:ExecutionLog {id: $id, timestamp: $timestamp, success: $success})
            CREATE (a:Action {id: $action_id, skill_name: $skill_name})
            CREATE (el)-[:HAS_ACTION]->(a)
            SET el += $log_data
            """
            
            parameters = {
                "id": str(log.log_id),
                "timestamp": log.timestamp.isoformat(),
                "success": log.success,
                "action_id": str(log.action.action_id),
                "skill_name": log.action.skill_name,
                "log_data": {
                    "expected_outcome": log.expected_outcome,
                    "error_delta": log.error_delta
                }
            }
            
            self._pool.execute_write(query, parameters)
            return str(log.log_id)
            
        except Exception as e:
            logger.error(f"存储执行日志失败: {e}")
            return str(log.log_id)
    
    def store_hypothesis(self, hypothesis: Hypothesis) -> str:
        """Store hypothesis in graph database"""
        if not self.enabled:
            return str(hypothesis.hypothesis_id)
        
        try:
            query = """
            CREATE (h:Hypothesis {id: $id, created_at: $created_at, status: $status})
            SET h += $hypothesis_data
            """
            
            parameters = {
                "id": str(hypothesis.hypothesis_id),
                "created_at": hypothesis.created_at.isoformat(),
                "status": hypothesis.status,
                "hypothesis_data": {
                    "problem_statement": hypothesis.problem_statement,
                    "proposed_solution": hypothesis.proposed_solution,
                    "expected_improvement": hypothesis.expected_improvement
                }
            }
            
            self._pool.execute_write(query, parameters)
            
            for log_id in hypothesis.source_log_ids:
                relation_query = """
                MATCH (h:Hypothesis {id: $hypothesis_id})
                MATCH (el:ExecutionLog {id: $log_id})
                CREATE (h)-[:DERIVED_FROM]->(el)
                """
                self._pool.execute_write(relation_query, {
                    "hypothesis_id": str(hypothesis.hypothesis_id),
                    "log_id": str(log_id)
                })
            
            return str(hypothesis.hypothesis_id)
            
        except Exception as e:
            logger.error(f"存储假设失败: {e}")
            return str(hypothesis.hypothesis_id)
    
    def retrieve_related(self, item_id: str, limit: int = 10) -> List[str]:
        """Retrieve related items from graph database"""
        if not self.enabled:
            return []
        
        try:
            query = """
            MATCH (n {id: $item_id})-[r]-(m)
            RETURN m.id
            LIMIT $limit
            """
            
            results = self._pool.execute_query(query, {
                "item_id": item_id,
                "limit": limit
            })
            
            return [record['m.id'] for record in results]
            
        except Exception as e:
            logger.error(f"检索相关项失败: {e}")
            return []
    
    def update_hypothesis_status(self, hypothesis_id: str, status: str) -> bool:
        """Update hypothesis status in graph database"""
        if not self.enabled:
            return False
        
        try:
            query = """
            MATCH (h:Hypothesis {id: $hypothesis_id})
            SET h.status = $status
            RETURN count(h) as updated
            """
            
            results = self._pool.execute_query(query, {
                "hypothesis_id": hypothesis_id,
                "status": status
            })
            
            return results[0]['updated'] > 0 if results else False
            
        except Exception as e:
            logger.error(f"更新假设状态失败: {e}")
            return False
    
    def get_pool_stats(self) -> dict:
        """Get connection pool statistics"""
        if not self.enabled:
            return {"enabled": False}
        
        try:
            return self._pool.get_stats()
        except Exception as e:
            logger.error(f"获取连接池统计失败: {e}")
            return {"error": str(e)}
