# PROME 架构详解

## 系统架构图

```mermaid
graph TD
    subgraph 感知层
        A[ScreenCapture] --> B[YOLODetector]
        B --> C[PaddleOCR]
        C --> D[ElementExtractor]
        D --> E[StateBuilder]
    end
    
    subgraph 世界状态
        F[SQLiteStore] --> G[GraphManager]
        G --> H[WorldStateGraph]
    end
    
    subgraph 三脑架构
        I[Archivist] --> J[Planner]
        J --> K[Actor]
    end
    
    subgraph 蒸馏系统
        L[L0L1] --> M[L1L2]
        M --> N[L2L3]
    end
    
    subgraph 记忆系统
        O[ContextRAM]
        P[VectorDB]
        Q[GraphDB]
    end
    
    E --> H
    H --> I
    K --> I
    I --> L
```

## 核心模块

### 1. World State Graph (世界状态图)

世界状态图是PROME的核心数据结构，用于存储和管理Agent感知到的所有状态。

#### 导出的类

| 类名 | 模块 | 说明 |
|------|------|------|
| `Element` | state_node | UI元素模型 |
| `StateNode` | state_node | 状态节点 |
| `ElementType` | state_node | 元素类型枚举 |
| `Affordance` | state_node | 可操作性枚举 |
| `ActionEdge` | action_edge | 动作边 |
| `SQLiteStore` | sqlite_store | SQLite存储 |
| `GraphManager` | graph_manager | 图管理器 |

#### Simhash语义去重

```python
HAMMING_THRESHOLD = 3  # 汉明距离阈值

def compute_state_id(elements: List[Element], env: List[str]) -> str:
    """计算状态ID，使用simhash进行语义去重"""
    keys = sorted([f"{e.type.value}:{e.name}" for e in elements])
    content = "|".join(keys + sorted(env))
    h = Simhash(content).value
    return f"{h & 0xffffffffffffffff:016x}"

def is_same_state(id_a: str, id_b: str, threshold: int = HAMMING_THRESHOLD) -> bool:
    """判断两个状态是否相同（基于汉明距离）"""
    return hamming_distance(id_a, id_b) <= threshold
```

### 2. 三脑架构

三脑架构将Agent的认知过程分为三个独立的组件：

```mermaid
graph LR
    A[Archivist<br/>记录者] --> B[Planner<br/>规划者]
    B --> C[Actor<br/>执行者]
    C --> A
```

#### Archivist (记录者)

负责观察和记录事实，生成L0日志。

| 字段 | 类型 | 说明 |
|------|------|------|
| `store` | StoreProtocol | 存储接口 |
| `llm` | LLMProtocol | LLM接口 |

**核心方法**:
- `observe(state, action_result) -> str`: 记录观察结果，返回日志ID

#### Planner (规划者)

负责决策和选择动作，使用UCB算法进行探索-利用平衡。

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `store` | StoreProtocol | - | 存储接口 |
| `ucb_c` | float | 1.414 | UCB探索参数 |

**核心方法**:
- `select(graph, state_id) -> ActionEdgeProtocol`: 选择最优动作边

#### Actor (执行者)

负责执行动作，支持重试机制。

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `mouse` | MouseProtocol | - | 鼠标自动化接口 |
| `MAX_RETRY` | int | 3 | 最大重试次数 |
| `DELAY` | float | 0.5 | 重试延迟(秒) |

**核心方法**:
- `execute(edge) -> ActionResult`: 执行动作并返回结果

### 3. 四级蒸馏系统

知识从原始日志逐级提炼，形成可复用的知识库。

```mermaid
graph LR
    L0[L0<br/>原始日志] --> L1[L1<br/>房间知识]
    L1 --> L2[L2<br/>会话知识]
    L2 --> L3[L3<br/>跨游戏原则]
```

| 级别 | 说明 | 触发条件 |
|------|------|----------|
| L0 | 原始执行日志 | 每次动作执行后 |
| L1 | 房间/场景知识 | 探索100个状态后 |
| L2 | 会话知识 | 游戏会话结束时 |
| L3 | 跨游戏原则 | 完成5+游戏后 |

#### L0→L1 蒸馏

```python
class L0L1:
    async def distill(self, sid: str, env: List[str]) -> Optional[str]:
        """将L0日志提炼为L1房间知识"""
        # 从store获取L0日志
        logs = await self.s.get_logs(sid, "L0")
        # 使用LLM提炼
        prompt = f"提炼房间:\n{logs}"
        resp = await self.l.chat(prompt, temperature=0.0)
        # 存储到向量数据库
        await self.c.add("l1_room", facts, meta, doc_id)
```

### 4. 三层循环系统

```mermaid
graph TD
    subgraph Inner Loop
        A[感知] --> B[推理]
        B --> C[行动]
        C --> D[日志]
    end
    
    subgraph Middle Loop
        E[失败分析] --> F[假设生成]
    end
    
    subgraph Outer Loop
        G[假设验证] --> H[模拟器试错]
        H --> I[技能生成]
        I --> J[安全评估]
        J --> K[技能注册]
    end
    
    D -->|失败| E
    F --> G
```

#### Inner Loop (内层循环)

执行单个迭代：感知 → 推理 → 行动 → 日志

```python
class InnerLoop:
    def step(self, current_state: State, goal: str) -> Optional[State]:
        """执行单步迭代"""
        # 1. 召回认知记忆
        context = self.memory.retrieve_context(current_state)
        # 2. 动态规划与推理 (ReAct)
        llm_response = self.llm_client.generate(react_prompt)
        # 3. 调用API执行
        actual_feedback = self.skills.execute_skill(action)
        # 4. 生成并存储执行日志
        self.memory.store_log(execution_log)
```

#### Middle Loop (中层循环)

失败分析和假设生成

```python
class MiddleLoop:
    def run(self, execution_log: ExecutionLog) -> List[Hypothesis]:
        """分析失败并生成假设"""
        # 1. 检索相似失败日志
        similar_logs = self.memory_manager.retrieve_execution_logs(query)
        # 2. 分析失败原因
        analysis = self.llm_provider.generate(prompt)
        # 3. 生成假设
        hypotheses = self._parse_hypotheses(analysis)
        return hypotheses
```

#### Outer Loop (外层循环)

假设验证和技能蒸馏

```python
class EnhancedOuterLoop:
    def run(self, hypotheses: List[Hypothesis]) -> OuterLoopResult:
        """运行完整Outer Loop流程"""
        for hypothesis in hypotheses:
            # 1. 模拟器验证
            sim_success = self._validate_in_simulator(hypothesis)
            # 2. 技能代码生成
            skill_name, skill_code = self.self_writer.generate_skill(hypothesis)
            # 3. 技能评估
            eval_result = self._evaluate_skill_code(skill_name, skill_code)
            # 4. 注册技能
            if self.evaluator.should_register(eval_result):
                self._register_validated_skill(skill_name, skill_code)
```

### 5. 感知管道

```mermaid
graph LR
    A[ScreenCapture] --> B[YOLODetector]
    B --> C[PaddleOCR]
    C --> D[ElementExtractor]
    D --> E[StateBuilder]
```

| 组件 | 说明 |
|------|------|
| ScreenCapture | 屏幕截图 |
| YOLODetector | YOLO目标检测 |
| PaddleOCREngine | OCR文字识别 |
| ElementExtractor | 元素提取 |
| FallbackProcessor | 降级处理 |

### 6. 记忆系统

三层记忆架构：

| 层级 | 组件 | 说明 |
|------|------|------|
| 短期记忆 | ContextRAM | 上下文RAM，快速访问 |
| 向量记忆 | VectorDB/ChromaVectorDB | 语义相似度检索 |
| 图谱记忆 | GraphDB/Neo4j | 实体关系追踪 |

## 数据模型

### Action (动作)

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | Literal["click", "type", "scroll", "wait"] | 动作类型 |
| `x` | Optional[int] | X坐标 |
| `y` | Optional[int] | Y坐标 |
| `text` | Optional[str] | 输入文本 |

### ActionResult (动作结果)

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `success` | bool | - | 是否成功 |
| `message` | str | - | 结果消息 |
| `before_state_id` | str | - | 执行前状态ID |
| `after_state_id` | Optional[str] | None | 执行后状态ID |
| `execution_time_ms` | float | - | 执行时间(毫秒) |
| `retry_count` | int | 0 | 重试次数 |

### StateNode (状态节点)

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `state_id` | str | - | 状态ID (16位hex) |
| `elements` | List[Element] | - | 元素列表 |
| `env` | List[str] | - | 环境标签 |
| `explored_ratio` | float | 0.0 | 探索比例 |
| `source_logs` | List[str] | [] | 来源日志 |
| `first_seen` | datetime | now | 首次发现时间 |
| `last_seen` | datetime | now | 最后发现时间 |

### ActionEdge (动作边)

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `edge_id` | str | uuid | 边ID |
| `from_state_id` | str | - | 起始状态ID |
| `to_state_id` | Optional[str] | None | 目标状态ID |
| `action` | Dict | - | 动作配置 |
| `aqs` | float | 0.0 | 动作质量分数 |
| `risk_score` | float | 0.0 | 风险分数 |
| `info_gain` | float | 0.0 | 信息增益 |
| `execution_time` | float | 1.0 | 执行时间 |
| `visits` | int | 0 | 访问次数 |
| `avg_reward` | float | 0.0 | 平均奖励 |

## 初始化顺序

```mermaid
sequenceDiagram
    participant MC as MetaController
    participant SS as SQLiteStore
    participant GM as GraphManager
    participant CV as ChromaVectorDB
    participant AR as Archivist
    participant PL as Planner
    participant AC as Actor
    participant PP as PerceptionPipeline
    
    MC->>SS: initialize()
    MC->>GM: initialize()
    MC->>CV: initialize()
    MC->>AR: new(store, llm)
    MC->>PL: new(graph)
    MC->>AC: new(mouse)
    MC->>PP: warmup()
    MC->>MC: start loop
```

## 配置项

### MetaConfig

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `db_path` | str | "data/world_state.db" | SQLite数据库路径 |
| `chroma_path` | str | "data/chroma_db" | ChromaDB路径 |
| `env` | list[str] | ["default"] | 环境标签 |
| `max_loop_hz` | float | 10.0 | 最大循环频率 |
| `llm_timeout` | float | 10.0 | LLM超时(秒) |

### Settings (完整配置)

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `llm_api_key` | str | - | LLM API密钥 |
| `llm_model` | str | "glm-4.7-flash" | 文本模型 |
| `llm_vision_model` | str | "glm-4v-flash" | 视觉模型 |
| `llm_max_tokens` | int | 4096 | 最大token数 |
| `llm_temperature` | float | 0.7 | 温度参数 |
| `chroma_persist_directory` | str | "data/chroma_db" | ChromaDB目录 |
| `log_level` | str | "INFO" | 日志级别 |
