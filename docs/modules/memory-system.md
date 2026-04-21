# 记忆系统技术文档

## 功能概述

记忆系统是 PROME 的核心基础模块之一，负责多层次记忆管理，包括短期工作记忆、经验存储和知识图谱。它模拟了人类的记忆系统，为智能体提供快速访问、经验复用和逻辑推理能力。

### 核心特性

- **多层次记忆**：短期记忆、经验存储、知识图谱三层架构
- **快速访问**：Context RAM <10ms，Vector DB <100ms，Graph DB <500ms
- **智能检索**：语义相似性检索、上下文关联检索
- **持久化存储**：支持本地文件和云端数据库
- **自动更新**：记忆自动索引和更新机制

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    记忆系统架构                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌─────────────────────────────────────────────────────┐   │
│   │              Memory Manager (记忆管理器)             │   │
│   └─────────────────────────────────────────────────────┘   │
│                            │                                │
│         ┌──────────────────┼──────────────────┐            │
│         │                  │                  │             │
│         ▼                  ▼                  ▼             │
│   ┌──────────┐      ┌──────────┐      ┌──────────┐        │
│   │Context   │      │ Vector   │      │ Knowledge│        │
│   │   RAM    │      │   DB     │      │  Graph   │        │
│   │          │      │          │      │          │        │
│   │ <10ms    │      │ <100ms   │      │ <500ms   │        │
│   │ 短期记忆  │      │ 经验存储  │      │ 逻辑常识  │        │
│   └──────────┘      └──────────┘      └──────────┘        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 核心组件

### 1. Context RAM（短期工作记忆）

**文件路径**: `src/prome/memory/context_ram.py`

**功能描述**: 记录当前任务的上下文、环境状态和近期的动作序列，提供毫秒级访问。

### 2. Vector DB（向量数据库）

**文件路径**: 
- `src/prome/memory/json_vector_db.py` - JSON 实现
- `src/prome/memory/chroma_vector_db.py` - ChromaDB 实现

**功能描述**: 存储"经验"，支持语义相似性检索，快速匹配过往相似的成功经验。

### 3. Knowledge Graph（知识图谱）

**文件路径**: `src/prome/memory/graph_db.py`

**功能描述**: 存储"逻辑与常识"，以节点和连线的方式记录世界规律，支持逻辑推理。

### 4. Memory Manager（记忆管理器）

**文件路径**: `src/prome/memory/manager.py`

**功能描述**: 统一管理三层记忆，提供统一的访问接口。

---

## 接口说明

### ContextRAM 类

```python
class ContextRAM:
    """
    短期工作记忆
    
    记录当前任务的上下文和近期动作序列
    """
    
    def __init__(self, max_size: int = 100):
        """
        初始化 Context RAM
        
        Args:
            max_size: 最大记录数量
        """
        pass
    
    def add_log(self, log: ExecutionLog) -> None:
        """
        添加执行日志
        
        Args:
            log: 执行日志对象
        """
        pass
    
    def get_recent_logs(self, count: int = 10) -> List[ExecutionLog]:
        """
        获取最近的日志
        
        Args:
            count: 数量
            
        Returns:
            日志列表
        """
        pass
    
    def get_context(self) -> Dict[str, Any]:
        """
        获取当前上下文
        
        Returns:
            上下文字典
        """
        pass
    
    def clear(self) -> None:
        """清空记忆"""
        pass
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        pass
```

### JSONVectorDB 类

```python
class JSONVectorDB:
    """
    基于 JSON 文件的向量数据库
    
    提供轻量级的向量存储和检索功能
    """
    
    def __init__(self, db_path: str = "data/vector_db.json"):
        """
        初始化向量数据库
        
        Args:
            db_path: 数据库文件路径
        """
        pass
    
    def store(
        self,
        item_id: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        存储向量数据
        
        Args:
            item_id: 数据 ID
            content: 文本内容
            metadata: 元数据
        """
        pass
    
    def retrieve_similar(
        self,
        query: str,
        top_k: int = 5,
        threshold: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        检索相似数据
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            threshold: 相似度阈值
            
        Returns:
            相似数据列表
        """
        pass
    
    def get_all(self) -> List[Dict[str, Any]]:
        """
        获取所有数据
        
        Returns:
            所有数据列表
        """
        pass
    
    def clear(self) -> None:
        """清空数据库"""
        pass
```

### ChromaVectorDB 类

```python
class ChromaVectorDB:
    """
    基于 ChromaDB 的向量数据库
    
    提供生产级的向量存储和检索功能
    """
    
    def __init__(
        self,
        persist_directory: str = "data/chroma_db",
        embedding_model: str = "all-MiniLM-L6-v2"
    ):
        """
        初始化 ChromaDB
        
        Args:
            persist_directory: 持久化目录
            embedding_model: 嵌入模型名称
        """
        pass
    
    def store_error_case(
        self,
        log: ExecutionLog,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        存储错误案例
        
        Args:
            log: 执行日志
            metadata: 额外元数据
            
        Returns:
            存储的文档 ID
        """
        pass
    
    def store_success_case(
        self,
        log: ExecutionLog,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        存储成功案例
        
        Args:
            log: 执行日志
            metadata: 额外元数据
            
        Returns:
            存储的文档 ID
        """
        pass
    
    def retrieve_similar_errors(
        self,
        query: str,
        skill_name: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索相似错误
        
        Args:
            query: 查询文本
            skill_name: 技能名称（过滤条件）
            top_k: 返回数量
            
        Returns:
            相似错误列表
        """
        pass
    
    def get_successful_cases(
        self,
        skill_name: str,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        获取成功案例
        
        Args:
            skill_name: 技能名称
            top_k: 返回数量
            
        Returns:
            成功案例列表
        """
        pass
```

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
        password: str = ""
    ):
        """
        初始化知识图谱
        
        Args:
            uri: Neo4j URI
            username: 用户名
            password: 密码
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
    
    def add_relation(
        self,
        from_node: str,
        to_node: str,
        relation_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        添加关系
        
        Args:
            from_node: 起始节点 ID
            to_node: 目标节点 ID
            relation_type: 关系类型
            properties: 关系属性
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
```

### MemoryManager 类

```python
class MemoryManager:
    """
    记忆管理器
    
    统一管理三层记忆
    """
    
    def __init__(
        self,
        context_ram_size: int = 100,
        vector_db_path: str = "data/vector_db.json",
        graph_db_uri: Optional[str] = None
    ):
        """
        初始化记忆管理器
        
        Args:
            context_ram_size: Context RAM 大小
            vector_db_path: 向量数据库路径
            graph_db_uri: 图数据库 URI（可选）
        """
        pass
    
    def store_experience(
        self,
        log: ExecutionLog,
        experience_type: str = "general"
    ) -> None:
        """
        存储经验
        
        Args:
            log: 执行日志
            experience_type: 经验类型
        """
        pass
    
    def retrieve_relevant_context(
        self,
        query: str,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        检索相关上下文
        
        Args:
            query: 查询文本
            top_k: 返回数量
            
        Returns:
            相关上下文字典
        """
        pass
    
    def update_knowledge(
        self,
        entity_type: str,
        properties: Dict[str, Any]
    ) -> None:
        """
        更新知识图谱
        
        Args:
            entity_type: 实体类型
            properties: 属性字典
        """
        pass
```

---

## 参数定义

### 记忆层级参数

| 层级 | 参数 | 默认值 | 说明 |
|------|------|--------|------|
| **Context RAM** | `max_size` | `100` | 最大记录数量 |
| **Vector DB** | `db_path` | `"data/vector_db.json"` | 数据库路径 |
| **Vector DB** | `persist_directory` | `"data/chroma_db"` | 持久化目录 |
| **Vector DB** | `embedding_model` | `"all-MiniLM-L6-v2"` | 嵌入模型 |
| **Graph DB** | `uri` | `"bolt://localhost:7687"` | Neo4j URI |
| **Graph DB** | `username` | `"neo4j"` | 用户名 |
| **Graph DB** | `password` | - | 密码 |

### 访问延迟目标

| 层级 | 目标延迟 | 用途 |
|------|----------|------|
| **Context RAM** | <10ms | 实时决策支持 |
| **Vector DB** | <100ms | 经验复用、相似案例匹配 |
| **Graph DB** | <500ms | 逻辑推理、因果分析 |

---

## 使用示例

### 示例 1：使用 Context RAM

```python
from src.prome.memory.context_ram import ContextRAM
from src.prome.core.schemas import ExecutionLog, Action
from datetime import datetime
from uuid import uuid4

# 初始化
context_ram = ContextRAM(max_size=100)

# 添加日志
log = ExecutionLog(
    log_id=uuid4(),
    timestamp=datetime.utcnow(),
    action=Action(
        skill_name="mock_grab",
        parameters={"target": "红色立方体"}
    ),
    expected_outcome="成功抓取",
    actual_feedback={"success": True},
    success=True
)

context_ram.add_log(log)

# 获取最近的日志
recent_logs = context_ram.get_recent_logs(count=5)
for log in recent_logs:
    print(f"技能: {log.action.skill_name}, 成功: {log.success}")

# 获取统计信息
stats = context_ram.get_statistics()
print(f"总记录数: {stats['total_count']}")
print(f"成功率: {stats['success_rate']:.2%}")
```

### 示例 2：使用 JSON Vector DB

```python
from src.prome.memory.json_vector_db import JSONVectorDB

# 初始化
db = JSONVectorDB("data/my_vector_db.json")

# 存储数据
db.store(
    item_id="exp_001",
    content="成功抓取红色立方体，使用参数 timeout=60",
    metadata={"type": "success", "skill": "grab"}
)

# 检索相似数据
results = db.retrieve_similar("抓取物体", top_k=3)
for result in results:
    print(f"内容: {result['content']}")
    print(f"相似度: {result['similarity']:.2%}")
    print(f"元数据: {result['metadata']}")
```

### 示例 3：使用 Chroma Vector DB

```python
from src.prome.memory.chroma_vector_db import ChromaVectorDB

# 初始化
db = ChromaVectorDB(
    persist_directory="data/chroma_db",
    embedding_model="all-MiniLM-L6-v2"
)

# 存储错误案例
error_id = db.store_error_case(
    log=error_log,
    metadata={"environment": "production"}
)

# 检索相似错误
similar_errors = db.retrieve_similar_errors(
    query="timeout error during grab",
    skill_name="mock_grab",
    top_k=5
)

# 获取成功案例
success_cases = db.get_successful_cases(
    skill_name="mock_grab",
    top_k=10
)
```

### 示例 4：使用知识图谱

```python
from src.prome.memory.graph_db import KnowledgeGraph

# 初始化
kg = KnowledgeGraph(
    uri="bolt://localhost:7687",
    username="neo4j",
    password="your_password"
)

# 添加节点
skill_node = kg.add_node(
    entity_type="SKILL",
    properties={
        "name": "optimized_grab",
        "description": "优化的抓取技能",
        "success_rate": 0.85
    }
)

error_node = kg.add_node(
    entity_type="ERROR",
    properties={
        "type": "timeout",
        "description": "执行超时"
    }
)

# 添加关系
kg.add_relation(
    from_node=skill_node,
    to_node=error_node,
    relation_type="CAN_CAUSE",
    properties={"probability": 0.15}
)

# 查询
results = kg.query(
    "MATCH (s:SKILL)-[r:CAN_CAUSE]->(e:ERROR) RETURN s.name, e.type"
)

# 查找路径
paths = kg.find_path(skill_node, error_node, max_depth=3)
```

### 示例 5：使用记忆管理器

```python
from src.prome.memory.manager import MemoryManager

# 初始化
memory_manager = MemoryManager(
    context_ram_size=100,
    vector_db_path="data/vector_db.json",
    graph_db_uri="bolt://localhost:7687"
)

# 存储经验
memory_manager.store_experience(
    log=execution_log,
    experience_type="success"
)

# 检索相关上下文
context = memory_manager.retrieve_relevant_context(
    query="如何抓取物体",
    top_k=5
)

print(f"相似经验: {len(context['similar_experiences'])}")
print(f"相关知识: {len(context['related_knowledge'])}")

# 更新知识图谱
memory_manager.update_knowledge(
    entity_type="SKILL",
    properties={
        "name": "new_skill",
        "description": "新技能描述"
    }
)
```

---

## 数据存储格式

### Context RAM 数据格式

```json
{
  "logs": [
    {
      "log_id": "uuid",
      "timestamp": "2026-04-10T10:00:00Z",
      "action": {
        "skill_name": "mock_grab",
        "parameters": {"target": "红色立方体"}
      },
      "expected_outcome": "成功抓取",
      "actual_feedback": {"success": true},
      "success": true
    }
  ],
  "statistics": {
    "total_count": 50,
    "success_count": 45,
    "failure_count": 5,
    "success_rate": 0.9
  }
}
```

### Vector DB 数据格式

```json
{
  "items": [
    {
      "id": "exp_001",
      "content": "成功抓取红色立方体",
      "embedding": [0.1, 0.2, ...],
      "metadata": {
        "type": "success",
        "skill": "grab",
        "timestamp": "2026-04-10T10:00:00Z"
      }
    }
  ]
}
```

### Graph DB 节点格式

```cypher
CREATE (s:SKILL {
  id: "skill_001",
  name: "optimized_grab",
  description: "优化的抓取技能",
  success_rate: 0.85,
  created_at: "2026-04-10T10:00:00Z"
})
```

---

## 性能优化

### Context RAM 优化

- 使用循环缓冲区避免内存溢出
- 批量操作减少锁竞争
- 异步写入提升性能

### Vector DB 优化

- 使用专业嵌入模型提升检索质量
- 批量向量计算减少延迟
- 索引优化加速查询

### Graph DB 优化

- 创建适当的索引
- 优化 Cypher 查询
- 使用查询缓存

---

## 注意事项

### 1. 数据一致性

- 定期备份记忆数据
- 实施数据版本控制
- 监控数据完整性

### 2. 存储管理

- 监控存储空间使用
- 定期清理过期数据
- 实施数据压缩策略

### 3. 访问控制

- 实施适当的访问权限
- 记录访问日志
- 防止未授权访问

### 4. 性能监控

- 监控访问延迟
- 监控命中率
- 监控存储增长

---

## 相关文档

- [架构概述](../architecture/overview.md) - 记忆系统在架构中的位置
- [Inner Loop 模块](inner-loop.md) - 使用 Context RAM
- [Middle Loop 模块](middle-loop.md) - 使用 Vector DB
- [知识图谱模块](knowledge-graph.md) - Graph DB 详细说明
