# Inner Loop (感知->ReAct->执行) 运行说明文档

## 概述

本文档介绍如何使用基于LangChain框架开发的Inner Loop（感知->ReAct->执行）完整流程。该系统实现了智能体的核心循环机制，包括感知环境、推理决策、执行动作和反馈学习四个核心环节。

## 系统架构

### 核心组件

1. **JSON向量数据库** (`src/prome/memory/json_vector_db.py`)
   - 基于本地JSON文件的轻量级向量数据库
   - 支持相似度查询和上下文检索
   - 无需外部依赖，适合快速原型开发

2. **模拟动作API** (`src/prome/skills/primitives/mock_actions.py`)
   - 提供5个模拟动作函数：
     - `mock_grab`: 模拟抓取功能
     - `mock_analyze`: 模拟分析功能
     - `mock_store`: 模拟存储功能
     - `mock_move`: 模拟移动功能
     - `mock_observe`: 模拟观察功能

3. **ReAct智能体** (`src/prome/loops/langchain_react_agent.py`)
   - 基于LangChain框架实现
   - 完整的Inner Loop流程：感知->推理->决策->执行
   - 支持多种LLM后端（OpenAI、智谱AI等）

4. **日志系统** (`src/prome/core/logger.py`)
   - 结构化日志记录
   - 支持文件和控制台输出
   - 详细的步骤追踪

## 安装配置

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

主要依赖包括：
- LangChain框架（langchain, langchain-community, langchain-openai, langchain-core）
- Pydantic（数据验证）
- NumPy（向量计算）
- OpenAI/ZhipuAI（LLM接口）

### 2. 配置环境变量

编辑 `.env` 文件，配置LLM API密钥：

**使用OpenAI：**
```env
llm_api_key=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
llm_model=gpt-4
```

**使用智谱AI：**
```env
llm_api_key=your_zhiyuan_api_key_here
llm_model=glm-4
```

## 运行测试

### 运行完整测试套件

```bash
python scripts/test_inner_loop.py
```

测试套件包括：
1. JSON向量数据库功能测试
2. 模拟动作API测试
3. ReAct智能体基本功能测试
4. 简单工作流程演示
5. 完整Inner Loop流程测试（需要LLM API）

### 测试输出示例

```
============================================================
Inner Loop 完整测试套件
============================================================

============================================================
测试1: JSON向量数据库功能
============================================================

1.1 存储测试数据
数据库中共有 3 条记录

1.2 相似度检索测试
查询 '抓取物体' 的相似结果:
  1. 抓取红色物体 (相似度: 0.9234)
  2. 分析传感器数据 (相似度: 0.8123)

✓ JSON向量数据库测试完成
```

## 使用示例

### 示例1：简单工作流程

```python
from src.prome.core.schemas import State
from src.prome.loops.langchain_react_agent import ReactAgent
from datetime import datetime
from uuid import uuid4

# 初始化智能体
agent = ReactAgent("data/vector_db.json")

# 创建初始状态
initial_state = State(
    state_id=uuid4(),
    timestamp=datetime.utcnow(),
    features={"location": "实验室", "status": "待命"},
    raw_context="需要抓取红色物体"
)

# 运行Inner Loop
goal = "抓取红色立方体并分析其特征"
result = agent.run_inner_loop(initial_state, goal, max_iterations=5)

print(f"执行结果: {result['message']}")
print(f"迭代次数: {result['iterations']}")
```

### 示例2：单独使用向量数据库

```python
from src.prome.memory.json_vector_db import JSONVectorDB

# 初始化数据库
db = JSONVectorDB("data/my_vector_db.json")

# 存储数据
db.store(
    item_id="exp_001",
    content="成功抓取红色立方体",
    metadata={"type": "success", "skill": "grab"}
)

# 检索相似数据
results = db.retrieve_similar("抓取物体", top_k=3)
for result in results:
    print(f"{result['content']} - 相似度: {result['similarity']}")
```

### 示例3：使用模拟动作API

```python
from src.prome.skills.primitives.mock_actions import mock_grab, mock_analyze, mock_store

# 执行抓取
result = mock_grab(target="红色立方体", position={"x": 1.0, "y": 2.0, "z": 3.0})
print(result['message'])

# 执行分析
result = mock_analyze(data_type="object", content="红色立方体")
print(f"分析置信度: {result['analysis']['confidence']}")

# 执行存储
result = mock_store(data="分析结果", storage_type="database")
print(f"存储ID: {result['storage_id']}")
```

## Inner Loop流程详解

### 1. 感知环节 (Perception)

智能体从环境中获取信息：
- 当前状态特征
- 向量数据库中的相似经验
- 最近的执行历史

```python
context = agent.perceive(current_state)
```

### 2. 推理环节 (Reasoning)

基于感知到的信息进行推理：
- 分析目标任务
- 评估可用技能
- 生成行动计划

```python
thought, reasoning_context = agent.reason(goal, context)
```

### 3. 决策环节 (Decision)

根据推理结果选择具体行动：
- 使用LangChain ReAct Agent
- 选择合适的技能
- 确定执行参数

```python
action = agent.decide(reasoning_result)
```

### 4. 执行环节 (Execution)

执行决策的行动并记录结果：
- 调用技能API
- 记录执行日志
- 更新向量数据库

```python
result = agent.execute(action, current_state)
```

## 日志系统

### 配置日志

```python
from src.prome.core.logger import setup_logging, create_session_logger

# 设置日志级别和输出文件
setup_logging(log_level="INFO", log_file="logs/inner_loop.log")

# 创建会话日志记录器
logger = create_session_logger()
```

### 日志示例

```
2026-04-10 10:00:00 - InnerLoop.session_001 - INFO - ============================================================
2026-04-10 10:00:00 - InnerLoop.session_001 - INFO - 步骤 1: 感知环节 - 开始
2026-04-10 10:00:00 - InnerLoop.session_001 - INFO -   状态特征: 3 个
2026-04-10 10:00:00 - InnerLoop.session_001 - INFO -   上下文项: 5 个
2026-04-10 10:00:00 - InnerLoop.session_001 - INFO - ============================================================
```

## 文件结构

```
PROME/
├── data/
│   └── vector_db.json              # JSON向量数据库示例文件
├── logs/
│   └── inner_loop_test.log         # 测试日志文件
├── scripts/
│   └── test_inner_loop.py          # 测试脚本
└── src/
    └── prome/
        ├── core/
        │   ├── logger.py           # 日志模块
        │   └── schemas.py          # 数据结构定义
        ├── loops/
        │   └── langchain_react_agent.py  # ReAct智能体
        ├── memory/
        │   └── json_vector_db.py   # JSON向量数据库
        └── skills/
            └── primitives/
                └── mock_actions.py # 模拟动作API
```

## 关键特性

### 1. 完整的Inner Loop流程

- **感知**：从环境和记忆中获取上下文
- **推理**：基于目标进行思考和规划
- **决策**：选择最优行动方案
- **执行**：执行动作并记录反馈

### 2. 本地JSON向量数据库

- 无需外部数据库依赖
- 支持相似度查询
- 轻量级且易于维护

### 3. 模块化设计

- 各组件独立可测试
- 易于扩展和定制
- 支持多种LLM后端

### 4. 详细的日志记录

- 每个步骤都有详细记录
- 支持文件和控制台输出
- 便于调试和分析

## 注意事项

1. **LLM API配置**：完整Inner Loop测试需要配置有效的LLM API密钥
2. **向量嵌入**：当前使用简单的字符频率嵌入，生产环境建议使用专业嵌入模型
3. **并发安全**：JSON文件数据库不适合高并发场景，生产环境建议使用专业数据库
4. **错误处理**：系统已包含基本错误处理，可根据需要扩展

## 扩展指南

### 添加新的模拟动作

在 `src/prome/skills/primitives/mock_actions.py` 中添加新函数：

```python
def mock_new_action(param1: str, param2: int = 0) -> Dict[str, Any]:
    """新的模拟动作"""
    logger.info(f"执行新动作: {param1}")
    print("正在执行新动作")
    
    return {
        "success": True,
        "message": f"成功执行新动作: {param1}",
        "timestamp": time.time()
    }
```

### 自定义向量嵌入

修改 `JSONVectorDB._simple_embedding` 方法，使用专业嵌入模型：

```python
def _simple_embedding(self, text: str) -> List[float]:
    """使用专业嵌入模型"""
    from langchain_openai import OpenAIEmbeddings
    
    embeddings = OpenAIEmbeddings()
    return embeddings.embed_query(text)
```

## 故障排除

### 问题1：LLM API调用失败

**解决方案**：
- 检查 `.env` 文件中的API密钥配置
- 确认网络连接正常
- 查看API配额是否充足

### 问题2：向量数据库加载失败

**解决方案**：
- 检查JSON文件格式是否正确
- 确认文件路径和权限
- 查看日志文件获取详细错误信息

### 问题3：测试运行缓慢

**解决方案**：
- 减少最大迭代次数
- 使用更快的LLM模型
- 优化向量嵌入计算

## 总结

本Inner Loop系统提供了一个完整的智能体循环框架，包括：

✅ 基于LangChain的ReAct智能体架构
✅ 本地JSON向量数据库
✅ 5个模拟动作API函数
✅ 完整的循环流程实现
✅ 详细的日志记录功能
✅ 完整的测试用例

系统设计遵循模块化原则，易于扩展和定制，适合快速原型开发和概念验证。
