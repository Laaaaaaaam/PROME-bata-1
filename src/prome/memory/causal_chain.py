from typing import List, Optional, Dict, Any, Tuple
from uuid import UUID
from ..foundation.schemas import CausalEntity, CausalRelation, CausalPath, ImpactAssessment
from ..core.config import settings
from ..core.logger import logger
from datetime import datetime


class CausalChainAnalyzer:
    """因果链分析器 - 基于Neo4j的因果链分析和管理"""
    
    def __init__(self):
        self.enabled = bool(settings.neo4j_uri and settings.neo4j_username and settings.neo4j_password)
        if self.enabled:
            try:
                from neo4j import GraphDatabase
                self.driver = GraphDatabase.driver(
                    settings.neo4j_uri,
                    auth=(settings.neo4j_username, settings.neo4j_password)
                )
                logger.info("Neo4j driver initialized for CausalChainAnalyzer")
            except Exception as e:
                logger.error(f"Failed to initialize Neo4j driver: {e}")
                self.enabled = False
        else:
            logger.warning("Neo4j not configured, CausalChainAnalyzer running in limited mode")
            self.driver = None
    
    def close(self):
        """关闭数据库连接"""
        if self.driver:
            self.driver.close()
    
    def create_entity(self, entity: CausalEntity) -> Optional[str]:
        """创建因果实体节点"""
        if not self.enabled:
            logger.warning("Neo4j not enabled, cannot create entity")
            return None
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    CREATE (ce:CausalEntity {
                        id: $id,
                        name: $name,
                        entity_type: $entity_type,
                        description: $description,
                        properties: $properties,
                        created_at: $created_at,
                        updated_at: $updated_at
                    })
                    RETURN ce.id as entity_id
                    """,
                    id=str(entity.entity_id),
                    name=entity.name,
                    entity_type=entity.entity_type,
                    description=entity.description or "",
                    properties=entity.properties,
                    created_at=entity.created_at.isoformat(),
                    updated_at=entity.updated_at.isoformat()
                )
                
                record = result.single()
                if record:
                    logger.info(f"Created causal entity: {entity.name}")
                    return record['entity_id']
                return None
        except Exception as e:
            logger.error(f"Error creating causal entity: {e}")
            return None
    
    def create_relation(self, relation: CausalRelation) -> Optional[str]:
        """创建因果关系关系"""
        if not self.enabled:
            logger.warning("Neo4j not enabled, cannot create relation")
            return None
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (source:CausalEntity {id: $source_id})
                    MATCH (target:CausalEntity {id: $target_id})
                    CREATE (source)-[r:CAUSAL_RELATION {
                        id: $relation_id,
                        relation_type: $relation_type,
                        weight: $weight,
                        confidence: $confidence,
                        description: $description,
                        evidence: $evidence,
                        created_at: $created_at
                    }]->(target)
                    RETURN r.id as relation_id
                    """,
                    source_id=str(relation.source_entity_id),
                    target_id=str(relation.target_entity_id),
                    relation_id=str(relation.relation_id),
                    relation_type=relation.relation_type,
                    weight=relation.weight,
                    confidence=relation.confidence,
                    description=relation.description or "",
                    evidence=relation.evidence,
                    created_at=relation.created_at.isoformat()
                )
                
                record = result.single()
                if record:
                    logger.info(f"Created causal relation: {relation.relation_id}")
                    return record['relation_id']
                return None
        except Exception as e:
            logger.error(f"Error creating causal relation: {e}")
            return None
    
    def get_entity(self, entity_id: UUID) -> Optional[Dict[str, Any]]:
        """获取实体详情"""
        if not self.enabled:
            return None
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (ce:CausalEntity {id: $entity_id})
                    RETURN ce.id as id, ce.name as name, ce.entity_type as entity_type,
                           ce.description as description, ce.properties as properties,
                           ce.created_at as created_at, ce.updated_at as updated_at
                    """,
                    entity_id=str(entity_id)
                )
                
                record = result.single()
                if record:
                    return dict(record)
                return None
        except Exception as e:
            logger.error(f"Error getting entity: {e}")
            return None
    
    def find_causal_paths(self, start_entity_id: UUID, end_entity_id: UUID, 
                         max_depth: int = 5) -> List[CausalPath]:
        """查找两个实体之间的所有因果路径"""
        if not self.enabled:
            return []
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH path = (start:CausalEntity {id: $start_id})-[:CAUSAL_RELATION*1..{max_depth}]->(end:CausalEntity {id: $end_id})
                    RETURN [node in nodes(path) | node.id] as entity_ids,
                           [rel in relationships(path) | rel.id] as relation_ids,
                           [rel in relationships(path) | rel.weight] as weights,
                           length(path) as path_length
                    ORDER BY path_length
                    LIMIT 10
                    """.replace("{max_depth}", str(max_depth)),
                    start_id=str(start_entity_id),
                    end_id=str(end_entity_id)
                )
                
                paths = []
                for record in result:
                    weights = record['weights']
                    total_weight = sum(weights) / len(weights) if weights else 0.0
                    
                    path = CausalPath(
                        entity_ids=[UUID(eid) for eid in record['entity_ids']],
                        relation_ids=[UUID(rid) for rid in record['relation_ids']],
                        total_weight=total_weight,
                        path_length=record['path_length']
                    )
                    paths.append(path)
                
                logger.info(f"Found {len(paths)} causal paths")
                return paths
        except Exception as e:
            logger.error(f"Error finding causal paths: {e}")
            return []
    
    def assess_impact(self, entity_id: UUID, depth: int = 3) -> Optional[ImpactAssessment]:
        """评估实体的影响范围和强度"""
        if not self.enabled:
            return None
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (source:CausalEntity {id: $entity_id})-[:CAUSAL_RELATION*1..{depth}]->(affected:CausalEntity)
                    WITH source, affected, 
                         [rel in relationships((source)-[*]->(affected)) | rel.weight] as weights
                    RETURN affected.id as entity_id,
                           affected.name as entity_name,
                           avg(weights) as avg_weight,
                           count(relationships((source)-[*]->(affected))) as path_count
                    """.replace("{depth}", str(depth)),
                    entity_id=str(entity_id)
                )
                
                direct_impacts = []
                indirect_impacts = []
                total_impact_score = 0.0
                affected_entities_count = 0
                
                for record in result:
                    impact = {
                        "entity_id": record['entity_id'],
                        "entity_name": record['entity_name'],
                        "avg_weight": record['avg_weight'],
                        "path_count": record['path_count']
                    }
                    
                    if record['path_count'] == 1:
                        direct_impacts.append(impact)
                    else:
                        indirect_impacts.append(impact)
                    
                    total_impact_score += record['avg_weight']
                    affected_entities_count += 1
                
                assessment = ImpactAssessment(
                    entity_id=entity_id,
                    direct_impacts=direct_impacts,
                    indirect_impacts=indirect_impacts,
                    total_impact_score=total_impact_score,
                    affected_entities_count=affected_entities_count
                )
                
                logger.info(f"Impact assessment completed for entity {entity_id}")
                return assessment
        except Exception as e:
            logger.error(f"Error assessing impact: {e}")
            return None
    
    def update_entity_properties(self, entity_id: UUID, properties: Dict[str, Any]) -> bool:
        """更新实体属性"""
        if not self.enabled:
            return False
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (ce:CausalEntity {id: $entity_id})
                    SET ce.properties = $properties,
                        ce.updated_at = $updated_at
                    RETURN count(ce) as updated
                    """,
                    entity_id=str(entity_id),
                    properties=properties,
                    updated_at=datetime.utcnow().isoformat()
                )
                
                record = result.single()
                updated = record['updated'] > 0 if record else False
                if updated:
                    logger.info(f"Updated entity properties: {entity_id}")
                return updated
        except Exception as e:
            logger.error(f"Error updating entity properties: {e}")
            return False
    
    def update_relation_weight(self, relation_id: UUID, weight: float) -> bool:
        """更新关系权重"""
        if not self.enabled:
            return False
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH ()-[r:CAUSAL_RELATION {id: $relation_id}]->()
                    SET r.weight = $weight
                    RETURN count(r) as updated
                    """,
                    relation_id=str(relation_id),
                    weight=weight
                )
                
                record = result.single()
                updated = record['updated'] > 0 if record else False
                if updated:
                    logger.info(f"Updated relation weight: {relation_id}")
                return updated
        except Exception as e:
            logger.error(f"Error updating relation weight: {e}")
            return False
    
    def delete_entity(self, entity_id: UUID) -> bool:
        """删除实体及其所有关系"""
        if not self.enabled:
            return False
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (ce:CausalEntity {id: $entity_id})
                    DETACH DELETE ce
                    RETURN count(ce) as deleted
                    """,
                    entity_id=str(entity_id)
                )
                
                record = result.single()
                deleted = record['deleted'] > 0 if record else False
                if deleted:
                    logger.info(f"Deleted entity: {entity_id}")
                return deleted
        except Exception as e:
            logger.error(f"Error deleting entity: {e}")
            return False
    
    def search_entities(self, query: str, entity_type: Optional[str] = None, 
                       limit: int = 20) -> List[Dict[str, Any]]:
        """搜索实体"""
        if not self.enabled:
            return []
        
        try:
            with self.driver.session() as session:
                if entity_type:
                    result = session.run(
                        """
                        MATCH (ce:CausalEntity)
                        WHERE ce.name CONTAINS $query AND ce.entity_type = $entity_type
                        RETURN ce.id as id, ce.name as name, ce.entity_type as entity_type,
                               ce.description as description
                        LIMIT $limit
                        """,
                        query=query,
                        entity_type=entity_type,
                        limit=limit
                    )
                else:
                    result = session.run(
                        """
                        MATCH (ce:CausalEntity)
                        WHERE ce.name CONTAINS $query OR ce.description CONTAINS $query
                        RETURN ce.id as id, ce.name as name, ce.entity_type as entity_type,
                               ce.description as description
                        LIMIT $limit
                        """,
                        query=query,
                        limit=limit
                    )
                
                entities = [dict(record) for record in result]
                logger.info(f"Found {len(entities)} entities matching query")
                return entities
        except Exception as e:
            logger.error(f"Error searching entities: {e}")
            return []
    
    def get_entity_relations(self, entity_id: UUID, direction: str = "both") -> List[Dict[str, Any]]:
        """获取实体的所有关系"""
        if not self.enabled:
            return []
        
        try:
            with self.driver.session() as session:
                if direction == "outgoing":
                    query = """
                        MATCH (ce:CausalEntity {id: $entity_id})-[r:CAUSAL_RELATION]->(target)
                        RETURN r.id as relation_id, r.relation_type as relation_type,
                               r.weight as weight, r.confidence as confidence,
                               target.id as target_id, target.name as target_name
                    """
                elif direction == "incoming":
                    query = """
                        MATCH (source)-[r:CAUSAL_RELATION]->(ce:CausalEntity {id: $entity_id})
                        RETURN r.id as relation_id, r.relation_type as relation_type,
                               r.weight as weight, r.confidence as confidence,
                               source.id as source_id, source.name as source_name
                    """
                else:
                    query = """
                        MATCH (ce:CausalEntity {id: $entity_id})-[r:CAUSAL_RELATION]-(other)
                        RETURN r.id as relation_id, r.relation_type as relation_type,
                               r.weight as weight, r.confidence as confidence,
                               other.id as other_id, other.name as other_name,
                               CASE WHEN startNode(r).id = $entity_id THEN 'outgoing' ELSE 'incoming' END as direction
                    """
                
                result = session.run(query, entity_id=str(entity_id))
                relations = [dict(record) for record in result]
                logger.info(f"Found {len(relations)} relations for entity {entity_id}")
                return relations
        except Exception as e:
            logger.error(f"Error getting entity relations: {e}")
            return []
    
    def create_indexes(self) -> bool:
        """创建索引以优化查询性能"""
        if not self.enabled:
            return False
        
        try:
            with self.driver.session() as session:
                session.run("CREATE INDEX causal_entity_id_index IF NOT EXISTS FOR (ce:CausalEntity) ON (ce.id)")
                session.run("CREATE INDEX causal_entity_name_index IF NOT EXISTS FOR (ce:CausalEntity) ON (ce.name)")
                session.run("CREATE INDEX causal_entity_type_index IF NOT EXISTS FOR (ce:CausalEntity) ON (ce.entity_type)")
                session.run("CREATE INDEX causal_relation_id_index IF NOT EXISTS FOR ()-[r:CAUSAL_RELATION]-() ON (r.id)")
                
                logger.info("Created indexes for causal chain entities and relations")
                return True
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取因果链图谱统计信息"""
        if not self.enabled:
            return {"enabled": False}
        
        try:
            with self.driver.session() as session:
                entity_count = session.run("MATCH (ce:CausalEntity) RETURN count(ce) as count").single()['count']
                relation_count = session.run("MATCH ()-[r:CAUSAL_RELATION]->() RETURN count(r) as count").single()['count']
                
                type_stats = session.run(
                    """
                    MATCH (ce:CausalEntity)
                    RETURN ce.entity_type as type, count(ce) as count
                    ORDER BY count DESC
                    """
                )
                
                type_distribution = {record['type']: record['count'] for record in type_stats}
                
                return {
                    "enabled": True,
                    "entity_count": entity_count,
                    "relation_count": relation_count,
                    "type_distribution": type_distribution
                }
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {"enabled": False, "error": str(e)}
