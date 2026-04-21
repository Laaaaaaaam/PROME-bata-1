# Inner Loop 模块技术文档

## 功能概述

Inner Loop（内环）是 PROME 系统的执行层，负责在真实或虚拟环境中完成具体任务，并收集反馈。它模拟了人类在执行任务时的快速感知-决策-执行循环，实现秒级响应的智能体行为。

### 核心特性

- **秒级响应**：快速感知环境并执行动作
- **ReAct 模式**：思考-执行-观察的动态循环
- **经验检索**：从向量数据库检索相似经验
- **日志记录**：自动记录执行过程和结果
- **多 LLM 支持**：支持 OpenAI、智谱 AI 等多种大语言模型

---

## 核心组件

### 1. ReAct Agent

**文件路径**: `src/prome/loops/langchain_react_agent.py`

**功能描述**: 基于 LangChain 框架实现的 ReAct 智能体，负责感知环境、推理决策和执行动作。

### 2. JSON Vector DB

**文件路径**: `src/prome/memory/json_vector_db.py`

**功能描述**: 基于本地 JSON 文件的轻量级向量数据库，支持相似度查询和上下文检索。

### 3. Mock Actions

**文件路径**: `src/prome/skills/primitives/mock_actions.py`

**功能描述**: 提供 5 个模拟动作函数，用于测试和演示。

### 4. Logger

**文件路径**: `src/prome/core/logger.py`

**功能描述**: 结构化日志记录系统，支持文件和控制台输出。

---

## 接口说明

### ReActAgent 类

```python
class ReactAgent:
    """
    基于 LangChain 的 ReAct 智能体
    
    实现感知-推理-决策-执行的完整循环
    """
    
    def __init__(
        self,
        vector_db_path: str = "data/vector_db.json",
        llm_provider: Optional[LLMProvider] = None,
        max_iterations: int = 10
    ):
        """
        初始化 ReAct 智能体
        
        Args:
            vector_db_path: 向量数据库路径
            llm_provider: LLM 提供商实例
            max_iterations: 最大迭代次数
        """
        pass
    
    def run_inner_loop(
        self,
        initial_state: State,
        goal: str,
        max_iterations: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        运行 Inner Loop 完整流程
        
        Args:
            initial_state: 初始状态
            goal: 任务目标
            max_iterations: 最大迭代次数
            
        Returns:
            执行结果字典，包含：
            - success: 是否成功
            - message: 结果消息
            - iterations: 迭代次数
            - logs: 执行日志列表
        """
        pass
    
    def perceive(self, current_state: State) -> Dict[str, Any]:
        """
        感知环境状态
        
        Args:
            current_state: 当前状态
            
        Returns:
            感知结果，包含：
            - features: 状态特征
            - similar_experiences: 相似经验
            - context: 历史上下文
        """
        pass
    
    def react_plan(self, goal: str, context: Dict[str, Any]) -> Action:
        """
        ReAct 模式的动态规划
        
        Args:
            goal: 任务目标
            context: 上下文信息
            
        Returns:
            下一步动作
        """
        pass
    
    def execute(self, action: Action, current_state: State) -> ExecutionResult:
        """
        执行动作并收集反馈
        
        Args:
            action: 待执行的动作
            current_state: 当前状态
            
        Returns:
            执行结果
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
            相似数据列表，每项包含：
            - id: 数据 ID
            - content: 文本内容
            - similarity: 相似度分数
            - metadata: 元数据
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

---

## 参数定义

### State 数据结构

```python
class State(BaseModel):
    """系统状态数据结构"""
    
    state_id: UUID                    # 状态唯一标识
    timestamp: datetime               # 时间戳
    features: Dict[str, Any]          # 状态特征
    raw_context: str                  # 原始上下文描述
    metadata: Optional[Dict] = None   # 额外元数据
```

### Action 数据结构

```python
class Action(BaseModel):
    """动作数据结构"""
    
    action_id: UUID                   # 动作唯一标识
    skill_name: str                   # 技能名称
    parameters: Dict[str, Any]        # 动作参数
    expected_outcome: str             # 预期结果
    reasoning: Optional[str] = None   # 推理过程
```

### ExecutionLog 数据结构

```python
class ExecutionLog(BaseModel):
    """执行日志数据结构"""
    
    log_id: UUID                      # 日志唯一标识
    timestamp: datetime               # 时间戳
    action: Action                    # 执行的动作
    expected_outcome: str             # 预期结果
    actual_feedback: Dict[str, Any]   # 实际反馈
    success: bool                     # 是否成功
    error_delta: Optional[str] = None # 错误差异（失败时）
```

### 配置参数

| 参数名 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `vector_db_path` | str | `"data/vector_db.json"` | 向量数据库路径 |
| `max_iterations` | int | `10` | 最大迭代次数 |
| `llm_model` | str | `"glm-4"` | LLM 模型名称 |
| `llm_api_key` | str | - | LLM API 密钥 |
| `log_level` | str | `"INFO"` | 日志级别 |
| `log_file` | str | `"logs/inner_loop.log"` | 日志文件路径 |

---

## 使用示例

### 示例 1：基本使用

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

# 运行 Inner Loop
goal = "抓取红色立方体并分析其特征"
result = agent.run_inner_loop(initial_state, goal, max_iterations=5)

print(f"执行结果: {result['message']}")
print(f"迭代次数: {result['iterations']}")
print(f"是否成功: {result['success']}")
```

### 示例 2：单独使用向量数据库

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
    print(f"{result['content']} - 相似度: {result['similarity']:.2%}")
```

### 示例 3：使用模拟动作 API

```python
from src.prome.skills.primitives.mock_actions import (
    mock_grab, 
    mock_analyze, 
    mock_store
)

# 执行抓取
result = mock_grab(
    target="红色立方体", 
    position={"x": 1.0, "y": 2.0, "z": 3.0}
)
print(result['message'])

# 执行分析
result = mock_analyze(
    data_type="object", 
    content="红色立方体"
)
print(f"分析置信度: {result['analysis']['confidence']}")

# 执行存储
result = mock_store(
    data="分析结果", 
    storage_type="database"
)
print(f"存储ID: {result['storage_id']}")
```

### 示例 4：自定义 LLM Provider

```python
from src.prome.llm.provider import LLMProvider
from src.prome.loops.langchain_react_agent import ReactAgent

# 创建自定义 LLM Provider
llm_provider = LLMProvider(
    api_key="your_api_key",
    model="gpt-4"
)

# 使用自定义 Provider 初始化智能体
agent = ReactAgent(
    vector_db_path="data/vector_db.json",
    llm_provider=llm_provider,
    max_iterations=10
)
```

---

## 工作流程

### 完整执行流程

```
┌─────────────────────────────────────────────────────────────┐
│                    Inner Loop 执行流程                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   1. 初始化                                                 │
│   └── 加载向量数据库                                        │
│   └── 初始化 LLM Provider                                   │
│   └── 创建日志记录器                                        │
│                                                             │
│   2. 感知环节 (Perception)                                  │
│   └── 获取当前状态特征                                      │
│   └── 检索相似历史经验                                      │
│   └── 获取上下文信息                                        │
│                                                             │
│   3. 推理环节 (Reasoning)                                   │
│   └── 构建 ReAct Prompt                                     │
│   └── 调用 LLM 进行推理                                     │
│   └── 解析返回的动作                                        │
│                                                             │
│   4. 执行环节 (Execution)                                   │
│   └── 验证动作参数                                          │
│   └── 调用技能 API                                          │
│   └── 收集执行反馈                                          │
│                                                             │
│   5. 日志记录 (Logging)                                     │
│   └── 创建执行日志                                          │
│   └── 存储到 Context RAM                                    │
│   └── 索引到 Vector DB                                      │
│                                                             │
│   6. 迭代判断                                               │
│   └── 检查是否达到目标                                      │
│   └── 检查是否超过最大迭代                                  │
│   └── 决定是否继续                                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### ReAct 循环

```
┌─────────────────────────────────────────────────────────────┐
│                    ReAct 循环模式                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌──────────┐                                             │
│   │  Thought │  思考：分析当前状态，决定下一步             │
│   └────┬─────┘                                             │
│        │                                                    │
│        ▼                                                    │
│   ┌──────────┐                                             │
│   │  Action  │  动作：执行具体的技能或操作                 │
│   └────┬─────┘                                             │
│        │                                                    │
│        ▼                                                    │
│   ┌──────────┐                                             │
│   │Observation│ 观察：获取执行结果和环境反馈              │
│   └────┬─────┘                                             │
│        │                                                    │
│        └──────────────> 循环继续                           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 注意事项

### 1. LLM API 配置

- 确保在 `.env` 文件中配置了有效的 LLM API 密钥
- 推荐使用智谱 AI（国内免费）进行开发测试
- 生产环境建议使用 OpenAI GPT-4

### 2. 向量嵌入

- 当前使用简单的字符频率嵌入，适合快速原型开发
- 生产环境建议使用专业嵌入模型（如 OpenAI Embeddings）
- 可通过修改 `_simple_embedding` 方法自定义嵌入方式

### 3. 并发安全

- JSON 文件数据库不适合高并发场景
- 生产环境建议使用 ChromaDB 或 Pinecone
- 多进程访问时需要加锁

### 4. 错误处理

- 系统已包含基本错误处理
- 建议根据具体业务需求扩展异常处理
- 关键操作应添加重试机制

### 5. 性能优化

- 启用 LLM 缓存可显著提升响应速度
- 批量处理向量操作可提高吞吐量
- 合理设置最大迭代次数避免无限循环

---

## 性能指标

| 指标 | 目标值 | 实际值 |
|------|--------|--------|
| 响应时间 | <1秒 | <1秒 |
| 单步执行延迟 | <100ms | <100ms |
| 日志记录延迟 | <10ms | <10ms |
| Vector DB 检索延迟 | <100ms | <100ms |
| LLM 调用延迟 | <3秒 | 1-3秒 |

---

## 故障排除

### 问题 1：LLM API 调用失败

**症状**: 系统提示"未配置 llm_api_key"或 API 调用失败

**解决方案**:
1. 检查 `.env` 文件是否存在
2. 确认 API Key 格式正确
3. 检查网络连接是否正常
4. 验证 API 配额是否充足

### 问题 2：向量数据库加载失败

**症状**: 系统提示"无法加载向量数据库"

**解决方案**:
1. 检查 JSON 文件格式是否正确
2. 确认文件路径和权限
3. 查看日志文件获取详细错误信息
4. 尝试清空数据库重新初始化

### 问题 3：测试运行缓慢

**症状**: 测试执行时间过长

**解决方案**:
1. 减少最大迭代次数
2. 使用更快的 LLM 模型
3. 优化向量嵌入计算
4. 启用 LLM 缓存机制

---

## 相关文档

- [三环系统详解](../architecture/three-loop-system.md) - Inner Loop 在三环中的位置
- [Middle Loop 模块](middle-loop.md) - 后续的分析和学习
- [记忆系统](memory-system.md) - 向量数据库详细说明
- [技能库](skill-library.md) - 技能 API 详细说明
