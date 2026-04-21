# API 参考文档

本文档提供 PROME 系统的完整 API 参考，包括所有公开接口、参数说明和使用示例。

---

## 核心 API

### 配置管理

#### `get_settings()`

获取系统配置实例。

**返回值**: `Settings` - 配置对象

**示例**:

```python
from src.prome.core.config import get_settings

settings = get_settings()
print(settings.llm_model)
print(settings.llm_api_key)
```

---

### 状态管理

#### `State`

系统状态数据结构。

**属性**:

| 属性 | 类型 | 描述 |
|------|------|------|
| `state_id` | UUID | 状态唯一标识 |
| `timestamp` | datetime | 时间戳 |
| `features` | Dict[str, Any] | 状态特征 |
| `raw_context` | str | 原始上下文描述 |
| `metadata` | Optional[Dict] | 额外元数据 |

**示例**:

```python
from src.prome.core.schemas import State
from datetime import datetime
from uuid import uuid4

state = State(
    state_id=uuid4(),
    timestamp=datetime.utcnow(),
    features={"location": "实验室"},
    raw_context="测试状态"
)
```

---

### 动作管理

#### `Action`

动作数据结构。

**属性**:

| 属性 | 类型 | 描述 |
|------|------|------|
| `action_id` | UUID | 动作唯一标识 |
| `skill_name` | str | 技能名称 |
| `parameters` | Dict[str, Any] | 动作参数 |
| `expected_outcome` | str | 预期结果 |
| `reasoning` | Optional[str] | 推理过程 |

**示例**:

```python
from src.prome.core.schemas import Action
from uuid import uuid4

action = Action(
    action_id=uuid4(),
    skill_name="mock_grab",
    parameters={"target": "红色立方体"},
    expected_outcome="成功抓取"
)
```

---

## Inner Loop API

### ReactAgent

ReAct 智能体类。

#### `__init__(vector_db_path, llm_provider, max_iterations)`

初始化智能体。

**参数**:

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `vector_db_path` | str | `"data/vector_db.json"` | 向量数据库路径 |
| `llm_provider` | Optional[LLMProvider] | None | LLM 提供商 |
| `max_iterations` | int | 10 | 最大迭代次数 |

#### `run_inner_loop(initial_state, goal, max_iterations)`

运行 Inner Loop。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `initial_state` | State | 初始状态 |
| `goal` | str | 任务目标 |
| `max_iterations` | Optional[int] | 最大迭代次数 |

**返回值**: `Dict[str, Any]` - 执行结果

**示例**:

```python
from src.prome.loops.langchain_react_agent import ReactAgent

agent = ReactAgent("data/vector_db.json")
result = agent.run_inner_loop(
    initial_state=state,
    goal="抓取红色立方体",
    max_iterations=5
)
```

---

## Middle Loop API

### EnhancedMiddleLoop

增强版 Middle Loop 类。

#### `__init__(vector_db, llm_provider, similarity_threshold)`

初始化 Middle Loop。

**参数**:

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `vector_db` | ChromaVectorDB | - | 向量数据库 |
| `llm_provider` | LLMProvider | - | LLM 提供商 |
| `similarity_threshold` | float | 0.7 | 相似度阈值 |

#### `analyze_failure(error_log)`

分析失败日志。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `error_log` | ExecutionLog | 执行失败日志 |

**返回值**: `Tuple[List[Hypothesis], Dict[str, Any]]` - 假设列表和分析结果

**示例**:

```python
from src.prome.loops.enhanced_middle_loop import EnhancedMiddleLoop

middle_loop = EnhancedMiddleLoop(vector_db, llm_provider)
hypotheses, analysis = middle_loop.analyze_failure(error_log)
```

---

## Outer Loop API

### OuterLoop

Outer Loop 类。

#### `__init__(sandbox, skill_registry, llm_provider, success_threshold, max_sim_trials)`

初始化 Outer Loop。

**参数**:

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `sandbox` | SimulationEnvironment | - | 模拟器环境 |
| `skill_registry` | SkillRegistryImpl | - | 技能注册表 |
| `llm_provider` | LLMProvider | - | LLM 提供商 |
| `success_threshold` | float | 0.7 | 成功阈值 |
| `max_sim_trials` | int | 3 | 最大模拟试验次数 |

#### `validate_hypotheses(hypotheses)`

验证假设列表。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `hypotheses` | List[Hypothesis] | 假设列表 |

**返回值**: `OuterLoopResult` - 验证结果

**示例**:

```python
from src.prome.loops.outer import OuterLoop

outer_loop = OuterLoop(sandbox, skill_registry, llm_provider)
result = outer_loop.validate_hypotheses(hypotheses)
```

---

## 记忆系统 API

### ContextRAM

短期工作记忆类。

#### `__init__(max_size)`

初始化 Context RAM。

**参数**:

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `max_size` | int | 100 | 最大记录数量 |

#### `add_log(log)`

添加执行日志。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `log` | ExecutionLog | 执行日志 |

#### `get_recent_logs(count)`

获取最近的日志。

**参数**:

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `count` | int | 10 | 数量 |

**返回值**: `List[ExecutionLog]` - 日志列表

---

### JSONVectorDB

JSON 向量数据库类。

#### `__init__(db_path)`

初始化向量数据库。

**参数**:

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `db_path` | str | `"data/vector_db.json"` | 数据库路径 |

#### `store(item_id, content, metadata)`

存储向量数据。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `item_id` | str | 数据 ID |
| `content` | str | 文本内容 |
| `metadata` | Optional[Dict] | 元数据 |

#### `retrieve_similar(query, top_k, threshold)`

检索相似数据。

**参数**:

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `query` | str | - | 查询文本 |
| `top_k` | int | 5 | 返回数量 |
| `threshold` | float | 0.0 | 相似度阈值 |

**返回值**: `List[Dict[str, Any]]` - 相似数据列表

---

### KnowledgeGraph

知识图谱类。

#### `__init__(uri, username, password, use_networkx)`

初始化知识图谱。

**参数**:

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `uri` | str | `"bolt://localhost:7687"` | Neo4j URI |
| `username` | str | `"neo4j"` | 用户名 |
| `password` | str | - | 密码 |
| `use_networkx` | bool | False | 是否使用 NetworkX |

#### `add_node(entity_type, properties)`

添加节点。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `entity_type` | str | 实体类型 |
| `properties` | Dict[str, Any] | 属性字典 |

**返回值**: `str` - 节点 ID

#### `add_relation(from_node, to_node, relation_type, properties)`

添加关系。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `from_node` | str | 起始节点 ID |
| `to_node` | str | 目标节点 ID |
| `relation_type` | str | 关系类型 |
| `properties` | Optional[Dict] | 关系属性 |

#### `query(cypher, parameters)`

执行 Cypher 查询。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `cypher` | str | Cypher 查询语句 |
| `parameters` | Optional[Dict] | 查询参数 |

**返回值**: `List[Dict[str, Any]]` - 查询结果

---

## 技能库 API

### SkillRegistryImpl

技能注册表类。

#### `register_skill(skill_name, skill_func, schema)`

注册技能。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `skill_name` | str | 技能名称 |
| `skill_func` | Callable | 技能函数 |
| `schema` | Optional[Dict] | 技能 Schema |

**返回值**: `bool` - 是否成功

#### `execute(skill_name, **kwargs)`

执行技能。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `skill_name` | str | 技能名称 |
| `**kwargs` | Any | 技能参数 |

**返回值**: `Any` - 执行结果

#### `list_skills()`

列出所有技能。

**返回值**: `List[str]` - 技能名称列表

---

## 沙盒环境 API

### SimulationEnvironment

模拟器环境类。

#### `__init__(task_type, config)`

初始化模拟环境。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `task_type` | TaskType | 任务类型 |
| `config` | Optional[Dict] | 环境配置 |

#### `reset()`

重置环境。

**返回值**: `State` - 初始状态

#### `step(action)`

执行动作。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `action` | Action | 动作对象 |

**返回值**: `Tuple[State, float, bool, Dict]` - 新状态、奖励、是否结束、额外信息

---

## 强化学习 API

### RLAgent

强化学习智能体类。

#### `__init__(action_space, strategy, learning_rate, gamma)`

初始化智能体。

**参数**:

| 参数 | 类型 | 默认值 | 描述 |
|------|------|--------|------|
| `action_space` | List[str] | - | 动作空间 |
| `strategy` | ActionStrategy | - | 动作选择策略 |
| `learning_rate` | float | 0.001 | 学习率 |
| `gamma` | float | 0.99 | 折扣因子 |

#### `select_action(state)`

选择动作。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `state` | State | 当前状态 |

**返回值**: `str` - 选择的动作

#### `train(env, num_episodes)`

训练智能体。

**参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `env` | SimulationEnvironment | 模拟环境 |
| `num_episodes` | int | 训练回合数 |

**返回值**: `TrainingResult` - 训练结果

---

## 异常类

### LLMException

LLM 相关异常。

### VectorDBException

向量数据库异常。

### SkillException

技能执行异常。

### ConfigurationError

配置错误异常。

---

## 相关文档

- [扩展指南](extension-guide.md) - 如何扩展系统
- [测试指南](testing-guide.md) - 测试方法说明
- [架构概述](../architecture/overview.md) - 系统架构
