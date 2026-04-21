# Middle Loop 错误检索系统文档

## 概述

本文档介绍基于ChromaDB向量数据库的Middle Loop错误检索系统。该系统能够在AI遇到错误时，自动从向量数据库中检索历史上记录的相似错误案例，并提供相关的解决方案和处理经验。

## 系统架构

### 核心组件

1. **ChromaDB向量数据库** (`src/prome/memory/chroma_vector_db.py`)
   - 生产级向量数据库，支持本地持久化存储
   - 使用Sentence Transformers进行文本向量化
   - 支持错误案例、成功案例和假设的独立存储

2. **错误特征提取器** (`src/prome/core/error_extractor.py`)
   - 从执行日志中提取错误特征
   - 分类错误类型（timeout、parameter_error、network_error等）
   - 生成错误签名用于快速匹配

3. **增强版Middle Loop** (`src/prome/loops/enhanced_middle_loop.py`)
   - 集成向量数据库的错误检索逻辑
   - 基于历史错误生成改进假设
   - 支持持续学习和案例更新

## 功能特性

### 1. 错误特征提取

系统自动提取以下错误特征：

- **错误类型**: timeout、parameter_error、not_found、permission_error、network_error等
- **错误类别**: critical、error、warning、info
- **严重性级别**: critical、high、medium、low
- **错误关键词**: 从错误信息中提取的关键词
- **错误签名**: 用于快速匹配的唯一标识

### 2. 向量化存储

所有错误案例都会被向量化并存储到ChromaDB：

- **错误案例集合**: 存储所有失败的执行日志
- **成功案例集合**: 存储所有成功的执行日志
- **假设集合**: 存储生成的改进假设

### 3. 相似性检索

当发生新错误时，系统会：

1. 提取错误特征并生成向量
2. 在向量数据库中检索相似错误
3. 返回相似度排序的历史案例
4. 提供成功解决方案参考

### 4. 持续学习

系统支持持续学习和改进：

- 自动存储新的错误案例
- 学习成功执行的参数和策略
- 更新假设状态和解决方案

## 安装配置

### 1. 安装依赖

```bash
pip install chromadb>=0.4.0 sentence-transformers>=2.2.0
```

### 2. 初始化向量数据库

```python
from src.prome.memory.chroma_vector_db import ChromaVectorDB

# 初始化向量数据库
vector_db = ChromaVectorDB(persist_directory="data/chroma_db")
```

### 3. 配置Middle Loop

```python
from src.prome.loops.enhanced_middle_loop import EnhancedMiddleLoop
from src.prome.llm.provider import LLMProvider

# 初始化Middle Loop
llm_provider = LLMProvider()
middle_loop = EnhancedMiddleLoop(
    vector_db=vector_db,
    llm_provider=llm_provider,
    similarity_threshold=0.7
)
```

## 使用示例

### 示例1：错误分析和检索

```python
from src.prome.core.schemas import ExecutionLog
from datetime import datetime
from uuid import uuid4

# 创建执行日志
error_log = ExecutionLog(
    log_id=uuid4(),
    timestamp=datetime.utcnow(),
    action=Action(skill_name="mock_grab", parameters={"target": "红色立方体"}),
    expected_outcome="成功抓取红色立方体",
    actual_feedback={"success": False, "error": "Timeout"},
    success=False,
    error_delta="Timeout: execution time exceeded 30 seconds"
)

# 分析错误
hypotheses, analysis_result = middle_loop.analyze_failure(error_log)

# 查看相似错误
for error in analysis_result['similar_errors']:
    print(f"相似度: {error['similarity']:.2%}")
    print(f"技能: {error['metadata']['skill_name']}")
    print(f"错误类型: {error['metadata']['error_type']}")
```

### 示例2：查找历史相似错误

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
```

### 示例3：获取解决方案推荐

```python
# 获取推荐方案
recommendations = middle_loop.get_solution_recommendations(
    skill_name="mock_grab",
    error_type="timeout"
)

# 查看成功案例
for case in recommendations['successful_cases']:
    print(f"成功案例: {case['metadata']['skill_name']}")
    print(f"参数: {case['metadata']['parameters']}")

# 查看模式建议
for suggestion in recommendations['pattern_suggestions']:
    print(f"建议: {suggestion}")
```

### 示例4：持续学习

```python
# 从成功案例中学习
success_log = ExecutionLog(
    log_id=uuid4(),
    timestamp=datetime.utcnow(),
    action=Action(skill_name="mock_grab", parameters={"target": "蓝色球体"}),
    expected_outcome="成功抓取",
    actual_feedback={"success": True},
    success=True
)

middle_loop.learn_from_success(success_log)
```

## 错误类型分类

系统支持以下错误类型的自动识别：

| 错误类型 | 描述 | 关键词 |
|---------|------|--------|
| timeout | 超时错误 | timeout, timed out, time out |
| parameter_error | 参数错误 | invalid parameter, parameter error |
| not_found | 未找到错误 | not found, does not exist |
| permission_error | 权限错误 | permission denied, access denied |
| network_error | 网络错误 | connection failed, network error |
| resource_error | 资源错误 | out of memory, resource exhausted |
| state_error | 状态错误 | invalid state, illegal state |
| execution_error | 执行错误 | execution failed, runtime error |

## 性能优化

### 1. 向量检索优化

- 使用Sentence Transformers的all-MiniLM-L6-v2模型（平衡性能和准确度）
- 支持按技能名称过滤，减少检索范围
- 可配置相似度阈值，过滤低相关性结果

### 2. 存储优化

- 错误案例和成功案例分离存储
- 支持本地持久化，避免重复计算
- 自动提取元数据，支持快速过滤

### 3. 检索性能

- 典型检索时间：< 100ms
- 支持批量检索和并行处理
- 可配置返回结果数量

## 测试验证

### 运行测试套件

```bash
python scripts/test_middle_loop.py
```

测试套件包括：

1. **错误特征提取测试**
   - 验证错误类型分类
   - 验证错误严重性评估
   - 验证错误比较功能

2. **ChromaDB向量数据库测试**
   - 验证错误案例存储
   - 验证成功案例存储
   - 验证相似性检索
   - 验证统计信息

3. **增强版Middle Loop测试**
   - 验证错误分析流程
   - 验证假设生成
   - 验证错误检索
   - 验证解决方案推荐

4. **持续学习机制测试**
   - 验证错误学习
   - 验证成功学习
   - 验证知识积累

## 最佳实践

### 1. 错误信息记录

- 记录详细的错误信息，包括错误类型、参数、环境状态
- 使用标准化的错误描述格式
- 包含足够的上下文信息

### 2. 相似度阈值设置

- 高精度场景：设置相似度阈值 >= 0.8
- 平衡场景：设置相似度阈值 >= 0.6
- 高召回场景：设置相似度阈值 >= 0.4

### 3. 持续学习策略

- 定期清理低质量案例
- 优先学习高价值成功案例
- 更新假设状态和验证结果

### 4. 性能监控

- 监控向量数据库大小
- 监控检索响应时间
- 监控错误匹配准确率

## 故障排除

### 问题1：向量数据库初始化失败

**解决方案**：
- 检查persist_directory路径权限
- 确保磁盘空间充足
- 检查chromadb版本兼容性

### 问题2：检索结果不准确

**解决方案**：
- 调整相似度阈值
- 增加训练案例数量
- 优化错误描述文本

### 问题3：检索速度慢

**解决方案**：
- 使用技能名称过滤
- 减少返回结果数量
- 优化硬件配置

## 扩展指南

### 添加新的错误类型

在`ErrorFeatureExtractor`中添加新的错误模式：

```python
self.error_patterns['new_error_type'] = [
    r'error pattern 1',
    r'error pattern 2'
]
```

### 自定义向量化模型

修改ChromaDB的嵌入函数：

```python
from chromadb.utils import embedding_functions

custom_embedding = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="your-model-name"
)
```

### 集成其他向量数据库

实现自定义向量数据库接口，参考`ChromaVectorDB`类。

## 总结

Middle Loop错误检索系统提供了完整的错误检索和持续学习机制：

✅ 生产级ChromaDB向量数据库
✅ 智能错误特征提取
✅ 高效相似性检索
✅ 持续学习机制
✅ 解决方案推荐
✅ 完整的测试验证

系统设计遵循模块化原则，易于扩展和定制，适合生产环境部署。
