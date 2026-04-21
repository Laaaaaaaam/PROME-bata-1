# Middle Loop 模块技术文档

## 功能概述

Middle Loop（中环）是 PROME 系统的分析层，负责分析探索过程中的成败，更新知识库，产生新假设。它模拟了人类在行动后的反思和学习过程，实现分钟级的智能反思机制。

### 核心特性

- **错误特征提取**：自动识别和分类错误类型
- **相似错误检索**：从向量数据库检索历史相似错误
- **多层级归因**：低级错误、经验盲区、知识瓶颈三层归因
- **经验提炼**：从成功和失败中提取有价值经验
- **假设生成**：基于分析结果生成改进假设
- **持续学习**：自动更新知识库和经验库

---

## 核心组件

### 1. Enhanced Middle Loop

**文件路径**: `src/prome/loops/enhanced_middle_loop.py`

**功能描述**: 增强版 Middle Loop，集成向量数据库的错误检索逻辑，支持持续学习和案例更新。

### 2. ChromaDB Vector DB

**文件路径**: `src/prome/memory/chroma_vector_db.py`

**功能描述**: 生产级向量数据库，支持本地持久化存储和高效相似性检索。

### 3. Error Extractor

**文件路径**: `src/prome/core/error_extractor.py`

**功能描述**: 从执行日志中提取错误特征，分类错误类型，生成错误签名。

---

## 接口说明

### EnhancedMiddleLoop 类

```python
class EnhancedMiddleLoop:
    """
    增强版 Middle Loop
    
    集成向量数据库的错误检索和持续学习机制
    """
    
    def __init__(
        self,
        vector_db: ChromaVectorDB,
        llm_provider: LLMProvider,
        similarity_threshold: float = 0.7
    ):
        """
        初始化 Middle Loop
        
        Args:
            vector_db: ChromaDB 向量数据库实例
            llm_provider: LLM 提供商实例
            similarity_threshold: 相似度阈值
        """
        pass
    
    def analyze_failure(
        self,
        error_log: ExecutionLog
    ) -> Tuple[List[Hypothesis], Dict[str, Any]]:
        """
        分析失败日志
        
        Args:
            error_log: 执行失败日志
            
        Returns:
            元组，包含：
            - 假设列表
            - 分析结果字典
        """
        pass
    
    def find_similar_past_errors(
        self,
        error_description: str,
        skill_name: Optional[str] = None,
        min_similarity: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        查找历史相似错误
        
        Args:
            error_description: 错误描述
            skill_name: 技能名称（可选，用于过滤）
            min_similarity: 最小相似度
            
        Returns:
            相似错误列表
        """
        pass
    
    def get_solution_recommendations(
        self,
        skill_name: str,
        error_type: str
    ) -> Dict[str, Any]:
        """
        获取解决方案推荐
        
        Args:
            skill_name: 技能名称
            error_type: 错误类型
            
        Returns:
            推荐方案字典，包含：
            - successful_cases: 成功案例列表
            - pattern_suggestions: 模式建议列表
        """
        pass
    
    def learn_from_success(self, success_log: ExecutionLog) -> None:
        """
        从成功案例中学习
        
        Args:
            success_log: 执行成功日志
        """
        pass
    
    def generate_hypotheses(
        self,
        analysis_result: Dict[str, Any]
    ) -> List[Hypothesis]:
        """
        生成改进假设
        
        Args:
            analysis_result: 分析结果
            
        Returns:
            假设列表
        """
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
    
    def store_hypothesis(
        self,
        hypothesis: Hypothesis,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        存储假设
        
        Args:
            hypothesis: 假设对象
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
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        pass
```

### ErrorFeatureExtractor 类

```python
class ErrorFeatureExtractor:
    """
    错误特征提取器
    
    从执行日志中提取错误特征并分类
    """
    
    def __init__(self):
        """初始化错误特征提取器"""
        self.error_patterns = {
            'timeout': ['timeout', 'timed out', 'time out'],
            'parameter_error': ['invalid parameter', 'parameter error'],
            'not_found': ['not found', 'does not exist'],
            'permission_error': ['permission denied', 'access denied'],
            'network_error': ['connection failed', 'network error'],
            'resource_error': ['out of memory', 'resource exhausted'],
            'state_error': ['invalid state', 'illegal state'],
            'execution_error': ['execution failed', 'runtime error']
        }
    
    def extract(self, error_log: ExecutionLog) -> ErrorFeatures:
        """
        提取错误特征
        
        Args:
            error_log: 执行日志
            
        Returns:
            错误特征对象
        """
        pass
    
    def classify_error_type(self, error_message: str) -> str:
        """
        分类错误类型
        
        Args:
            error_message: 错误消息
            
        Returns:
            错误类型
        """
        pass
    
    def generate_error_signature(self, features: ErrorFeatures) -> str:
        """
        生成错误签名
        
        Args:
            features: 错误特征
            
        Returns:
            错误签名（用于快速匹配）
        """
        pass
    
    def compare_errors(
        self,
        features1: ErrorFeatures,
        features2: ErrorFeatures
    ) -> float:
        """
        比较两个错误的相似度
        
        Args:
            features1: 第一个错误特征
            features2: 第二个错误特征
            
        Returns:
            相似度分数 (0-1)
        """
        pass
```

---

## 参数定义

### ErrorFeatures 数据结构

```python
class ErrorFeatures(BaseModel):
    """错误特征数据结构"""
    
    error_type: str                    # 错误类型
    error_category: str                # 错误类别（critical/error/warning）
    severity: str                      # 严重性级别
    keywords: List[str]                # 关键词列表
    signature: str                     # 错误签名
    context: Dict[str, Any]            # 错误上下文
    timestamp: datetime                # 时间戳
```

### Hypothesis 数据结构

```python
class Hypothesis(BaseModel):
    """假设数据结构"""
    
    hypothesis_id: UUID                # 假设唯一标识
    problem_description: str           # 问题描述
    proposed_solution: str             # 提议的解决方案
    priority: float                    # 优先级分数 (0-1)
    status: str                        # 状态（pending/verified/rejected）
    created_at: datetime               # 创建时间
    verified_at: Optional[datetime]    # 验证时间
    verification_result: Optional[Dict] # 验证结果
```

### 配置参数

| 参数名 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `similarity_threshold` | float | `0.7` | 相似度阈值 |
| `persist_directory` | str | `"data/chroma_db"` | ChromaDB 持久化目录 |
| `embedding_model` | str | `"all-MiniLM-L6-v2"` | 嵌入模型名称 |
| `max_hypotheses` | int | `10` | 最大假设数量 |
| `min_similarity` | float | `0.5` | 最小相似度 |

---

## 使用示例

### 示例 1：分析失败日志

```python
from src.prome.memory.chroma_vector_db import ChromaVectorDB
from src.prome.loops.enhanced_middle_loop import EnhancedMiddleLoop
from src.prome.llm.provider import LLMProvider
from src.prome.core.schemas import ExecutionLog, Action
from datetime import datetime
from uuid import uuid4

# 初始化组件
vector_db = ChromaVectorDB("data/chroma_db")
llm_provider = LLMProvider()
middle_loop = EnhancedMiddleLoop(vector_db, llm_provider)

# 创建失败日志
error_log = ExecutionLog(
    log_id=uuid4(),
    timestamp=datetime.utcnow(),
    action=Action(
        skill_name="mock_grab",
        parameters={"target": "红色立方体"}
    ),
    expected_outcome="成功抓取红色立方体",
    actual_feedback={"success": False, "error": "Timeout"},
    success=False,
    error_delta="Timeout: execution time exceeded 30 seconds"
)

# 分析失败
hypotheses, analysis = middle_loop.analyze_failure(error_log)

print(f"生成的假设数量: {len(hypotheses)}")
print(f"相似错误数量: {len(analysis['similar_errors'])}")

for hypothesis in hypotheses:
    print(f"假设: {hypothesis.problem_description}")
    print(f"解决方案: {hypothesis.proposed_solution}")
    print(f"优先级: {hypothesis.priority:.2f}")
```

### 示例 2：查找相似错误

```python
# 查找相似错误
similar_errors = middle_loop.find_similar_past_errors(
    error_description="timeout when executing grab operation",
    skill_name="mock_grab",
    min_similarity=0.5
)

for error in similar_errors:
    print(f"相似度: {error['similarity']:.2%}")
    print(f"文档: {error['document']}")
    print(f"元数据: {error['metadata']}")
```

### 示例 3：获取解决方案推荐

```python
# 获取推荐方案
recommendations = middle_loop.get_solution_recommendations(
    skill_name="mock_grab",
    error_type="timeout"
)

print("成功案例:")
for case in recommendations['successful_cases']:
    print(f"  技能: {case['metadata']['skill_name']}")
    print(f"  参数: {case['metadata']['parameters']}")

print("\n模式建议:")
for suggestion in recommendations['pattern_suggestions']:
    print(f"  - {suggestion}")
```

### 示例 4：持续学习

```python
# 从成功案例中学习
success_log = ExecutionLog(
    log_id=uuid4(),
    timestamp=datetime.utcnow(),
    action=Action(
        skill_name="mock_grab",
        parameters={"target": "蓝色球体", "timeout": 60}
    ),
    expected_outcome="成功抓取",
    actual_feedback={"success": True},
    success=True
)

middle_loop.learn_from_success(success_log)
print("成功案例已学习并存储")
```

### 示例 5：直接使用 ChromaDB

```python
from src.prome.memory.chroma_vector_db import ChromaVectorDB

# 初始化数据库
db = ChromaVectorDB("data/my_chroma_db")

# 存储错误案例
error_id = db.store_error_case(
    log=error_log,
    metadata={"environment": "production", "version": "1.0"}
)

# 检索相似错误
similar = db.retrieve_similar_errors(
    query="timeout error during grab",
    skill_name="mock_grab",
    top_k=5
)

# 获取统计信息
stats = db.get_statistics()
print(f"错误案例数: {stats['error_count']}")
print(f"成功案例数: {stats['success_count']}")
print(f"假设数: {stats['hypothesis_count']}")
```

---

## 错误类型分类

### 支持的错误类型

| 错误类型 | 描述 | 关键词 |
|----------|------|--------|
| `timeout` | 超时错误 | timeout, timed out, time out |
| `parameter_error` | 参数错误 | invalid parameter, parameter error |
| `not_found` | 未找到错误 | not found, does not exist |
| `permission_error` | 权限错误 | permission denied, access denied |
| `network_error` | 网络错误 | connection failed, network error |
| `resource_error` | 资源错误 | out of memory, resource exhausted |
| `state_error` | 状态错误 | invalid state, illegal state |
| `execution_error` | 执行错误 | execution failed, runtime error |

### 错误严重性级别

| 级别 | 描述 | 处理策略 |
|------|------|----------|
| `critical` | 严重错误 | 立即停止，需要人工干预 |
| `high` | 高级错误 | 触发 Outer Loop 验证 |
| `medium` | 中级错误 | Middle Loop 分析处理 |
| `low` | 低级错误 | 简单重试或参数调整 |

---

## 工作流程

### 失败分析流程

```
┌─────────────────────────────────────────────────────────────┐
│                    Middle Loop 分析流程                      │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   1. 接收失败日志                                           │
│   └── 从 Inner Loop 获取                                    │
│   └── 验证日志完整性                                        │
│                                                             │
│   2. 错误特征提取                                           │
│   └── 分类错误类型                                          │
│   └── 评估严重性                                            │
│   └── 生成错误签名                                          │
│                                                             │
│   3. 相似错误检索                                           │
│   └── 向量化错误描述                                        │
│   └── 查询 ChromaDB                                         │
│   └── 过滤低相似度结果                                      │
│                                                             │
│   4. 多层级归因                                             │
│   └── 低级错误：参数调整                                    │
│   └── 经验盲区：搜索知识库                                  │
│   └── 知识瓶颈：外部搜索                                    │
│                                                             │
│   5. 经验提炼                                               │
│   └── 提取成功参数                                          │
│   └── 识别失败模式                                          │
│   └── 更新知识图谱                                          │
│                                                             │
│   6. 假设生成                                               │
│   └── 调用 LLM 生成假设                                     │
│   └── 评估假设优先级                                        │
│   └── 排序并返回                                            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 性能优化

### 向量检索优化

- 使用 Sentence Transformers 的 `all-MiniLM-L6-v2` 模型
- 支持按技能名称过滤，减少检索范围
- 可配置相似度阈值，过滤低相关性结果

### 存储优化

- 错误案例和成功案例分离存储
- 支持本地持久化，避免重复计算
- 自动提取元数据，支持快速过滤

### 性能指标

| 指标 | 目标值 | 实际值 |
|------|--------|--------|
| 检索延迟 | <100ms | <100ms |
| 特征提取延迟 | <50ms | <50ms |
| 假设生成延迟 | <5s | 2-5s |
| 存储延迟 | <50ms | <50ms |

---

## 注意事项

### 1. 向量数据库初始化

- 确保 `persist_directory` 路径存在且有写权限
- 首次使用会下载嵌入模型（约 90MB）
- 建议在项目根目录下创建 `data/chroma_db` 目录

### 2. 相似度阈值设置

- 高精度场景：设置 >= 0.8
- 平衡场景：设置 >= 0.6
- 高召回场景：设置 >= 0.4

### 3. 持续学习策略

- 定期清理低质量案例
- 优先学习高价值成功案例
- 更新假设状态和验证结果

### 4. 性能监控

- 监控向量数据库大小
- 监控检索响应时间
- 监控错误匹配准确率

---

## 故障排除

### 问题 1：向量数据库初始化失败

**解决方案**:
1. 检查 `persist_directory` 路径权限
2. 确保磁盘空间充足
3. 检查 chromadb 版本兼容性

### 问题 2：检索结果不准确

**解决方案**:
1. 调整相似度阈值
2. 增加训练案例数量
3. 优化错误描述文本

### 问题 3：检索速度慢

**解决方案**:
1. 使用技能名称过滤
2. 减少返回结果数量
3. 优化硬件配置

---

## 相关文档

- [三环系统详解](../architecture/three-loop-system.md) - Middle Loop 在三环中的位置
- [Inner Loop 模块](inner-loop.md) - 前置的执行层
- [Outer Loop 模块](outer-loop.md) - 后续的验证层
- [记忆系统](memory-system.md) - 向量数据库详细说明
