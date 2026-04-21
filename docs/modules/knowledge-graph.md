# 知识图谱技术文档

## 功能概述

知识图谱模块是 PROME 的核心基础模块之一，负责存储结构化知识和因果关系，支持逻辑推理和跨域关联思考。它以节点和连线的方式记录世界规律，为智能体提供深层次的知识支持。

### 核心特性

- **知识表示**：节点-关系-属性的三元组表示
- **因果推理**：支持因果链分析和推理
- **技能依赖图**：构建技能间的依赖关系
- **错误知识图谱**：记录错误类型和解决方案
- **多数据库支持**：支持 Neo4j、NetworkX 等
- **可视化**：支持知识图谱可视化

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    知识图谱架构                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌─────────────────────────────────────────────────────┐   │
│   │           Knowledge Graph Manager (图谱管理器)       │   │
│   └─────────────────────────────────────────────────────┘   │
│                            │                                │
│         ┌──────────────────┼──────────────────┐            │
│         │                  │                  │             │
│         ▼                  ▼                  ▼             │
│   ┌──────────┐      ┌──────────┐      ┌──────────┐        │
│   │  Node    │      │ Relation │      │  Query   │        │
│   │ Manager  │      │ Manager  │      │  Engine  │        │
│   │          │      │          │      │          │        │
│   │ 节点管理  │      │ 关系管理  │      │ 查询引擎  │        │
│   └──────────┘      └──────────┘      └──────────┘        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 核心组件

### 1. Knowledge Graph Manager

**文件路径**: `src/prome/memory/graph_db.py`

**功能描述**: 知识图谱管理器，提供节点、关系和查询的统一接口。

### 2. Node Types（节点类型）

**预定义节点类型**：
- **SKILL**：技能节点
- **ERROR**：错误节点
- **SOLUTION**：解决方案节点
- **KNOWLEDGE**：知识节点
- **TASK**：任务节点
- **OBJECT**：对象节点

### 3. Relation Types（关系类型）

**预定义关系类型**：
- **CAN_CAUSE**：因果关系
- **CAN_SOLVE**：解决关系
- **DEPENDS_ON**：依赖关系
- **IS_A**：继承关系
- **HAS_PROPERTY**：属性关系

---

## 接口说明

### KnowledgeGraph 类

```python
class KnowledgeGraph:
    """
    知识图谱
    
    存储结构化知识和因果关系
    """
    
    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        username: str = "neo4j",
        password: str = "",
        use_networkx: bool = False
    ):
        """
        初始化知识图谱
        
        Args:
            uri: Neo4j URI
            username: 用户名
            password: 密码
            use_networkx: 是否使用 NetworkX（本地模式）
        """
        pass
    
    def add_node(
        self,
        entity_type: str,
        properties: Dict[str, Any]
    ) -> str:
        """
        添加节点
        
        Args:
            entity_type: 实体类型
            properties: 属性字典
            
        Returns:
            节点 ID
        """
        pass
    
    def get_node(self, node_id: str) -> Optional[Dict[str, Any]]:
        """
        获取节点
        
        Args:
            node_id: 节点 ID
            
        Returns:
            节点属性字典
        """
        pass
    
    def update_node(
        self,
        node_id: str,
        properties: Dict[str, Any]
    ) -> bool:
        """
        更新节点
        
        Args:
            node_id: 节点 ID
            properties: 新属性
            
        Returns:
            是否成功
        """
        pass
    
    def delete_node(self, node_id: str) -> bool:
        """
        删除节点
        
        Args:
            node_id: 节点 ID
            
        Returns:
            是否成功
        """
        pass
    
    def add_relation(
        self,
        from_node: str,
        to_node: str,
        relation_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        添加关系
        
        Args:
            from_node: 起始节点 ID
            to_node: 目标节点 ID
            relation_type: 关系类型
            properties: 关系属性
            
        Returns:
            是否成功
        """
        pass
    
    def get_relations(
        self,
        node_id: str,
        relation_type: Optional[str] = None,
        direction: str = "both"
    ) -> List[Dict[str, Any]]:
        """
        获取关系
        
        Args:
            node_id: 节点 ID
            relation_type: 关系类型（可选）
            direction: 方向（in/out/both）
            
        Returns:
            关系列表
        """
        pass
    
    def query(
        self,
        cypher: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        执行 Cypher 查询
        
        Args:
            cypher: Cypher 查询语句
            parameters: 查询参数
            
        Returns:
            查询结果列表
        """
        pass
    
    def find_path(
        self,
        from_node: str,
        to_node: str,
        max_depth: int = 5
    ) -> List[List[str]]:
        """
        查找路径
        
        Args:
            from_node: 起始节点 ID
            to_node: 目标节点 ID
            max_depth: 最大深度
            
        Returns:
            路径列表
        """
        pass
    
    def find_shortest_path(
        self,
        from_node: str,
        to_node: str
    ) -> Optional[List[str]]:
        """
        查找最短路径
        
        Args:
            from_node: 起始节点 ID
            to_node: 目标节点 ID
            
        Returns:
            最短路径（节点 ID 列表）
        """
        pass
    
    def get_subgraph(
        self,
        node_id: str,
        depth: int = 2
    ) -> Dict[str, Any]:
        """
        获取子图
        
        Args:
            node_id: 中心节点 ID
            depth: 深度
            
        Returns:
            子图数据
        """
        pass
```

### CausalChainAnalyzer 类

```python
class CausalChainAnalyzer:
    """
    因果链分析器
    
    分析错误原因和解决方案
    """
    
    def __init__(self, knowledge_graph: KnowledgeGraph):
        """
        初始化因果链分析器
        
        Args:
            knowledge_graph: 知识图谱实例
        """
        pass
    
    def analyze_error_cause(
        self,
        error_type: str,
        max_depth: int = 3
    ) -> List[Dict[str, Any]]:
        """
        分析错误原因
        
        Args:
            error_type: 错误类型
            max_depth: 最大分析深度
            
        Returns:
            原因链列表
        """
        pass
    
    def find_solutions(
        self,
        error_type: str
    ) -> List[Dict[str, Any]]:
        """
        查找解决方案
        
        Args:
            error_type: 错误类型
            
        Returns:
            解决方案列表
        """
        pass
    
    def build_causal_chain(
        self,
        start_node: str,
        end_node: str
    ) -> List[Dict[str, Any]]:
        """
        构建因果链
        
        Args:
            start_node: 起始节点
            end_node: 结束节点
            
        Returns:
            因果链
        """
        pass
```

### SkillDependencyGraph 类

```python
class SkillDependencyGraph:
    """
    技能依赖图
    
    构建和管理技能间的依赖关系
    """
    
    def __init__(self, knowledge_graph: KnowledgeGraph):
        """
        初始化技能依赖图
        
        Args:
            knowledge_graph: 知识图谱实例
        """
        pass
    
    def add_skill(
        self,
        skill_name: str,
        dependencies: List[str]
    ) -> None:
        """
        添加技能及其依赖
        
        Args:
            skill_name: 技能名称
            dependencies: 依赖技能列表
        """
        pass
    
    def get_dependencies(
        self,
        skill_name: str
    ) -> List[str]:
        """
        获取技能依赖
        
        Args:
            skill_name: 技能名称
            
        Returns:
            依赖技能列表
        """
        pass
    
    def get_dependents(
        self,
        skill_name: str
    ) -> List[str]:
        """
        获取依赖此技能的其他技能
        
        Args:
            skill_name: 技能名称
            
        Returns:
            依赖此技能的技能列表
        """
        pass
    
    def get_execution_order(
        self,
        skill_names: List[str]
    ) -> List[str]:
        """
        获取技能执行顺序
        
        Args:
            skill_names: 技能名称列表
            
        Returns:
            排序后的技能列表
        """
        pass
```

---

## 参数定义

### 节点类型

```python
class NodeType(Enum):
    """节点类型枚举"""
    
    SKILL = "SKILL"                  # 技能节点
    ERROR = "ERROR"                  # 错误节点
    SOLUTION = "SOLUTION"            # 解决方案节点
    KNOWLEDGE = "KNOWLEDGE"          # 知识节点
    TASK = "TASK"                    # 任务节点
    OBJECT = "OBJECT"                # 对象节点
```

### 关系类型

```python
class RelationType(Enum):
    """关系类型枚举"""
    
    CAN_CAUSE = "CAN_CAUSE"          # 因果关系
    CAN_SOLVE = "CAN_SOLVE"          # 解决关系
    DEPENDS_ON = "DEPENDS_ON"        # 依赖关系
    IS_A = "IS_A"                    # 继承关系
    HAS_PROPERTY = "HAS_PROPERTY"    # 属性关系
```

### 配置参数

| 参数名 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `uri` | str | `"bolt://localhost:7687"` | Neo4j URI |
| `username` | str | `"neo4j"` | 用户名 |
| `password` | str | - | 密码 |
| `use_networkx` | bool | `False` | 是否使用 NetworkX |
| `max_path_depth` | int | `5` | 最大路径深度 |

---

## 使用示例

### 示例 1：创建和管理节点

```python
from src.prome.memory.graph_db import KnowledgeGraph

# 初始化知识图谱
kg = KnowledgeGraph(
    uri="bolt://localhost:7687",
    username="neo4j",
    password="your_password"
)

# 添加技能节点
skill_node = kg.add_node(
    entity_type="SKILL",
    properties={
        "name": "optimized_grab",
        "description": "优化的抓取技能",
        "success_rate": 0.85,
        "created_at": "2026-04-10T10:00:00Z"
    }
)
print(f"技能节点 ID: {skill_node}")

# 添加错误节点
error_node = kg.add_node(
    entity_type="ERROR",
    properties={
        "type": "timeout",
        "description": "执行超时",
        "severity": "high"
    }
)
print(f"错误节点 ID: {error_node}")

# 获取节点
node = kg.get_node(skill_node)
print(f"节点属性: {node}")

# 更新节点
kg.update_node(skill_node, {"success_rate": 0.90})

# 删除节点
kg.delete_node(error_node)
```

### 示例 2：创建和查询关系

```python
# 添加关系
kg.add_relation(
    from_node=skill_node,
    to_node=error_node,
    relation_type="CAN_CAUSE",
    properties={"probability": 0.15}
)

# 添加解决方案节点
solution_node = kg.add_node(
    entity_type="SOLUTION",
    properties={
        "description": "增加超时时间",
        "effectiveness": 0.9
    }
)

# 添加解决关系
kg.add_relation(
    from_node=solution_node,
    to_node=error_node,
    relation_type="CAN_SOLVE",
    properties={"priority": 1}
)

# 查询关系
relations = kg.get_relations(
    node_id=skill_node,
    relation_type="CAN_CAUSE",
    direction="out"
)

for relation in relations:
    print(f"关系类型: {relation['type']}")
    print(f"目标节点: {relation['target']}")
    print(f"属性: {relation['properties']}")
```

### 示例 3：执行 Cypher 查询

```python
# 查询所有技能节点
results = kg.query("MATCH (s:SKILL) RETURN s.name, s.success_rate")
for result in results:
    print(f"技能: {result['s.name']}, 成功率: {result['s.success_rate']}")

# 查询错误和解决方案
results = kg.query("""
    MATCH (e:ERROR)<-[r:CAN_SOLVE]-(s:SOLUTION)
    RETURN e.type, s.description, r.priority
    ORDER BY r.priority
""")
for result in results:
    print(f"错误: {result['e.type']}, 解决方案: {result['s.description']}")

# 查询技能依赖
results = kg.query("""
    MATCH (s1:SKILL)-[:DEPENDS_ON]->(s2:SKILL)
    RETURN s1.name, s2.name
""")
for result in results:
    print(f"{result['s1.name']} 依赖于 {result['s2.name']}")
```

### 示例 4：路径查找

```python
# 查找路径
paths = kg.find_path(
    from_node=skill_node,
    to_node=solution_node,
    max_depth=5
)

for path in paths:
    print("路径:")
    for node_id in path:
        node = kg.get_node(node_id)
        print(f"  -> {node['name']}")

# 查找最短路径
shortest_path = kg.find_shortest_path(
    from_node=skill_node,
    to_node=solution_node
)

if shortest_path:
    print("最短路径:")
    for node_id in shortest_path:
        node = kg.get_node(node_id)
        print(f"  -> {node['name']}")
```

### 示例 5：因果链分析

```python
from src.prome.memory.graph_db import CausalChainAnalyzer

# 创建因果链分析器
analyzer = CausalChainAnalyzer(kg)

# 分析错误原因
causes = analyzer.analyze_error_cause("timeout", max_depth=3)
for cause in causes:
    print(f"原因: {cause['description']}")
    print(f"概率: {cause['probability']}")
    print(f"深度: {cause['depth']}")

# 查找解决方案
solutions = analyzer.find_solutions("timeout")
for solution in solutions:
    print(f"解决方案: {solution['description']}")
    print(f"有效性: {solution['effectiveness']}")
    print(f"优先级: {solution['priority']}")

# 构建因果链
chain = analyzer.build_causal_chain(skill_node, solution_node)
for link in chain:
    print(f"{link['from']} -> {link['relation']} -> {link['to']}")
```

### 示例 6：技能依赖图

```python
from src.prome.memory.graph_db import SkillDependencyGraph

# 创建技能依赖图
dependency_graph = SkillDependencyGraph(kg)

# 添加技能依赖
dependency_graph.add_skill(
    skill_name="complex_assembly",
    dependencies=["grab", "move", "analyze"]
)

# 获取依赖
dependencies = dependency_graph.get_dependencies("complex_assembly")
print(f"依赖: {dependencies}")

# 获取执行顺序
skills = ["complex_assembly", "grab", "move", "analyze"]
execution_order = dependency_graph.get_execution_order(skills)
print(f"执行顺序: {execution_order}")
```

---

## 知识图谱示例

### 技能-错误-解决方案图谱

```
┌─────────────────────────────────────────────────────────────┐
│                    知识图谱示例                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   (SKILL: grab) ──CAN_CAUSE──> (ERROR: timeout)            │
│         │                           │                       │
│         │                           │                       │
│         │                      CAN_SOLVE                    │
│         │                           │                       │
│         │                           ▼                       │
│         │                  (SOLUTION: increase_timeout)    │
│         │                           │                       │
│    DEPENDS_ON                       │                       │
│         │                           │                       │
│         ▼                           │                       │
│   (SKILL: analyze) <────────────────┘                      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 性能优化

### 索引优化

```cypher
-- 创建索引
CREATE INDEX skill_name_index FOR (s:SKILL) ON (s.name)
CREATE INDEX error_type_index FOR (e:ERROR) ON (e.type)
```

### 查询优化

- 使用参数化查询
- 限制返回结果数量
- 使用 EXPLAIN 分析查询计划

### 缓存策略

- 缓存常用节点和关系
- 实施查询结果缓存
- 定期清理过期缓存

---

## 注意事项

### 1. 数据库配置

- 确保 Neo4j 服务运行正常
- 配置合理的内存和存储
- 定期备份数据库

### 2. 查询性能

- 避免过深的路径查询
- 使用索引加速查询
- 监控查询执行时间

### 3. 数据一致性

- 实施事务管理
- 定期检查数据完整性
- 处理并发访问

### 4. 可视化

- 使用 D3.js 或 Cytoscape.js 可视化
- 限制显示节点数量
- 提供交互式探索功能

---

## 性能指标

| 指标 | 目标值 | 实际值 |
|------|--------|--------|
| 节点查询延迟 | <50ms | <50ms |
| 关系查询延迟 | <100ms | <100ms |
| 路径查找延迟 | <500ms | <500ms |
| Cypher 查询延迟 | <500ms | <500ms |

---

## 相关文档

- [架构概述](../architecture/overview.md) - 知识图谱在架构中的位置
- [记忆系统](memory-system.md) - 知识图谱作为记忆的一部分
- [Middle Loop 模块](middle-loop.md) - 使用知识图谱进行错误分析
