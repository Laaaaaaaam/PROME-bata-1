# PROME 架构报告

> **文档版本**: 1.0.0
> **生成日期**: 2026-04-17
> **验证状态**: 已通过 60 项逐条验证（42 项确认，9 项部分确认，9 项不成立）
> **模块化状态**: 支持独立更新各章节

---

## 目录

- [第一章：架构概述](#第一章架构概述)
- [第二章：项目结构](#第二章项目结构)
- [第三章：核心组件设计](#第三章核心组件设计)
- [第四章：模块间协作机制](#第四章模块间协作机制)
- [第五章：数据流与接口定义](#第五章数据流与接口定义)
- [第六章：技术选型说明](#第六章技术选型说明)
- [第七章：性能指标](#第七章性能指标)
- [第八章：验证报告与测试方案](#第八章验证报告与测试方案)
- [附录A：Protocol 接口定义](#附录aprotocol-接口定义)
- [附录B：数据模型定义](#附录b数据模型定义)

---

## 第一章：架构概述

### 1.1 系统定位

PROME（PROME MEta-controller）是一个基于 Python 3.9+ 开发的智能体系统，旨在实现**用户下达任务后，系统自主完成感知-决策-执行-学习的完整闭环**。

核心能力包括：
- 屏幕感知与理解（YOLO + OCR）
- 三层循环学习架构（Inner/Middle/Outer Loop）
- 四级知识蒸馏（L0 原始经验 → L3 跨游戏原则）
- 技能自注册与持续优化

### 1.2 核心设计原则

| 设计原则 | 说明 | 实际实现 |
|---------|------|---------|
| 协议驱动 | 上层依赖抽象 Protocol 而非具体实现 | `core/protocols.py` 定义 8 个 runtime_checkable Protocol |
| 事件驱动 | 模块间通过 UnifiedEventBus 异步通信 | 全局单例，发布/订阅模式 |
| 三环学习 | Inner Loop 执行 → Middle Loop 分析 → Outer Loop 验证 | `loops/orchestrator.py` 统一编排 |
| 统一引擎 | 提供 UnifiedExecutionEngine 整合感知-决策-执行 | `core/unified_engine.py` |
| 依赖注入 | 核心模块通过构造函数注入依赖 | Actor/Memory/SkillExecutor 均支持注入 |

### 1.3 技术架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                        Agent App 入口层                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐│
│  │ CLI 模式     │  │ GUI 模式     │  │ 直接任务模式              ││
│  │ run_cli()   │  │ run_gui()   │  │ TaskParser → WorkflowEngine││
│  └──────────────┘  └──────────────┘  └──────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Meta 控制器层                              │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │                    MetaController                            ││
│  │  - StorageManager（SQLiteStore + GraphManager）             ││
│  │  - ExecutionManager（Planner + Actor + Archivist）           ││
│  │  - LearningManager（DistillationEngine）                     ││
│  │  - PerceptionPipeline（YOLO + OCR）                          ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      UnifiedEventBus                            │
│                 全局单例，异步发布/订阅事件总线                    │
└─────────────────────────────────────────────────────────────────┘
                                │
            ┌───────────────────┼───────────────────┐
            ▼                   ▼                   ▼
┌───────────────────┐ ┌───────────────────┐ ┌───────────────────┐
│   三环循环层       │ │   统一引擎层       │ │   技能系统层       │
│ ┌───────────────┐ │ │ ┌───────────────┐ │ │ ┌───────────────┐ │
│ │Orchestrator  │ │ │ │UnifiedEngine │ │ │ │ SkillRegistry │ │
│ │ Inner Loop   │ │ │ │perceive()    │ │ │ │ SkillTrainer  │ │
│ │ Middle Loop  │ │ │ │decide()      │ │ │ │ SkillSelfWriter│ │
│ │ Outer Loop   │ │ │ │execute()     │ │ │ │ SkillEvaluator│ │
│ └───────────────┘ │ └───────────────┘ │ └───────────────┘ │
└───────────────────┘ └───────────────────┘ └───────────────────┘
            │                   │                   │
            └───────────────────┼───────────────────┘
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                       记忆系统层                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────────┐│
│  │ ContextRAM  │  │  VectorDB   │  │         GraphDB             ││
│  │ (短期记忆)   │  │ (语义记忆)   │  │         (关系记忆)          ││
│  └─────────────┘  └─────────────┘  └─────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      蒸馏引擎层                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────────┐│
│  │  L0→L1     │  │  L1→L2     │  │         L2→L3              ││
│  │ 经验→场景   │  │ 场景→策略   │  │       策略→原则             ││
│  └─────────────┘  └─────────────┘  └─────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

### 1.4 模块依赖层级

| 层级 | 模块 | 依赖关系 |
|------|------|---------|
| L0 | foundation, world_state, rl, tasks | 无跨模块依赖 |
| L1 | interfaces, perception, sandbox, llm | 仅依赖 L0 |
| L2 | brains, database, memory, admin | 依赖 L0-L1 |
| L3 | skills, distillation, core(部分), browser | 依赖 L0-L2 |
| L4 | loops, core(完整), agent_app | 依赖 L0-L3 |
| L5 | meta, adapter | 顶层集成 |

### 1.5 已知架构差异（验证报告 #不成立 项）

以下声明与实际实现存在差异，报告编写时已标注：

| # | 原声明 | 实际情况 | 影响范围 |
|---|--------|---------|---------|
| 1 | UnifiedExecutionEngine 调用 `execute_step()` | 实际调用 `execute()` | 统一引擎测试 |
| 2 | Archivist 调用 `MemoryManagerImpl.store_log()` | 使用独立的 `StoreProtocol.save_log()` | 记忆系统集成 |
| 3 | SkillEvaluator 调用 `retrieve_context()` | 无 memory 引用，不与记忆系统交互 | 技能评估 |
| 4 | Distillation 调用 MemoryManagerImpl | 直接操作底层 store/chroma/graph | 蒸馏引擎 |
| 5 | SkillTrainer 调用 SkillSecurityChecker | 类不存在，使用内联正则 | 技能安全 |
| 6 | SkillTrainer 调用 SkillCompiler | 类不存在，使用内联 `ast.parse()` | 技能编译 |
| 7 | Agent App 使用 UnifiedExecutionEngine | 使用 WorkflowEngine | 入口层 |
| 8 | Agent App 调用 MetaController.start() | `__main__.py` 中无任何引用 | 入口层 |

---

## 第二章：项目结构

### 2.1 代码目录组织

```
E:\PROME\
├── src/prome/                    # 主程序包
│   ├── foundation/                # 共享数据模型（State, Action, ExecutionLog, Hypothesis）
│   ├── interfaces/                # 抽象接口定义（MemoryManager, Skill, SimulationSandbox ABC）
│   ├── world_state/               # 世界状态图（SQLite + SimHash + 图遍历）
│   ├── core/                      # 核心基础设施
│   │   ├── protocols.py           # 8 个 runtime_checkable Protocol
│   │   ├── event_bus.py           # UnifiedEventBus 全局单例
│   │   ├── unified_engine.py       # UnifiedExecutionEngine
│   │   ├── unified_memory.py       # UnifiedMemorySystem
│   │   ├── unified_executor.py     # UnifiedSkillExecutor
│   │   ├── unified_perception.py   # UnifiedPerceptionSystem
│   │   ├── unified_config.py       # UnifiedConfig 热更新
│   │   ├── strategies/             # DecisionStrategy, GoalChecker, StateManager
│   │   └── ...
│   ├── llm/                       # LLM 调用接口（文本/视觉/思考/代码）
│   ├── memory/                     # 三层记忆系统
│   │   ├── context_ram.py          # ContextRAM 短期记忆
│   │   ├── vector_db.py            # VectorDB 语义记忆
│   │   └── graph_db.py             # GraphDB 关系记忆
│   ├── skills/                     # 技能系统
│   │   ├── registry.py             # SkillRegistryImpl
│   │   ├── trainer.py              # SkillTrainer
│   │   ├── self_writer.py          # SkillSelfWriter（LLM 生成技能代码）
│   │   ├── evaluator.py            # SkillEvaluator
│   │   └── version.py              # VersionManager
│   ├── perception/                 # 屏幕感知管线
│   │   ├── pipeline.py             # PerceptionPipeline
│   │   ├── detector.py             # YOLO 检测
│   │   ├── ocr.py                  # PaddleOCR 识别
│   │   └── state_builder.py        # 状态 ID 计算
│   ├── sandbox/                    # 沙盒模拟环境
│   ├── brains/                     # 三脑架构
│   │   ├── actor.py                # Actor 执行器
│   │   ├── planner.py              # Planner 规划器（UCB + AQS）
│   │   └── archivist.py            # Archivist 归档器
│   ├── loops/                      # 三层循环
│   │   ├── orchestrator.py         # ThreeLoopOrchestrator
│   │   ├── inner.py                # Inner Loop
│   │   ├── enhanced_middle_loop.py # Enhanced Middle Loop
│   │   └── outer.py                # Outer Loop
│   ├── distillation/               # 知识蒸馏引擎
│   │   ├── engine.py               # DistillationEngine
│   │   ├── l0_to_l1.py             # L0→L1 蒸馏器
│   │   ├── l1_to_l2.py             # L1→L2 蒸馏器
│   │   ├── l2_to_l3.py             # L2→L3 蒸馏器
│   │   └── heartbeat.py            # DistillationHeartbeat
│   ├── rl/                         # 强化学习（独立模块）
│   ├── browser/                    # 浏览器自动化学习
│   ├── meta/                       # 元控制器
│   │   └── controller.py           # MetaController
│   ├── agent_app/                  # 应用入口
│   │   ├── __main__.py             # CLI/GUI 入口
│   │   ├── cli/                    # CLI 模式
│   │   ├── gui/                    # GUI 模式
│   │   └── core/                   # WorkflowEngine
│   ├── admin/                      # Web 管理后台（FastAPI）
│   └── database/                   # 数据库连接池
│
├── prome_claw/                     # 独立工具包（下载、监控、解析）
├── prome-claw/                     # 另一个独立工具包
├── tests/                          # 测试代码
├── docs/                           # 文档
├── scripts/                         # 脚本
└── pyproject.toml                   # Poetry 依赖配置
```

### 2.2 核心模块职责矩阵

| 模块 | 职责 | 核心类/方法 | 外部依赖 |
|------|------|-----------|---------|
| **meta.controller** | 模块生命周期管理、主循环协调 | `MetaController.start()`, `_loop()` | StorageManager, ExecutionManager, LearningManager |
| **core.unified_engine** | 感知-决策-执行循环 | `UnifiedExecutionEngine.run()` | UnifiedPerception, UnifiedMemory, UnifiedSkillExecutor |
| **loops.orchestrator** | 三环流程编排 | `run_task()`, `_run_one_cycle()` | UnifiedMemory, UnifiedSkillExecutor, EventBus |
| **core.event_bus** | 全局事件总线 | `publish()`, `subscribe()` | 无 |
| **memory.manager** | 三层记忆管理 | `store_log()`, `retrieve_context()` | ContextRAM, VectorDB, GraphDB |
| **distillation.engine** | 知识蒸馏 | `on_room()`, `on_session()` | L0L1, L1L2, L2L3 蒸馏器 |
| **skills.registry** | 技能注册表 | `register_skill()`, `execute_skill()` | 无 |
| **brains.planner** | 动作规划 | `select()` | GraphManager |
| **brains.actor** | 动作执行 | `execute()` | MouseProtocol |
| **perception.pipeline** | 屏幕感知 | `process()` | YOLO, OCR |

---

## 第三章：核心组件设计

### 3.1 三脑架构（Brains）

**文件位置**: `src/prome/brains/`

#### 3.1.1 Planner（规划器）

**源码**: [planner.py](file:///E:/PROME/src/prome/brains/planner.py)

```python
class Planner:
    def select(self, graph: WorldStateGraph, state_id: str) -> Any:
        # 使用 UCB + AQS 算法从 WorldState 图中选取最优边
```

**验证状态**: ✅ 已确认
- `controller.py:333` 调用 `planner.select()` 选择边
- `planner.py:183` 使用 UCB + AQS 算法

#### 3.1.2 Actor（执行器）

**源码**: [actor.py](file:///E:/PROME/src/prome/brains/actor.py)

```python
class Actor:
    async def execute(self, edge: Any) -> Any:
        # 通过 MouseProtocol 依赖注入执行动作
```

**验证状态**: ⚠️ 部分确认
- Actor 通过 `MouseProtocol` 依赖注入间接使用
- 实际调用 pyautogui 的地方在 `mouse_adapter.py` 的 `PyAutoGUIMouseAdapter`

#### 3.1.3 Archivist（归档器）

**源码**: [archivist.py](file:///E:/PROME/src/prome/brains/archivist.py)

```python
class Archivist:
    async def observe(self, state: State, result: Any) -> None:
        # 观察执行结果，记录到记忆系统
```

**验证状态**: ⚠️ 部分确认
- Archivist 调用的是 `self.store.save_log()`（StoreProtocol）
- **不是**调用 `MemoryManagerImpl.store_log()`，两者是不同的接口

### 3.2 三环循环（Loops）

**文件位置**: `src/prome/loops/`

#### 3.2.1 Orchestrator（编排器）

**源码**: [orchestrator.py](file:///E:/PROME/src/prome/loops/orchestrator.py)

| 方法 | 职责 | 验证状态 |
|------|------|---------|
| `run_task()` | 驱动完整三环流程 | ✅ |
| `_run_inner_loop()` | 创建 SimulationEnvironment，生成 ExecutionLog | ✅ |
| `_run_middle_loop()` | 调用 EnhancedMiddleLoop.analyze_failure() | ✅ |
| `_run_outer_loop()` | 使用 EnhancedOuterLoop.run() | ✅ |

#### 3.2.2 Inner Loop（内层循环）

```python
# orchestrator.py:299-354
env = SimulationEnvironment(task_type=task_type)
for step_idx in range(self.inner_max_iterations):
    action = self._select_action(state, goal, available_actions, available_skills)
    sim_result = env.execute_action(action)
    execution_log = ExecutionLog(...)
    self.memory.store_log(execution_log)  # ✅ 写入三层记忆
```

#### 3.2.3 Middle Loop（中层循环）

```python
# orchestrator.py:485-523
middle = EnhancedMiddleLoop(memory=self.memory, llm_provider=self.llm_provider)
hypotheses, analysis = middle.analyze_failure(log)
for h in hypotheses:
    self.memory.store_hypothesis(h)  # ✅ 存储假设
```

#### 3.2.4 Outer Loop（外层循环）

```python
# orchestrator.py:542-558
outer = EnhancedOuterLoop(
    memory_manager=self.memory,
    skill_executor=self.skill_executor,
    llm_provider=self.llm_provider,
)
outer_result = outer.run(hypotheses=hypotheses, task_type=task_type)
# 验证通过后注册新技能
```

### 3.3 统一引擎（UnifiedExecutionEngine）

**文件位置**: `src/prome/core/unified_engine.py`

```python
class UnifiedExecutionEngine:
    async def run(self, goal: str, initial_state: State = None) -> Dict[str, Any]:
        # _run_loop: perceive → decide → act → store_log → check
```

**验证状态**: ⚠️ 部分确认

| 声明 | 实际情况 | 状态 |
|------|---------|------|
| 调用 `execute_step()` | 实际调用 `execute()` | ❌ 不成立 |
| 传递 MemoryProtocol | 传递 UnifiedMemorySystem（非 Protocol） | ⚠️ 部分 |
| 传递 SkillRegistryProtocol | 传递 UnifiedSkillExecutor（非 Protocol） | ⚠️ 部分 |
| 调用 `perceive()` 传入 state | **未传入 state 参数**，state 被丢弃 | ⚠️ 部分 |

### 3.4 事件总线（UnifiedEventBus）

**文件位置**: `src/prome/core/event_bus.py`

```python
class UnifiedEventBus:
    # 全局单例实现
    _instance: Optional[UnifiedEventBus] = None

    async def subscribe(self, evt: str, handler: Callable, priority: int = 0) -> None
    async def publish(self, evt: str, data: Dict[str, Any], source: str = "") -> None
    def publish_nowait(self, evt: str, data: Dict[str, Any]) -> None
```

**事件类型定义**:

| 事件类型 | 说明 | 订阅者 |
|---------|------|-------|
| `state.explored_room` | 发现新房间 | DistillationEngine（L0→L1） |
| `state.explored_100` | 探索度 100% | DistillationEngine（L0→L1） |
| `game.session_end` | 游戏会话结束 | DistillationEngine（L1→L2, L2→L3） |
| `skill.learned` | 技能注册 | DistillationEngine 触发蒸馏 |
| `workflow.*` | 工作流事件（12 种） | Admin Router（SSE） |

**验证状态**: ✅ 已确认
- Admin Router 仅订阅 `distill.progress` 一个事件，未订阅核心领域事件
- 仅使用 SSE 推送，无 WebSocket

### 3.5 记忆系统（Memory）

**文件位置**: `src/prome/memory/`

```
┌─────────────────────────────────────────────────────────────┐
│                    MemoryManagerImpl                        │
│  ┌───────────────┐ ┌────────────────┐ ┌─────────────────┐  │
│  │  ContextRAM   │ │    VectorDB    │ │     GraphDB     │  │
│  │  (短期记忆)    │ │   (语义记忆)    │ │    (关系记忆)    │  │
│  └───────────────┘ └────────────────┘ └─────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

**验证状态**: ⚠️ 部分确认

| 声明 | 实际情况 | 状态 |
|------|---------|------|
| Brains.Archivist 调用 `store_log()` | 使用独立的 StoreProtocol | ❌ 不成立 |
| Skills.Evaluator 调用 `retrieve_context()` | 无 memory 引用 | ❌ 不成立 |
| Distillation 调用 MemoryManagerImpl | 直接操作底层存储 | ❌ 不成立 |

### 3.6 蒸馏引擎（Distillation）

**文件位置**: `src/prome/distillation/`

```
L0 (原始经验) → L1 (场景模式) → L2 (跨场景策略) → L3 (跨游戏原则)
```

| 蒸馏阶段 | 触发条件 | 存储目标 |
|---------|---------|---------|
| L0→L1 | `state.explored_room` / `state.explored_100` | ChromaDB |
| L1→L2 | `game.session_end` | ChromaDB |
| L2→L3 | `game.session_end`（定期检查） | GraphDB |

**验证状态**: ⚠️ 部分确认
- `on_room()` 直接操作 `store.get_logs()` 和 `chroma.add()`
- 未通过 `MemoryManagerImpl` 封装

---

## 第四章：模块间协作机制

### 4.1 主循环协作

**链路**: MetaController → Perception → WorldState → Planner → Actor → Archivist

```python
# controller.py:313-342
async def _loop(self) -> None:
    while not self.shutdown_event.is_set():
        frame = await self.perception.process()          # 1. 感知
        state, is_new = await self.storage.graph.get_or_create(
            frame.state_id, frame.elements, self.cfg.env  # 2. 状态图
        )
        edge = self.execution_manager.planner.select(...) # 3. 规划
        result = await self.execution_manager.actor.execute(edge)    # 4. 执行
        await self.execution_manager.archivist.observe(state, result) # 5. 归档
```

**⚠️ Bug 确认**: `controller.py:333` 调用 `planner.select()` 时**缺少 await**，返回 coroutine 对象而非实际结果。

### 4.2 三环循环协作

**Orchestrator.run_task()** 驱动完整三环流程：

```
Inner Loop → 失败日志 → Middle Loop → 假设 → Outer Loop → 技能注册 → skill.learned 事件
```

```python
# orchestrator.py:119-196
while self.cycle_count < self.max_loop_cycles and not task_completed:
    cycle_result = self._run_one_cycle(current_state, goal, task_type)
    # Inner → Middle → Outer 依次执行
```

**事件发布**:
```python
# orchestrator.py:576-583
self._safe_publish(EventType.SKILL_LEARNED, {
    "skill_name": skill_name,
    "goal": goal,
    ...
})
```

### 4.3 事件驱动协作

```
ExplorationTracker
    ├── check_and_publish() → state.explored_room
    └── increment_and_check() → state.explored_100
            │
            ▼
    UnifiedEventBus.publish()
            │
            ▼
    DistillationEngine
        ├── on_room() → L0→L1 蒸馏
        └── on_session() → L1→L2, L2→L3 蒸馏
```

### 4.4 统一引擎协作

```
UnifiedExecutionEngine.run()
    │
    ├── _perceive() → UnifiedPerceptionSystem.perceive()
    ├── _decide() → DecisionStrategy.decide()
    ├── _act() → UnifiedSkillExecutor.execute()
    ├── store_log() → UnifiedMemorySystem
    └── _goal_checker.is_achieved()
```

### 4.5 入口协作

**agent_app/__main__.py** 支持三种启动模式：

| 模式 | 实现 | 验证状态 |
|------|------|---------|
| CLI 模式 | `run_cli()` → `AgentConfig` | ✅ |
| GUI 模式 | `run_gui()` → `AgentConfig` | ✅ |
| 直接任务模式 | `TaskParser → TaskValidator → WorkflowEngine` | ⚠️ 使用 WorkflowEngine 而非 UnifiedExecutionEngine |
| MetaController 模式 | ❌ | ❌ `__main__.py` 中无任何 MetaController 引用 |

---

## 第五章：数据流与接口定义

### 5.1 核心数据流

```
用户下达任务
    │
    ▼
AgentApp 入口（CLI/GUI/直接任务）
    │
    ▼
┌─────────────────────────────────────────────────────────────────┐
│                     UnifiedExecutionEngine                      │
│  ┌─────────┐   ┌─────────┐   ┌─────────┐   ┌─────────────────┐ │
│  │ perceive │ → │ decide  │ → │  act    │ → │ store_log      │ │
│  └─────────┘   └─────────┘   └─────────┘   └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
    │                                           │
    ▼                                           ▼
UnifiedPerceptionSystem              UnifiedMemorySystem
    │                                           │
    ▼                                           ▼
YOLO + OCR 感知                    ContextRAM + VectorDB + GraphDB
                                              │
                                              ▼
                                      三层记忆存储
                                              │
                                              ▼
                                      DistillationEngine
                                              │
                                              ▼
                                      L0→L1 → L1→L2 → L2→L3
```

### 5.2 Protocol 接口定义

**文件位置**: `src/prome/core/protocols.py`

| Protocol | 方法 | 用途 |
|---------|------|------|
| `ActorProtocol` | `execute(edge)`, `_run(action_dict)` | 底层操作执行器 |
| `SkillRegistryProtocol` | `execute_skill()`, `get_available_skills()`, `register_skill()` | 技能注册表 |
| `MemoryProtocol` | `store_log()`, `retrieve_context()`, `store_hypothesis()`, `retrieve_hypotheses()` | 记忆系统 |
| `PerceptionProtocol` | `perceive()`, `capture()` | 感知系统 |
| `LLMProviderProtocol` | `generate()`, `async_generate()` | LLM 提供者 |
| `StateManagerProtocol` | `get_state()`, `update_state()`, `save_checkpoint()`, `load_checkpoint()` | 状态管理器 |
| `DecisionStrategyProtocol` | `decide(goal, state, perception_result, memory, executor)` | 决策策略 |
| `GoalCheckerProtocol` | `is_achieved(goal, state)` | 目标达成检查 |

### 5.3 Foundation 数据模型

**文件位置**: `src/prome/foundation/schemas.py`

| 模型 | 字段 | 说明 |
|------|------|------|
| `State` | `state_id`, `timestamp`, `features`, `raw_context` | 环境状态（64 位 SimHash） |
| `Action` | `action_id`, `skill_name`, `parameters` | 执行动作 |
| `ExecutionLog` | `log_id`, `pre_state`, `action`, `expected_outcome`, `actual_feedback`, `post_state`, `success`, `error_delta` | 执行日志 |
| `Hypothesis` | `hypothesis_id`, `problem_statement`, `proposed_solution`, `expected_improvement`, `status` | 改进假设 |
| `CausalEntity` | `entity_id`, `name`, `entity_type`, `description` | 因果链实体 |
| `CausalRelation` | `relation_id`, `source_entity_id`, `target_entity_id`, `relation_type` | 因果关系 |

---

## 第六章：技术选型说明

### 6.1 核心技术栈

| 类别 | 技术选型 | 版本要求 | 用途 |
|------|---------|---------|------|
| **语言** | Python | 3.9+ | 主开发语言 |
| **依赖管理** | Poetry | Latest | 包管理、虚拟环境 |
| **数据模型** | Pydantic + Pydantic-Settings | Latest | 数据验证、配置管理 |
| **异步框架** | asyncio | 内置 | 异步编程 |
| **Web 框架** | FastAPI | Latest | Admin 管理后台 |
| **数据库** | SQLite / ChromaDB / Neo4j | Latest | 存储 |
| **ML 感知** | YOLOv8 / PaddleOCR | Latest | 屏幕感知 |
| **LLM** | Ollama / 智谱 AI / OpenAI | Latest | 大模型调用 |
| **测试框架** | pytest | Latest | 单元/集成测试 |
| **GUI** | tkinter | 内置 | 图形界面 |

### 6.2 存储选型

| 存储类型 | 选型 | 适用场景 |
|---------|------|---------|
| **结构化存储** | SQLite | WorldState 图、Checkpoints |
| **向量存储** | ChromaDB | 语义相似度搜索 |
| **图存储** | Neo4j（备选）/ JSON 文件 | 实体关系、因果链 |
| **短期记忆** | ContextRAM（内存） | 执行日志缓存 |

### 6.3 LLM 路由策略

**文件位置**: `src/prome/llm/provider.py`

```python
class LLMProvider:
    def generate(self, prompt: str, model: str = "default") -> str:
        # 支持多模型路由：
        # - 文本生成模型
        # - 视觉模型（YOLO + OCR 结果理解）
        # - 思考模型（Chain-of-Thought）
        # - 代码模型（SkillSelfWriter 生成技能代码）
```

---

## 第七章：性能指标

### 7.1 系统性能指标

| 指标 | 目标值 | 说明 |
|------|-------|------|
| **主循环频率** | 10 Hz（可配置 `max_loop_hz`） | MetaController 默认循环频率 |
| **感知延迟** | < 100ms | YOLO + OCR 处理单帧 |
| **决策延迟** | < 50ms | Planner.select() 执行 |
| **执行延迟** | < 200ms | Actor.execute() + pyautogui |
| **记忆写入** | < 10ms | ContextRAM + VectorDB |
| **事件发布** | < 5ms | UnifiedEventBus.publish_nowait() |

### 7.2 记忆容量

| 记忆层 | 容量 | 淘汰策略 |
|-------|------|---------|
| ContextRAM | 1000 条执行日志 | LRU |
| VectorDB | 无限制（ChromaDB） | 无 |
| GraphDB | 无限制（Neo4j） | 无 |

### 7.3 技能系统

| 指标 | 数值 | 说明 |
|------|-----|------|
| 技能验证阈值 | 0.7（可配置） | SkillEvaluator.outer_success_threshold |
| 默认最大循环次数 | 5 | Orchestrator.max_loop_cycles |
| Inner Loop 最大迭代 | 5 | Orchestrator.inner_max_iterations |

---

## 第八章：验证报告与测试方案

### 8.1 验证报告摘要

**验证日期**: 2026-04-17
**验证范围**: 全部 8 项协作机制声明，共 60 条逐条验证

| 判定 | 数量 | 占比 |
|------|------|------|
| ✅ 已确认 | 42 | 70% |
| ⚠️ 部分确认 | 9 | 15% |
| ❌ 不成立 | 9 | 15% |

### 8.2 关键测试点分类

#### 8.2.1 模块调用链路完整性

| 测试点 | 验证方式 | 预期结果 |
|--------|---------|---------|
| MetaController._loop() 调用链 | 单元测试 mock | perception.process() → graph.get_or_create() → planner.select() → actor.execute() → archivist.observe() |
| Orchestrator.run_task() 三环链路 | 集成测试 | Inner → Middle → Outer 依次执行，事件正确发布 |
| DistillationEngine 订阅链路 | 事件总线 mock | 订阅 `state.explored_room` → `game.session_end` → `skill.learned` |

#### 8.2.2 数据流转正确性

| 测试点 | 验证方式 | 预期结果 |
|--------|---------|---------|
| ExecutionLog 写入三层记忆 | mock ContextRAM/VectorDB/GraphDB | 三个存储均收到写入调用 |
| Hypothesis 生命周期 | mock MemoryManager | PENDING → TESTING → DISTILLED/REJECTED |
| State SimHash 计算 | 单元测试 | 相同元素 → 相同 state_id |

#### 8.2.3 事件发布/订阅精准性

| 测试点 | 验证方式 | 预期结果 |
|--------|---------|---------|
| UnifiedEventBus 单例 | 多实例获取 | 返回同一实例 |
| 事件发布/订阅 | spy subscriber | 事件发布后 subscriber 被调用 |
| 敏感事件脱敏 | 注入包含 secret 的事件 | 敏感字段被替换为 `***` |

#### 8.2.4 统一引擎调度有效性

| 测试点 | 验证方式 | 预期结果 |
|--------|---------|---------|
| perceive() 返回 PerceptionResult | mock UnifiedPerceptionSystem | 返回有效 PerceptionResult |
| decide() 返回 Action | mock DecisionStrategy | 返回 Action 对象 |
| execute() 返回执行结果 | mock UnifiedSkillExecutor | 返回 dict with success/error |

#### 8.2.5 任务执行结果合规性

| 测试点 | 验证方式 | 预期结果 |
|--------|---------|---------|
| 任务成功完成 | 模拟执行链 | 返回 success=True |
| 达到最大迭代触发兜底 | 设置 max_iterations=1 | 返回 FallbackInfo |
| 目标达成检查 | mock GoalChecker | is_achieved() 返回正确布尔值 |

### 8.3 端到端协作验证流程

```
用户下达任务
    │
    ▼ Step 1: AgentApp 入口
    ├─ CLI/GUI 模式：初始化 AgentConfig
    ├─ 直接任务模式：TaskParser → TaskValidator → WorkflowEngine
    └─ 预期行为：配置加载成功，无异常
    │
    ▼ Step 2: 元控制器初始化
    ├─ MetaController.start()
    ├─ 初始化 StorageManager / ExecutionManager / LearningManager
    └─ 预期行为：所有管理器初始化完成，session_id 生成
    │
    ▼ Step 3: 主循环启动
    ├─ MetaController._loop() 按 max_loop_hz 循环
    ├─ perception.process() → frame 对象
    └─ 预期行为：frame.state_id 有效，frame.elements 非空
    │
    ▼ Step 4: 三环循环执行
    ├─ Orchestrator.run_task()
    ├─ Inner Loop: 执行 + store_log()
    ├─ Middle Loop: analyze_failure() + store_hypothesis()
    └─ Outer Loop: 验证 + 技能注册
    │
    ▼ Step 5: 事件驱动
    ├─ ExplorationTracker 发布 state.explored_room
    ├─ DistillationEngine 订阅并触发 L0→L1
    └─ 预期行为：蒸馏统计更新
    │
    ▼ Step 6: 任务完成
    ├─ 目标达成或达到最大迭代
    ├─ 发布 TASK_COMPLETED / TASK_FAILED 事件
    └─ 返回 ExecutionResult
```

### 8.4 测试框架实现方案

**技术栈**: pytest + pytest-asyncio + pytest-mock

**测试脚本结构**:
```
tests/
├── conftest.py                    # pytest fixtures
├── unit/
│   ├── test_protocols.py          # Protocol 接口测试
│   ├── test_memory_manager.py     # 记忆系统单元测试
│   ├── test_planner.py            # 规划器单元测试
│   └── test_actor.py              # 执行器单元测试
├── integration/
│   ├── test_loop_integration.py   # 三环循环集成测试
│   ├── test_event_bus_integration.py
│   └── test_distillation_integration.py
└── e2e/
    └── test_full_task_execution.py # 端到端测试
```

**测试执行命令**:
```bash
# 单元测试
poetry run pytest tests/unit/ -v

# 集成测试
poetry run pytest tests/integration/ -v

# 端到端测试
poetry run pytest tests/e2e/ -v

# 全部测试 + 覆盖率
poetry run pytest tests/ --cov=src/prome --cov-report=html
```

---

## 附录A：Protocol 接口定义

### A.1 ActorProtocol

```python
@runtime_checkable
class ActorProtocol(Protocol):
    async def execute(self, edge: Any) -> Any: ...
    def _run(self, action_dict: Dict[str, Any]) -> bool: ...
```

### A.2 SkillRegistryProtocol

```python
@runtime_checkable
class SkillRegistryProtocol(Protocol):
    def execute_skill(self, action: Action) -> Dict[str, Any]: ...
    def get_available_skills(self) -> List[Dict[str, Any]]: ...
    def register_skill(self, name: str, skill_func: Any) -> None: ...
```

### A.3 MemoryProtocol

```python
@runtime_checkable
class MemoryProtocol(Protocol):
    def store_log(self, log: ExecutionLog) -> None: ...
    def retrieve_context(self, current_state: State, top_k: int = 5) -> Dict[str, Any]: ...
    def store_hypothesis(self, hypothesis: Hypothesis) -> str: ...
    def retrieve_hypotheses(self, status: Optional[str] = None) -> List[Hypothesis]: ...
    def update_hypothesis_status(self, hypothesis_id: str, status: str) -> bool: ...
```

### A.4 DecisionStrategyProtocol

```python
@runtime_checkable
class DecisionStrategyProtocol(Protocol):
    async def decide(
        self,
        goal: str,
        state: State,
        perception_result: Any,
        memory: MemoryProtocol,
        executor: SkillRegistryProtocol,
    ) -> Action: ...
```

### A.5 GoalCheckerProtocol

```python
@runtime_checkable
class GoalCheckerProtocol(Protocol):
    def is_achieved(self, goal: str, state: State) -> bool: ...
```

---

## 附录B：数据模型定义

### B.1 State

```python
class State(BaseModel):
    state_id: str = Field(default="", description="64位simhash hex")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    features: Dict[str, Any] = Field(...)
    raw_context: Optional[str] = Field(None)
```

### B.2 Action

```python
class Action(BaseModel):
    action_id: UUID = Field(default_factory=uuid4)
    skill_name: str = Field(...)
    parameters: Dict[str, Any] = Field(default_factory=dict)
```

### B.3 ExecutionLog

```python
class ExecutionLog(BaseModel):
    log_id: UUID = Field(default_factory=uuid4)
    pre_state: State = Field(...)
    action: Action = Field(...)
    expected_outcome: Union[str, Dict[str, Any]] = Field(...)
    actual_feedback: Dict[str, Any] = Field(...)
    post_state: Optional[State] = Field(None)
    success: bool = Field(...)
    error_delta: Optional[str] = Field(None)
    guidance_source: GuidanceSource = Field(default=GuidanceSource.AUTONOMOUS)
```

### B.4 Hypothesis

```python
class Hypothesis(BaseModel):
    hypothesis_id: UUID = Field(default_factory=uuid4)
    source_log_ids: List[UUID] = Field(...)
    problem_statement: str = Field(...)
    proposed_solution: str = Field(...)
    expected_improvement: str = Field(...)
    status: str = Field(default="PENDING")
```

---

## 文档更新记录

| 版本 | 日期 | 更新内容 | 作者 |
|------|------|---------|------|
| 1.0.0 | 2026-04-17 | 初始版本，整合架构概述、核心组件、协作机制、验证报告 | PROME Team |

---

*本文档采用模块化结构设计，各章节相互关联又保持独立，便于单独更新和维护。*