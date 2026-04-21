from typing import List, Optional, Dict, Any, Set
from uuid import UUID
from ..foundation.schemas import SkillNode, SkillDependency, LearningPath
from ..core.config import settings
from ..core.logger import logger
from datetime import datetime
from collections import defaultdict, deque


class SkillDependencyGraph:
    """技能依赖图 - 管理技能节点及其依赖关系"""
    
    def __init__(self):
        self.enabled = bool(settings.neo4j_uri and settings.neo4j_username and settings.neo4j_password)
        if self.enabled:
            try:
                from neo4j import GraphDatabase
                self.driver = GraphDatabase.driver(
                    settings.neo4j_uri,
                    auth=(settings.neo4j_username, settings.neo4j_password)
                )
                logger.info("Neo4j driver initialized for SkillDependencyGraph")
            except Exception as e:
                logger.error(f"Failed to initialize Neo4j driver: {e}")
                self.enabled = False
        else:
            logger.warning("Neo4j not configured, SkillDependencyGraph running in limited mode")
            self.driver = None
    
    def close(self):
        """关闭数据库连接"""
        if self.driver:
            self.driver.close()
    
    def create_skill_node(self, skill: SkillNode) -> Optional[str]:
        """创建技能节点"""
        if not self.enabled:
            logger.warning("Neo4j not enabled, cannot create skill node")
            return None
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    CREATE (sk:SkillNode {
                        id: $id,
                        name: $name,
                        category: $category,
                        level: $level,
                        description: $description,
                        prerequisites: $prerequisites,
                        learning_time_hours: $learning_time_hours,
                        difficulty: $difficulty,
                        properties: $properties,
                        created_at: $created_at,
                        updated_at: $updated_at
                    })
                    RETURN sk.id as skill_id
                    """,
                    id=str(skill.skill_id),
                    name=skill.name,
                    category=skill.category,
                    level=skill.level,
                    description=skill.description or "",
                    prerequisites=skill.prerequisites,
                    learning_time_hours=skill.learning_time_hours or 0.0,
                    difficulty=skill.difficulty,
                    properties=skill.properties,
                    created_at=skill.created_at.isoformat(),
                    updated_at=skill.updated_at.isoformat()
                )
                
                record = result.single()
                if record:
                    logger.info(f"Created skill node: {skill.name}")
                    return record['skill_id']
                return None
        except Exception as e:
            logger.error(f"Error creating skill node: {e}")
            return None
    
    def create_dependency(self, dependency: SkillDependency) -> Optional[str]:
        """创建技能依赖关系"""
        if not self.enabled:
            logger.warning("Neo4j not enabled, cannot create dependency")
            return None
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (source:SkillNode {id: $source_id})
                    MATCH (target:SkillNode {id: $target_id})
                    CREATE (source)-[d:DEPENDS_ON {
                        id: $dependency_id,
                        dependency_type: $dependency_type,
                        strength: $strength,
                        description: $description,
                        created_at: $created_at
                    }]->(target)
                    RETURN d.id as dependency_id
                    """,
                    source_id=str(dependency.source_skill_id),
                    target_id=str(dependency.target_skill_id),
                    dependency_id=str(dependency.dependency_id),
                    dependency_type=dependency.dependency_type,
                    strength=dependency.strength,
                    description=dependency.description or "",
                    created_at=dependency.created_at.isoformat()
                )
                
                record = result.single()
                if record:
                    logger.info(f"Created skill dependency: {dependency.dependency_id}")
                    return record['dependency_id']
                return None
        except Exception as e:
            logger.error(f"Error creating skill dependency: {e}")
            return None
    
    def get_skill(self, skill_id: UUID) -> Optional[Dict[str, Any]]:
        """获取技能详情"""
        if not self.enabled:
            return None
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (sk:SkillNode {id: $skill_id})
                    RETURN sk.id as id, sk.name as name, sk.category as category,
                           sk.level as level, sk.description as description,
                           sk.prerequisites as prerequisites,
                           sk.learning_time_hours as learning_time_hours,
                           sk.difficulty as difficulty, sk.properties as properties,
                           sk.created_at as created_at, sk.updated_at as updated_at
                    """,
                    skill_id=str(skill_id)
                )
                
                record = result.single()
                if record:
                    return dict(record)
                return None
        except Exception as e:
            logger.error(f"Error getting skill: {e}")
            return None
    
    def get_skill_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """通过名称获取技能"""
        if not self.enabled:
            return None
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (sk:SkillNode {name: $name})
                    RETURN sk.id as id, sk.name as name, sk.category as category,
                           sk.level as level, sk.description as description,
                           sk.prerequisites as prerequisites,
                           sk.learning_time_hours as learning_time_hours,
                           sk.difficulty as difficulty, sk.properties as properties
                    """,
                    name=name
                )
                
                record = result.single()
                if record:
                    return dict(record)
                return None
        except Exception as e:
            logger.error(f"Error getting skill by name: {e}")
            return None
    
    def identify_prerequisites(self, skill_name: str, recursive: bool = True) -> List[Dict[str, Any]]:
        """识别前置技能"""
        if not self.enabled:
            return []
        
        try:
            with self.driver.session() as session:
                if recursive:
                    result = session.run(
                        """
                        MATCH (sk:SkillNode {name: $skill_name})-[:DEPENDS_ON*]->(prereq:SkillNode)
                        RETURN DISTINCT prereq.id as id, prereq.name as name,
                               prereq.level as level, prereq.category as category,
                               prereq.difficulty as difficulty,
                               prereq.learning_time_hours as learning_time_hours
                        ORDER BY prereq.level
                        """,
                        skill_name=skill_name
                    )
                else:
                    result = session.run(
                        """
                        MATCH (sk:SkillNode {name: $skill_name})-[:DEPENDS_ON]->(prereq:SkillNode)
                        RETURN prereq.id as id, prereq.name as name,
                               prereq.level as level, prereq.category as category,
                               prereq.difficulty as difficulty,
                               prereq.learning_time_hours as learning_time_hours
                        """,
                        skill_name=skill_name
                    )
                
                prerequisites = [dict(record) for record in result]
                logger.info(f"Found {len(prerequisites)} prerequisites for {skill_name}")
                return prerequisites
        except Exception as e:
            logger.error(f"Error identifying prerequisites: {e}")
            return []
    
    def plan_learning_path(self, current_skills: List[str], target_skill: str) -> Optional[LearningPath]:
        """规划学习路径"""
        if not self.enabled:
            return None
        
        try:
            target_skill_data = self.get_skill_by_name(target_skill)
            if not target_skill_data:
                logger.error(f"Target skill not found: {target_skill}")
                return None
            
            all_prereqs = self.identify_prerequisites(target_skill, recursive=True)
            prereq_names = {p['name'] for p in all_prereqs}
            
            current_set = set(current_skills)
            skill_gaps = prereq_names - current_set
            
            if target_skill in current_set:
                logger.info(f"Target skill {target_skill} already acquired")
                return LearningPath(
                    current_skills=current_skills,
                    target_skill=target_skill,
                    skill_sequence=[],
                    total_time_hours=0.0,
                    difficulty_level="NONE",
                    skill_gaps=[]
                )
            
            skill_sequence = self._topological_sort_prerequisites(skill_gaps, all_prereqs)
            skill_sequence.append(target_skill)
            
            total_time = 0.0
            max_difficulty = "EASY"
            difficulty_order = {"EASY": 1, "MEDIUM": 2, "HARD": 3, "EXPERT": 4}
            
            for skill_name in skill_sequence:
                skill_data = self.get_skill_by_name(skill_name)
                if skill_data:
                    total_time += skill_data.get('learning_time_hours', 0.0)
                    skill_diff = skill_data.get('difficulty', 'MEDIUM')
                    if difficulty_order.get(skill_diff, 0) > difficulty_order.get(max_difficulty, 0):
                        max_difficulty = skill_diff
            
            learning_path = LearningPath(
                current_skills=current_skills,
                target_skill=target_skill,
                skill_sequence=skill_sequence,
                total_time_hours=total_time,
                difficulty_level=max_difficulty,
                skill_gaps=list(skill_gaps)
            )
            
            logger.info(f"Learning path planned: {len(skill_sequence)} skills to learn")
            return learning_path
        except Exception as e:
            logger.error(f"Error planning learning path: {e}")
            return None
    
    def _topological_sort_prerequisites(self, skill_gaps: Set[str], 
                                       all_prereqs: List[Dict[str, Any]]) -> List[str]:
        """拓扑排序前置技能"""
        if not self.enabled:
            return list(skill_gaps)
        
        try:
            graph = defaultdict(set)
            in_degree = defaultdict(int)
            
            for skill_name in skill_gaps:
                if skill_name not in in_degree:
                    in_degree[skill_name] = 0
            
            with self.driver.session() as session:
                for skill_name in skill_gaps:
                    result = session.run(
                        """
                        MATCH (sk:SkillNode {name: $skill_name})-[:DEPENDS_ON]->(prereq:SkillNode)
                        WHERE prereq.name IN $skill_gaps
                        RETURN prereq.name as prereq_name
                        """,
                        skill_name=skill_name,
                        skill_gaps=list(skill_gaps)
                    )
                    
                    for record in result:
                        prereq_name = record['prereq_name']
                        graph[prereq_name].add(skill_name)
                        in_degree[skill_name] += 1
            
            queue = deque([skill for skill in skill_gaps if in_degree[skill] == 0])
            sorted_skills = []
            
            while queue:
                current = queue.popleft()
                sorted_skills.append(current)
                
                for neighbor in graph[current]:
                    in_degree[neighbor] -= 1
                    if in_degree[neighbor] == 0:
                        queue.append(neighbor)
            
            return sorted_skills
        except Exception as e:
            logger.error(f"Error in topological sort: {e}")
            return list(skill_gaps)
    
    def analyze_skill_gaps(self, current_skills: List[str], 
                          target_skills: List[str]) -> Dict[str, Any]:
        """分析技能缺口"""
        try:
            all_gaps = set()
            all_paths = []
            
            for target in target_skills:
                if target not in current_skills:
                    path = self.plan_learning_path(current_skills, target)
                    if path:
                        all_gaps.update(path.skill_gaps)
                        all_paths.append({
                            "target_skill": target,
                            "skill_sequence": path.skill_sequence,
                            "total_time_hours": path.total_time_hours,
                            "difficulty_level": path.difficulty_level
                        })
            
            gap_analysis = {
                "total_gaps": len(all_gaps),
                "skill_gaps": list(all_gaps),
                "learning_paths": all_paths,
                "estimated_total_time": sum(p['total_time_hours'] for p in all_paths)
            }
            
            logger.info(f"Skill gap analysis completed: {len(all_gaps)} gaps found")
            return gap_analysis
        except Exception as e:
            logger.error(f"Error analyzing skill gaps: {e}")
            return {"total_gaps": 0, "skill_gaps": [], "learning_paths": [], "estimated_total_time": 0.0}
    
    def get_skill_hierarchy(self, category: Optional[str] = None) -> Dict[str, Any]:
        """获取技能层级结构"""
        if not self.enabled:
            return {}
        
        try:
            with self.driver.session() as session:
                if category:
                    result = session.run(
                        """
                        MATCH (sk:SkillNode {category: $category})
                        OPTIONAL MATCH (sk)-[:DEPENDS_ON]->(prereq:SkillNode)
                        RETURN sk.id as id, sk.name as name, sk.level as level,
                               sk.category as category, sk.difficulty as difficulty,
                               collect(prereq.name) as prerequisites
                        ORDER BY sk.level
                        """,
                        category=category
                    )
                else:
                    result = session.run(
                        """
                        MATCH (sk:SkillNode)
                        OPTIONAL MATCH (sk)-[:DEPENDS_ON]->(prereq:SkillNode)
                        RETURN sk.id as id, sk.name as name, sk.level as level,
                               sk.category as category, sk.difficulty as difficulty,
                               collect(prereq.name) as prerequisites
                        ORDER BY sk.category, sk.level
                        """
                    )
                
                hierarchy = defaultdict(list)
                for record in result:
                    skill_data = {
                        "id": record['id'],
                        "name": record['name'],
                        "level": record['level'],
                        "difficulty": record['difficulty'],
                        "prerequisites": [p for p in record['prerequisites'] if p is not None]
                    }
                    hierarchy[record['category']].append(skill_data)
                
                logger.info(f"Retrieved skill hierarchy for {len(hierarchy)} categories")
                return dict(hierarchy)
        except Exception as e:
            logger.error(f"Error getting skill hierarchy: {e}")
            return {}
    
    def update_skill_properties(self, skill_id: UUID, properties: Dict[str, Any]) -> bool:
        """更新技能属性"""
        if not self.enabled:
            return False
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (sk:SkillNode {id: $skill_id})
                    SET sk.properties = $properties,
                        sk.updated_at = $updated_at
                    RETURN count(sk) as updated
                    """,
                    skill_id=str(skill_id),
                    properties=properties,
                    updated_at=datetime.utcnow().isoformat()
                )
                
                record = result.single()
                updated = record['updated'] > 0 if record else False
                if updated:
                    logger.info(f"Updated skill properties: {skill_id}")
                return updated
        except Exception as e:
            logger.error(f"Error updating skill properties: {e}")
            return False
    
    def delete_skill(self, skill_id: UUID) -> bool:
        """删除技能节点及其所有关系"""
        if not self.enabled:
            return False
        
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (sk:SkillNode {id: $skill_id})
                    DETACH DELETE sk
                    RETURN count(sk) as deleted
                    """,
                    skill_id=str(skill_id)
                )
                
                record = result.single()
                deleted = record['deleted'] > 0 if record else False
                if deleted:
                    logger.info(f"Deleted skill: {skill_id}")
                return deleted
        except Exception as e:
            logger.error(f"Error deleting skill: {e}")
            return False
    
    def search_skills(self, query: str, category: Optional[str] = None,
                     difficulty: Optional[str] = None, limit: int = 20) -> List[Dict[str, Any]]:
        """搜索技能"""
        if not self.enabled:
            return []
        
        try:
            with self.driver.session() as session:
                filters = []
                params = {"query": query, "limit": limit}
                
                if category:
                    filters.append("sk.category = $category")
                    params['category'] = category
                
                if difficulty:
                    filters.append("sk.difficulty = $difficulty")
                    params['difficulty'] = difficulty
                
                filter_clause = " AND " + " AND ".join(filters) if filters else ""
                
                result = session.run(
                    f"""
                    MATCH (sk:SkillNode)
                    WHERE (sk.name CONTAINS $query OR sk.description CONTAINS $query){filter_clause}
                    RETURN sk.id as id, sk.name as name, sk.category as category,
                           sk.level as level, sk.difficulty as difficulty,
                           sk.description as description,
                           sk.learning_time_hours as learning_time_hours
                    LIMIT $limit
                    """,
                    **params
                )
                
                skills = [dict(record) for record in result]
                logger.info(f"Found {len(skills)} skills matching query")
                return skills
        except Exception as e:
            logger.error(f"Error searching skills: {e}")
            return []
    
    def create_indexes(self) -> bool:
        """创建索引以优化查询性能"""
        if not self.enabled:
            return False
        
        try:
            with self.driver.session() as session:
                session.run("CREATE INDEX skill_node_id_index IF NOT EXISTS FOR (sk:SkillNode) ON (sk.id)")
                session.run("CREATE INDEX skill_node_name_index IF NOT EXISTS FOR (sk:SkillNode) ON (sk.name)")
                session.run("CREATE INDEX skill_node_category_index IF NOT EXISTS FOR (sk:SkillNode) ON (sk.category)")
                session.run("CREATE INDEX skill_node_level_index IF NOT EXISTS FOR (sk:SkillNode) ON (sk.level)")
                session.run("CREATE INDEX skill_dependency_id_index IF NOT EXISTS FOR ()-[d:DEPENDS_ON]-() ON (d.id)")
                
                logger.info("Created indexes for skill nodes and dependencies")
                return True
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取技能图谱统计信息"""
        if not self.enabled:
            return {"enabled": False}
        
        try:
            with self.driver.session() as session:
                skill_count = session.run("MATCH (sk:SkillNode) RETURN count(sk) as count").single()['count']
                dependency_count = session.run("MATCH ()-[d:DEPENDS_ON]->() RETURN count(d) as count").single()['count']
                
                category_stats = session.run(
                    """
                    MATCH (sk:SkillNode)
                    RETURN sk.category as category, count(sk) as count
                    ORDER BY count DESC
                    """
                )
                
                category_distribution = {record['category']: record['count'] for record in category_stats}
                
                difficulty_stats = session.run(
                    """
                    MATCH (sk:SkillNode)
                    RETURN sk.difficulty as difficulty, count(sk) as count
                    ORDER BY count DESC
                    """
                )
                
                difficulty_distribution = {record['difficulty']: record['count'] for record in difficulty_stats}
                
                return {
                    "enabled": True,
                    "skill_count": skill_count,
                    "dependency_count": dependency_count,
                    "category_distribution": category_distribution,
                    "difficulty_distribution": difficulty_distribution
                }
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {"enabled": False, "error": str(e)}
