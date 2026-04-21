from typing import List, Optional
from ..foundation.schemas import ExecutionLog, Hypothesis
from ..core.config import settings

class GraphDB:
    """Graph database integration for Neo4j"""
    
    def __init__(self):
        self.enabled = bool(settings.neo4j_uri and settings.neo4j_username and settings.neo4j_password)
        if self.enabled:
            from neo4j import GraphDatabase
            self.driver = GraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_username, settings.neo4j_password)
            )
            self._ensure_constraints()
    
    def _ensure_constraints(self) -> None:
        try:
            with self.driver.session() as session:
                session.run(
                    "CREATE CONSTRAINT IF NOT EXISTS FOR (el:ExecutionLog) "
                    "REQUIRE el.id IS UNIQUE"
                )
                session.run(
                    "CREATE CONSTRAINT IF NOT EXISTS FOR (h:Hypothesis) "
                    "REQUIRE h.id IS UNIQUE"
                )
                session.run(
                    "CREATE CONSTRAINT IF NOT EXISTS FOR (s:State) "
                    "REQUIRE s.state_id IS UNIQUE"
                )
                session.run(
                    "CREATE INDEX IF NOT EXISTS FOR (s:State) ON (s.screen_hash)"
                )
                session.run(
                    "CREATE INDEX IF NOT EXISTS FOR (el:ExecutionLog) ON (el.session_id)"
                )
                session.run(
                    "CREATE INDEX IF NOT EXISTS FOR (h:Hypothesis) ON (h.lifecycle_state)"
                )
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"创建Neo4j约束/索引失败: {e}")
    
    def store_execution_log(self, log: ExecutionLog) -> str:
        """Store execution log in graph database"""
        if not self.enabled:
            return str(log.log_id)
        
        with self.driver.session() as session:
            session.run(
                """MERGE (el:ExecutionLog {id: $id})
                ON CREATE SET el.timestamp = $timestamp, el.success = $success,
                              el.created_at = $timestamp
                ON MATCH SET el.last_seen_at = $timestamp
                MERGE (a:Action {id: $action_id})
                ON CREATE SET a.skill_name = $skill_name
                MERGE (el)-[:HAS_ACTION]->(a)
                SET el += $log_data""",
                id=str(log.log_id),
                timestamp=log.timestamp.isoformat(),
                success=log.success,
                action_id=str(log.action.action_id),
                skill_name=log.action.skill_name,
                log_data={
                    "expected_outcome": log.expected_outcome,
                    "error_delta": log.error_delta
                }
            )
        return str(log.log_id)
    
    def store_hypothesis(self, hypothesis: Hypothesis) -> str:
        """Store hypothesis in graph database"""
        if not self.enabled:
            return str(hypothesis.hypothesis_id)
        
        with self.driver.session() as session:
            tx = session.begin_transaction()
            try:
                tx.run(
                    """MERGE (h:Hypothesis {id: $id})
                    ON CREATE SET h.created_at = $created_at, h.status = $status
                    ON MATCH SET h.status = $status, h.last_updated_at = $created_at
                    SET h += $hypothesis_data""",
                    id=str(hypothesis.hypothesis_id),
                    created_at=hypothesis.created_at.isoformat(),
                    status=hypothesis.status,
                    hypothesis_data={
                        "problem_statement": hypothesis.problem_statement,
                        "proposed_solution": hypothesis.proposed_solution,
                        "expected_improvement": hypothesis.expected_improvement
                    }
                )
                
                for log_id in hypothesis.source_log_ids:
                    tx.run(
                        """MATCH (h:Hypothesis {id: $hypothesis_id})
                        MATCH (el:ExecutionLog {id: $log_id})
                        MERGE (h)-[:DERIVED_FROM]->(el)""",
                        hypothesis_id=str(hypothesis.hypothesis_id),
                        log_id=str(log_id)
                    )
                
                tx.commit()
            except Exception:
                tx.rollback()
                raise
        return str(hypothesis.hypothesis_id)
    
    def retrieve_related(self, item_id: str, limit: int = 10) -> List[str]:
        """Retrieve related items from graph database"""
        if not self.enabled:
            return []
        
        with self.driver.session() as session:
            results = session.run(
                """MATCH (n {id: $item_id})-[r]-(m)
                RETURN m.id
                LIMIT $limit""",
                item_id=item_id,
                limit=limit
            )
            
            return [record['m.id'] for record in results]
    
    def update_hypothesis_status(self, hypothesis_id: str, status: str) -> bool:
        """Update hypothesis status in graph database"""
        if not self.enabled:
            return False
        
        with self.driver.session() as session:
            result = session.run(
                """MATCH (h:Hypothesis {id: $hypothesis_id})
                SET h.status = $status
                RETURN count(h) as updated""",
                hypothesis_id=hypothesis_id,
                status=status
            )
            
            return result.single()['updated'] > 0