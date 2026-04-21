# PROME 六模块协作机制分析

## 一、架构概览

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           MetaController                                 │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                      UnifiedEventBus (事件总线)                   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐               │
│  │ 感知管道  │  │ 三脑架构  │  │世界状态图│  │ 记忆系统 │               │
│  │Perception│  │  Brain   │  │  Graph   │  │ Memory   │               │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘               │
│       │             │             │             │                      │
│       └─────────────┴─────────────┴─────────────┘                      │
│                          │                                              │
│  ┌───────────────────────┴───────────────────────┐                     │
│  │              三层循环 (Three Loops)             │                     │
│  │  ┌─────────┐  ┌─────────┐  ┌─────────┐       │                     │
│  │  │  Inner  │→ │ Middle  │→ │  Outer  │       │                     │
│  │  │  Loop   │  │  Loop   │  │  Loop   │       │                     │
│  │  └─────────┘  └─────────┘  └─────────┘       │                     │
│  └───────────────────────────────────────────────┘                     │
│                          │                                              │
│  ┌───────────────────────┴───────────────────────┐                     │
│  │              四级蒸馏 (Distillation)            │                     │
│  │  L0(原始日志) → L1(房间知识) → L2(会话知识) → L3(原则) │               │
│  └───────────────────────────────────────────────┘                     │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 二、六大模块详解

### 2.1 感知管道 (PerceptionPipeline)

**文件**: `src/prome/perception/pipeline.py`

**功能**: 截屏、目标检测、OCR识别

**核心流程**:
```python
class PerceptionPipeline:
    async def process(self, image: np.ndarray) -> PerceptionResult:
        # 1. 图像预处理
        # 2. YOLO目标检测 (检测UI元素)
        # 3. PaddleOCR文字识别
        # 4. Simhash状态指纹生成
        return PerceptionResult(elements, text, state_id)
```

**在网页学习中的作用**:
- 截取浏览器屏幕
- 识别搜索框、按钮、链接等UI元素
- OCR识别网页文字内容
- 生成状态ID用于去重

---

### 2.2 三脑架构 (Three Brains)

**文件**: 
- `src/prome/brains/archivist.py` - 记录者
- `src/prome/brains/planner.py` - 规划者
- `src/prome/brains/actor.py` - 执行者

**协作流程**:
```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Archivist  │────→│   Planner   │────→│    Actor    │
│  (记录状态)  │     │ (选择动作)   │     │ (执行动作)  │
└─────────────┘     └─────────────┘     └─────────────┘
      ↑                   │                   │
      │                   ↓                   ↓
      └─────────── 世界状态图 ─────────── 执行结果
```

**Archivist (记录者)**:
```python
class Archivist:
    async def observe(self, state: State, result: Dict) -> None:
        # 记录当前状态和执行结果
        # 保存到SQLite
        # 触发事件: STATE_EXPLORED_ROOM
```

**Planner (规划者)**:
```python
class Planner:
    def select_action(self, state: State, available_actions: List) -> Action:
        # UCB算法选择最优动作
        # 平衡探索与利用
        return best_action
```

**Actor (执行者)**:
```python
class Actor:
    async def execute(self, action: Action) -> Dict:
        # 执行点击、输入、滚动等操作
        # 调用pyautogui控制鼠标键盘
        return execution_result
```

---

### 2.3 世界状态图 (WorldStateGraph)

**文件**: `src/prome/world_state/sqlite_store.py`

**功能**: 存储状态节点和动作边

**数据结构**:
```
State (节点):
  - state_id: Simhash指纹
  - features: 结构化特征
  - raw_context: 原始上下文

Edge (边):
  - action: 执行的动作
  - visits: 访问次数
  - avg_reward: 平均奖励
```

**在网页学习中的作用**:
- 记录每个网页状态
- 记录页面跳转关系
- Simhash去重避免重复访问

---

### 2.4 记忆系统 (MemoryManager)

**文件**: `src/prome/memory/manager.py`

**组件**:
- **ContextRAM**: 短期记忆 (当前会话)
- **ChromaDB**: 向量存储 (长期记忆)
- **GraphDB**: 知识图谱 (关系存储)

**核心功能**:
```python
class MemoryManagerImpl:
    async def store_knowledge(self, knowledge: Dict, level: str):
        # 按知识层级存储
        # L0: SQLite日志
        # L1-L3: ChromaDB向量
        
    async def retrieve_similar(self, query: str) -> List:
        # 向量相似度检索
        # 返回相关历史经验
```

---

### 2.5 三层循环 (Three Loops)

**文件**: `src/prome/loops/orchestrator.py`

**循环层次**:

```
┌─────────────────────────────────────────────────────────────┐
│                    Outer Loop (外层循环)                      │
│  职责: 学习新技能，生成假设，验证假设                           │
│  触发条件: Middle Loop多次失败                                │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                 Middle Loop (中层循环)                  │  │
│  │  职责: 分析失败原因，调整策略                            │  │
│  │  触发条件: Inner Loop失败                               │  │
│  │  ┌─────────────────────────────────────────────────┐  │  │
│  │  │              Inner Loop (内层循环)                │  │  │
│  │  │  职责: 执行具体动作，与环境交互                     │  │  │
│  │  │  频率: 高频执行 (每秒多次)                         │  │  │
│  │  └─────────────────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

**Inner Loop**:
```python
async def _run_inner_loop(self, state, goal, task_type):
    env = SimulationEnvironment(task_type)
    for step in range(max_iterations):
        # 1. 获取当前状态
        state = env.get_state()
        
        # 2. 选择动作
        action = planner.select_action(state)
        
        # 3. 执行动作
        result = actor.execute(action)
        
        # 4. 记录日志
        archivist.observe(state, result)
        
        # 5. 检查完成
        if env.done:
            break
```

**Middle Loop**:
```python
async def _run_middle_loop(self, failed_logs):
    # 分析失败日志
    # 生成假设
    # 调整策略
    return hypothesis
```

**Outer Loop**:
```python
async def _run_outer_loop(self, hypothesis):
    # 在沙盒中验证假设
    # 学习新技能
    # 触发技能蒸馏
    return new_skill
```

---

### 2.6 四级蒸馏 (Distillation)

**文件**: `src/prome/distillation/engine.py`

**知识层级**:

```
L0 (原始日志)
  │  触发: STATE_EXPLORED_ROOM
  │  内容: 每次浏览动作的详细记录
  │  存储: SQLite
  ↓
L1 (房间知识)
  │  触发: STATE_EXPLORED_100
  │  内容: 某类网站的结构特点
  │  存储: ChromaDB
  ↓
L2 (会话知识)
  │  触发: GAME_SESSION_END
  │  内容: 本次学习杀戮尖塔2教程的经验
  │  存储: ChromaDB
  ↓
L3 (跨游戏原则)
  │  触发: 多次L2蒸馏后
  │  内容: 通用的"如何搜索游戏教程"策略
  │  存储: ChromaDB
```

**蒸馏流程**:
```python
class DistillationEngine:
    async def on_room(self, data):
        # L0 → L1 蒸馏
        result = await self.l0_l1.distill(state_id, env, app_name)
        
    async def on_session(self, data):
        # L1 → L2 蒸馏
        result = await self.l1_l2.distill(session_id)
        
        # L2 → L3 蒸馏
        result = await self.l2_l3.distill()
```

---

## 三、事件驱动协作

### 3.1 UnifiedEventBus

**文件**: `src/prome/core/event_bus.py`

**事件类型**:
```python
class EventType(str, Enum):
    STATE_EXPLORED_ROOM = "state.explored_room"  # 探索了一个房间
    STATE_EXPLORED_100 = "state.explored_100"    # 探索了100个状态
    GAME_SESSION_END = "game.session_end"        # 游戏会话结束
    SKILL_LEARNED = "skill.learned"              # 学习了新技能
    HYPOTHESIS_GENERATED = "hypothesis.generated" # 生成了假设
    HYPOTHESIS_VALIDATED = "hypothesis.validated" # 验证了假设
    LOOP_CYCLE_COMPLETED = "loop.cycle_completed" # 循环周期完成
    ERROR_OCCURRED = "error.occurred"            # 发生错误
```

### 3.2 事件订阅关系

```
事件                          订阅者                    触发动作
─────────────────────────────────────────────────────────────────
STATE_EXPLORED_ROOM    →    DistillationEngine    →    L0→L1蒸馏
STATE_EXPLORED_100     →    DistillationEngine    →    L0→L1蒸馏
GAME_SESSION_END       →    DistillationEngine    →    L1→L2, L2→L3蒸馏
SKILL_LEARNED          →    SkillRegistry         →    注册新技能
HYPOTHESIS_VALIDATED   →    OuterLoop             →    学习新技能
```

---

## 四、网页学习任务协作流程

### 4.1 完整协作流程

```
用户运行: python scripts/run_web_learning_real.py
    │
    ↓
[1] MetaController.start()
    │
    ├─→ 初始化 SQLiteStore (世界状态图存储)
    ├─→ 初始化 ChromaDB (记忆系统)
    ├─→ 初始化 PerceptionPipeline (感知管道)
    ├─→ 初始化 Archivist/Planner/Actor (三脑架构)
    ├─→ 初始化 DistillationEngine (四级蒸馏)
    └─→ 启动 UnifiedEventBus (事件总线)
    │
    ↓
[2] ThreeLoopOrchestrator.run_task()
    │
    ├─→ [Outer Loop] 创建学习目标
    │   │
    │   ↓
    ├─→ [Middle Loop] 规划搜索策略
    │   │
    │   ↓
    ├─→ [Inner Loop] 执行浏览器操作
    │   │
    │   ├─→ PerceptionPipeline.process()
    │   │       └─→ 截屏 + YOLO检测 + OCR识别
    │   │
    │   ├─→ Archivist.observe()
    │   │       └─→ 记录状态 → SQLite
    │   │       └─→ 触发事件: STATE_EXPLORED_ROOM
    │   │
    │   ├─→ Planner.select_action()
    │   │       └─→ UCB选择最优动作
    │   │
    │   ├─→ Actor.execute()
    │   │       └─→ pyautogui执行点击/输入
    │   │
    │   └─→ 循环直到完成或失败
    │
    ↓
[3] DistillationEngine 处理事件
    │
    ├─→ on_room() → L0→L1蒸馏
    │       └─→ 提取网站结构知识
    │
    ├─→ on_session() → L1→L2蒸馏
    │       └─→ 总结本次学习经验
    │
    └─→ L2→L3蒸馏
            └─→ 提炼通用搜索策略
    │
    ↓
[4] MetaController.stop()
    │
    └─→ 触发事件: GAME_SESSION_END
    └─→ 保存所有数据
```

### 4.2 数据流向

```
浏览器屏幕
    │
    ↓ PerceptionPipeline
图像 → YOLO检测 → UI元素坐标
图像 → OCR识别 → 文字内容
图像 → Simhash → 状态ID
    │
    ↓ Archivist
State → SQLite (世界状态图)
    │
    ↓ Planner
State + UCB → Action
    │
    ↓ Actor
Action → pyautogui → 鼠标/键盘操作
    │
    ↓ ExecutionLog
日志 → SQLite (L0存储)
    │
    ↓ DistillationEngine
L0 → L1 → L2 → L3 (知识提炼)
    │
    ↓ ChromaDB
向量存储 (长期记忆)
```

---

## 五、关键代码路径

### 5.1 模块初始化

```python
# src/prome/meta/controller.py:L250-L284
async def start(self) -> None:
    # 1. 存储层初始化
    await self.store.initialize()
    await self.graph.initialize()
    
    # 2. LLM初始化
    self._llm_provider = LLMProvider()
    self._llm_client = LLMClient(self._llm_provider)
    
    # 3. 三脑架构初始化
    self.archivist = Archivist(self.store, self._llm_client)
    self.planner = Planner(self.graph)
    self.actor = Actor(MouseAutomation())
    
    # 4. 感知管道预热
    await self.perception.warmup()
    
    # 5. 蒸馏引擎初始化
    self._distillation_engine = DistillationEngine(
        bus=self._event_bus,
        store=self.store,
        chroma=self.chroma,
        graph=self.graph,
        llm=llm_adapter
    )
    
    # 6. 启动会话
    await self._session_manager.start_session(app_name)
```

### 5.2 事件触发

```python
# Archivist 触发事件
self._event_bus.publish_nowait(
    EventType.STATE_EXPLORED_ROOM,
    {"state_id": state.state_id, "env": env}
)

# SessionManager 触发事件
self._bus.publish_nowait(
    EventType.GAME_SESSION_END,
    {"session_id": self._session_id, "duration": duration}
)
```

### 5.3 蒸馏处理

```python
# DistillationEngine 事件处理
async def on_room(self, data: Dict[str, Any]) -> None:
    # L0 → L1 蒸馏
    result = await self.l0_l1.distill(state_id, env, app_name)
    
async def on_session(self, data: Dict[str, Any]) -> None:
    # L1 → L2 蒸馏
    result = await self.l1_l2.distill(session_id)
    # L2 → L3 蒸馏
    result = await self.l2_l3.distill()
```

---

## 六、总结

### 六模块协作关系

| 模块 | 输入 | 输出 | 协作对象 |
|------|------|------|----------|
| 感知管道 | 屏幕图像 | UI元素+文字+状态ID | Archivist, Planner |
| 三脑架构 | 状态+目标 | 动作+执行结果 | 所有模块 |
| 世界状态图 | 状态+动作 | 存储的状态图 | Planner, Distillation |
| 记忆系统 | 知识+查询 | 相似案例 | Planner, Distillation |
| 三层循环 | 目标 | 学习结果 | 所有模块 |
| 四级蒸馏 | 事件 | 提炼的知识 | Memory, EventBus |

### 事件驱动协作

```
Inner Loop执行 → Archivist记录 → 触发事件
                                      ↓
                              DistillationEngine
                                      ↓
                              知识蒸馏 → 存储到Memory
```

这种设计实现了：
1. **松耦合**: 模块通过事件通信，互不直接依赖
2. **可扩展**: 新模块只需订阅相关事件
3. **可观测**: 事件历史记录了完整执行轨迹
4. **自适应**: 蒸馏系统持续提炼知识
