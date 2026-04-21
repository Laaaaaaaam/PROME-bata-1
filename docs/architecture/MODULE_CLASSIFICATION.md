# PROME 系统功能模块归类分析

> **生成时间**: 2026-04-13  
> **归类维度**: 学习 (Learning)、执行 (Execution)、其他 (Others)  
> **文档版本**: v1.0

---

## 📊 模块归类总览

```
┌─────────────────────────────────────────────────────────────────┐
│                  PROME 系统功能模块归类图                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────────────┐      ┌──────────────────────┐       │
│  │   学习系统 (Learning) │      │   执行系统 (Execution)│       │
│  │                      │      │                      │       │
│  │  - 三层循环模块       │      │  - 三脑架构模块      │       │
│  │  - 蒸馏系统          │      │  - 感知系统          │       │
│  │  - 强化学习          │      │  - 技能系统          │       │
│  │  - 记忆系统          │      │  - 沙盒系统          │       │
│  │  - 浏览器学习        │      │  - 世界状态          │       │
│  └──────────────────────┘      └──────────────────────┘       │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              支撑系统 (Others)                            │  │
│  │                                                          │  │
│  │  - 统一架构模块 (Unified*)                               │  │
│  │  - LLM 系统                                               │  │
│  │  - 核心基础设施 (Core)                                    │  │
│  │  - 数据库系统                                            │  │
│  │  - 接口抽象层                                            │  │
│  │  - Agent 应用模块                                          │  │
│  │  - 管理后台                                              │  │
│  └──────────────────────────────────────────────────────────┘  │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 1️⃣ 学习系统 (Learning System)

### 1.1 核心学习模块

#### 📚 三层循环模块 (loops/)

**文件数**: 7 个  
**核心职责**: 实现 Inner Loop、Middle Loop、Outer Loop 三层学习循环

| 模块 | 核心功能 | 学习阶段 |
|------|---------|---------|
| **[inner.py](file:///E:/PROME/src/prome/loops/inner.py)** | Inner Loop - 任务执行学习 | 执行中学习 |
| **[middle.py](file:///E:/PROME/src/prome/loops/middle.py)** | Middle Loop - 失败分析反思 | 错误中学习 |
| **[outer.py](file:///E:/PROME/src/prome/loops/outer.py)** | Outer Loop - 技能进化创新 | 创新中学习 |
| **[enhanced_middle_loop.py](file:///E:/PROME/src/prome/loops/enhanced_middle_loop.py)** | 增强的 Middle Loop | 深度反思 |
| **[orchestrator.py](file:///E:/PROME/src/prome/loops/orchestrator.py)** | 三层循环编排器 | 学习流程管理 |
| **[langchain_react_agent.py](file:///E:/PROME/src/prome/loops/langchain_react_agent.py)** | LangChain ReAct 代理 | 替代学习方案 |

**关键功能**:
- ✅ **Inner Loop**: 通过 ReAct 模式在执行任务时学习
- ✅ **Middle Loop**: 分析失败案例，生成改进假设
- ✅ **Outer Loop**: 验证假设，生成新技能，自我进化
- ✅ **Orchestrator**: 编排三层循环，管理学习流程

**学习流程**:
```
Inner Loop (执行任务)
    ↓ 失败检测
Middle Loop (分析失败 → 生成假设)
    ↓ 假设验证
Outer Loop (沙盒验证 → 技能注册)
```

---

#### 📚 蒸馏系统 (distillation/)

**文件数**: 6 个  
**核心职责**: 知识提炼，从原始经验到抽象原则

| 模块 | 核心功能 | 蒸馏层次 |
|------|---------|---------|
| **[engine.py](file:///E:/PROME/src/prome/distillation/engine.py)** | 蒸馏引擎 | 总体协调 |
| **[l0_to_l1.py](file:///E:/PROME/src/prome/distillation/l0_to_l1.py)** | L0→L1 蒸馏 | 事实→经验 |
| **[l1_to_l2.py](file:///E:/PROME/src/prome/distillation/l1_to_l2.py)** | L1→L2 蒸馏 | 经验→模式 |
| **[l2_to_l3.py](file:///E:/PROME/src/prome/distillation/l2_to_l3.py)** | L2→L3 蒸馏 | 模式→原则 |
| **[protocol.py](file:///E:/PROME/src/prome/distillation/protocol.py)** | 蒸馏协议 | 接口定义 |

**知识蒸馏层次**:
```
L0: 原始事实 (Facts)
    ↓ 蒸馏
L1: 经验教训 (Lessons)
    ↓ 蒸馏
L2: 通用模式 (Patterns)
    ↓ 蒸馏
L3: 抽象原则 (Principles)
```

**关键功能**:
- ✅ **L0→L1**: 从原始执行日志提炼经验教训
- ✅ **L1→L2**: 从经验提炼通用模式
- ✅ **L2→L3**: 从模式提炼抽象原则
- ✅ **触发机制**: 基于事件总线自动触发蒸馏

---

#### 📚 强化学习模块 (rl/)

**文件数**: 6 个  
**核心职责**: RL 算法与策略学习

| 模块 | 核心功能 | 学习类型 |
|------|---------|---------|
| **[environment.py](file:///E:/PROME/src/prome/rl/environment.py)** | RL 环境 | 环境模拟 |
| **[action_strategies.py](file:///E:/PROME/src/prome/rl/action_strategies.py)** | 动作策略 | 策略学习 |
| **[hypothesis_learner.py](file:///E:/PROME/src/prome/rl/hypothesis_learner.py)** | 假设学习器 | 假设验证 |
| **[integration.py](file:///E:/PROME/src/prome/rl/integration.py)** | RL 集成 | 系统集成 |
| **[visualization.py](file:///E:/PROME/src/prome/rl/visualization.py)** | 可视化 | 训练监控 |

**关键功能**:
- ✅ **Bandit 算法**: 探索 - 利用平衡
- ✅ **策略梯度**: 动作策略优化
- ✅ **假设学习**: 基于假设的强化学习
- ✅ **可视化**: 训练过程监控

---

#### 📚 记忆系统 (memory/)

**文件数**: 10 个  
**核心职责**: 记忆存储与检索，支持学习

| 模块 | 核心功能 | 记忆类型 |
|------|---------|---------|
| **[manager.py](file:///E:/PROME/src/prome/memory/manager.py)** | 记忆管理器 | 统一管理 |
| **[context_ram.py](file:///E:/PROME/src/prome/memory/context_ram.py)** | 上下文 RAM | 短期记忆 |
| **[vector_db.py](file:///E:/PROME/src/prome/memory/vector_db.py)** | 向量数据库 | 语义记忆 |
| **[graph_db.py](file:///E:/PROME/src/prome/memory/graph_db.py)** | 图谱数据库 | 关系记忆 |
| **[causal_chain.py](file:///E:/PROME/src/prome/memory/causal_chain.py)** | 因果链 | 因果推理 |
| **[skill_dependency.py](file:///E:/PROME/src/prome/memory/skill_dependency.py)** | 技能依赖 | 知识图谱 |

**记忆层次**:
```
L1: 短期记忆 (Context RAM) - 快速存取
L2: 语义记忆 (VectorDB) - 相似度检索
L3: 关系记忆 (GraphDB) - 关系追踪
```

**学习支持**:
- ✅ **错误案例存储**: 供 Middle Loop 检索
- ✅ **成功案例存储**: 供参考学习
- ✅ **假设存储**: 追踪假设状态
- ✅ **技能依赖图**: 技能关系管理

---

#### 📚 浏览器学习 (browser/)

**文件数**: 2 个  
**核心职责**: 从网页学习教程

| 模块 | 核心功能 | 学习来源 |
|------|---------|---------|
| **[learning.py](file:///E:/PROME/src/prome/browser/learning.py)** | 网页学习 | 教程抓取 |

**关键功能**:
- ✅ **教程抓取**: 从网页提取教程
- ✅ **步骤解析**: 解析教程步骤
- ✅ **技能生成**: 转化为可执行技能

---

### 1.2 学习系统架构图

```
┌─────────────────────────────────────────────────────────┐
│                    学习系统架构                          │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │         三层循环 (核心学习引擎)                   │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐      │  │
│  │  │   Inner  │  │  Middle  │  │  Outer   │      │  │
│  │  │   Loop   │  │   Loop   │  │   Loop   │      │  │
│  │  │ 执行学习 │  │ 反思学习 │  │ 进化学习 │      │  │
│  │  └──────────┘  └──────────┘  └──────────┘      │  │
│  └──────────────────────────────────────────────────┘  │
│                         ⬇️                              │
│  ┌──────────────────────────────────────────────────┐  │
│  │         蒸馏系统 (知识提炼)                       │  │
│  │  L0 → L1 → L2 → L3                              │  │
│  │  事实   经验   模式   原则                       │  │
│  └──────────────────────────────────────────────────┘  │
│                         ⬇️                              │
│  ┌──────────────────────────────────────────────────┐  │
│  │         记忆系统 (知识存储)                       │  │
│  │  - Context RAM (短期)                            │  │
│  │  - VectorDB (语义)                               │  │
│  │  - GraphDB (关系)                                │  │
│  └──────────────────────────────────────────────────┘  │
│                         ⬇️                              │
│  ┌──────────────────────────────────────────────────┐  │
│  │         强化学习 (策略优化)                       │  │
│  │  - Bandit 算法                                   │  │
│  │  - 策略梯度                                      │  │
│  │  - 假设学习                                      │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

---

## 2️⃣ 执行系统 (Execution System)

### 2.1 核心执行模块

#### ⚡ 三脑架构模块 (brains/)

**文件数**: 7 个  
**核心职责**: 实时交互引擎，执行底层操作

| 模块 | 核心功能 | 执行角色 |
|------|---------|---------|
| **[actor.py](file:///E:/PROME/src/prome/brains/actor.py)** | Actor - 执行者 | 执行click/type/scroll/wait底层操作 |
| **[planner.py](file:///E:/PROME/src/prome/brains/planner.py)** | Planner - UCB动作选择器 | 基于图数据库选择最优动作边 |
| **[archivist.py](file:///E:/PROME/src/prome/brains/archivist.py)** | Archivist - 事实提取器 | 通过LLM提取事实，生成L0日志 |
| **[mouse_adapter.py](file:///E:/PROME/src/prome/brains/mouse_adapter.py)** | 鼠标适配器 | 硬件适配 |
| **[protocols.py](file:///E:/PROME/src/prome/brains/protocols.py)** | 协议定义 | 接口抽象 |

**三脑协作**:
```
Planner (规划)
    ↓ 选择动作
Actor (执行)
    ↓ 执行结果
Archivist (记录)
```

**关键功能**:
- ✅ **Actor**: 执行点击、输入、滚动等底层操作
- ✅ **Planner**: UCB 算法选择动作，探索 - 利用平衡
- ✅ **Archivist**: LLM 提取事实，生成 L0 日志
- ✅ **重试机制**: 自动重试失败操作
- ✅ **异步执行**: 支持异步操作

---

#### ⚡ 感知系统 (perception/)

**文件数**: 9 个  
**核心职责**: 视觉处理，屏幕内容识别

| 模块 | 核心功能 | 感知能力 |
|------|---------|---------|
| **[pipeline.py](file:///E:/PROME/src/prome/perception/pipeline.py)** | 感知管道 | 主流程 |
| **[capture.py](file:///E:/PROME/src/prome/perception/capture.py)** | 屏幕捕获 | 截图 |
| **[detector.py](file:///E:/PROME/src/prome/perception/detector.py)** | YOLO 检测 | 目标检测 |
| **[ocr.py](file:///E:/PROME/src/prome/perception/ocr.py)** | OCR 识别 | 文字识别 |
| **[extractor.py](file:///E:/PROME/src/prome/perception/extractor.py)** | 元素提取 | UI 提取 |
| **[state_builder.py](file:///E:/PROME/src/prome/perception/state_builder.py)** | 状态构建 | 状态生成 |

**感知流程**:
```
屏幕捕获
    ↓
YOLO 检测 (目标识别)
    ↓
OCR 识别 (文字提取)
    ↓
元素提取 (UI 合并)
    ↓
状态构建 (State)
```

**关键功能**:
- ✅ **YOLO 检测**: UI 元素识别
- ✅ **OCR 识别**: 文字内容提取
- ✅ **元素提取**: 合并检测结果
- ✅ **降级模式**: YOLO 失败时降级为 OCR

---

#### ⚡ 技能系统 (skills/)

**文件数**: 8 个 + 2 个 primitives  
**核心职责**: 技能管理、执行、生成

| 模块 | 核心功能 | 技能阶段 |
|------|---------|---------|
| **[registry.py](file:///E:/PROME/src/prome/skills/registry.py)** | 技能注册表 | 技能管理 |
| **[executor.py](file:///E:/PROME/src/prome/skills/executor.py)** | 技能执行器 | 技能执行 |
| **[self_writer.py](file:///E:/PROME/src/prome/skills/self_writer.py)** | 技能自写 | 技能生成 |
| **[evaluator.py](file:///E:/PROME/src/prome/skills/evaluator.py)** | 技能评估 | 技能验证 |
| **[trainer.py](file:///E:/PROME/src/prome/skills/trainer.py)** | 技能训练 | 技能优化 |
| **[mock_actions.py](file:///E:/PROME/src/prome/skills/primitives/mock_actions.py)** | 底层操作 | 基础技能 |
| **[web_skills.py](file:///E:/PROME/src/prome/skills/primitives/web_skills.py)** | Web 技能 | 网页技能 |

**技能生命周期**:
```
技能注册 (Registry)
    ↓
技能执行 (Executor)
    ↓
技能评估 (Evaluator)
    ↓
技能优化 (Trainer)
    ↓
技能生成 (SelfWriter)
```

**关键功能**:
- ✅ **技能注册**: 动态注册/注销技能
- ✅ **技能执行**: 统一执行接口
- ✅ **技能生成**: Outer Loop 生成新技能
- ✅ **技能评估**: 沙盒验证技能
- ✅ **技能训练**: 优化技能性能

---

#### ⚡ 沙盒系统 (sandbox/)

**文件数**: 4 个  
**核心职责**: 模拟环境，技能验证

| 模块 | 核心功能 | 验证类型 |
|------|---------|---------|
| **[environment.py](file:///E:/PROME/src/prome/sandbox/environment.py)** | 模拟环境 | 环境模拟 |
| **[simulator.py](file:///E:/PROME/src/prome/sandbox/simulator.py)** | 模拟器 | 任务模拟 |
| **[physics_engine.py](file:///E:/PROME/src/prome/sandbox/physics_engine.py)** | 物理引擎 | 物理模拟 |

**关键功能**:
- ✅ **环境模拟**: 模拟真实环境
- ✅ **技能验证**: Outer Loop 验证新技能
- ✅ **安全测试**: 避免真实环境风险
- ✅ **物理模拟**: 2D 物理引擎

---

#### ⚡ 世界状态模块 (world_state/)

**文件数**: 7 个  
**核心职责**: 状态图管理，动作边追踪

| 模块 | 核心功能 | 状态管理 |
|------|---------|---------|
| **[graph_manager.py](file:///E:/PROME/src/prome/world_state/graph_manager.py)** | 图谱管理器 | 状态图 |
| **[state_node.py](file:///E:/PROME/src/prome/world_state/state_node.py)** | 状态节点 | 状态表示 |
| **[action_edge.py](file:///E:/PROME/src/prome/world_state/action_edge.py)** | 动作边 | 动作追踪 |
| **[sqlite_store.py](file:///E:/PROME/src/prome/world_state/sqlite_store.py)** | SQLite 存储 | 持久化 |

**状态图结构**:
```
State Node (状态节点)
    ↓ Action Edge (动作边)
State Node (新状态)
```

**关键功能**:
- ✅ **状态追踪**: 记录所有访问状态
- ✅ **动作边管理**: 记录状态转换
- ✅ **UCB 分数**: 动作质量评估
- ✅ **持久化存储**: SQLite 存储

---

### 2.2 执行系统架构图

```
┌─────────────────────────────────────────────────────────┐
│                   执行系统架构                           │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │         三脑架构 (实时交互引擎)                   │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐      │  │
│  │  │ Planner  │→│  Actor   │→│Archivist │      │  │
│  │  │  规划者  │  │  执行者  │  │  记录者  │      │  │
│  │  └──────────┘  └──────────┘  └──────────┘      │  │
│  └──────────────────────────────────────────────────┘  │
│                         ⬇️                              │
│  ┌──────────────────────────────────────────────────┐  │
│  │         感知系统 (环境感知)                       │  │
│  │  Capture → Detector → OCR → Extractor           │  │
│  │  截图      检测     识别    提取                 │  │
│  └──────────────────────────────────────────────────┘  │
│                         ⬇️                              │
│  ┌──────────────────────────────────────────────────┐  │
│  │         技能系统 (技能执行)                       │  │
│  │  Registry → Executor → Evaluator                │  │
│  │  注册      执行      评估                        │  │
│  └──────────────────────────────────────────────────┘  │
│                         ⬇️                              │
│  ┌──────────────────────────────────────────────────┐  │
│  │         世界状态 (状态管理)                       │  │
│  │  GraphManager → StateNode → ActionEdge          │  │
│  │  图谱管理    状态节点   动作边                    │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

---

## 3️⃣ 支撑系统 (Others / Support System)

### 3.1 统一架构模块

#### 🔧 统一模块 (core/unified_*)

**文件数**: 5 个  
**核心职责**: 统一架构，消除重复

| 模块 | 核心功能 | 统一对象 |
|------|---------|---------|
| **[unified_engine.py](file:///E:/PROME/src/prome/core/unified_engine.py)** | 统一执行引擎 | 执行引擎 |
| **[unified_executor.py](file:///E:/PROME/src/prome/core/unified_executor.py)** | 统一技能执行器 | 技能执行 |
| **[unified_perception.py](file:///E:/PROME/src/prome/core/unified_perception.py)** | 统一感知系统 | 感知系统 |
| **[unified_memory.py](file:///E:/PROME/src/prome/core/unified_memory.py)** | 统一记忆系统 | 记忆系统 |
| **[unified_config.py](file:///E:/PROME/src/prome/core/unified_config.py)** | 统一配置系统 | 配置管理 |

**关键功能**:
- ✅ **统一执行**: 消除三个执行引擎重复
- ✅ **统一感知**: 合并 YOLO+OCR 和 LLM 视觉
- ✅ **统一记忆**: 整合短期和长期记忆
- ✅ **统一配置**: 集中配置管理
- ✅ **统一事件**: EventBus 统一事件机制

---

#### 🔧 核心基础设施 (core/)

**文件数**: 20+ 个  
**核心职责**: 基础设施，横切关注点

| 模块 | 核心功能 | 服务类型 |
|------|---------|---------|
| **[event_bus.py](file:///E:/PROME/src/prome/core/event_bus.py)** | 事件总线 | 事件通信 |
| **[schemas.py](file:///E:/PROME/src/prome/core/schemas.py)** | 数据模型 | 数据定义 |
| **[exceptions.py](file:///E:/PROME/src/prome/core/exceptions.py)** | 异常定义 | 错误处理 |
| **[config.py](file:///E:/PROME/src/prome/core/config.py)** | 配置管理 | 配置服务 |
| **[logger.py](file:///E:/PROME/src/prome/core/logger.py)** | 日志系统 | 日志服务 |
| **[task_queue.py](file:///E:/PROME/src/prome/core/task_queue.py)** | 任务队列 | 异步任务 |
| **[resource_pool.py](file:///E:/PROME/src/prome/core/resource_pool.py)** | 资源池 | 资源管理 |
| **[performance_monitor.py](file:///E:/PROME/src/prome/core/performance_monitor.py)** | 性能监控 | 性能分析 |

**关键功能**:
- ✅ **事件总线**: 全局事件通信
- ✅ **数据模型**: 统一数据结构
- ✅ **异常处理**: 统一异常体系
- ✅ **配置管理**: 应用配置
- ✅ **日志服务**: 日志记录
- ✅ **异步任务**: 任务队列管理

---

### 3.2 LLM 系统

#### 🤖 LLM 模块 (llm/)

**文件数**: 8 个  
**核心职责**: 语言模型调用与管理

| 模块 | 核心功能 | 服务能力 |
|------|---------|---------|
| **[provider.py](file:///E:/PROME/src/prome/llm/provider.py)** | LLM 提供商 | 模型调用 |
| **[cache.py](file:///E:/PROME/src/prome/llm/cache.py)** | LLM 缓存 | 响应缓存 |
| **[batch_processor.py](file:///E:/PROME/src/prome/llm/batch_processor.py)** | 批处理 | 批量调用 |
| **[environment_pool.py](file:///E:/PROME/src/prome/llm/environment_pool.py)** | 环境池 | 连接池 |
| **[quantized_embedding.py](file:///E:/PROME/src/prome/llm/quantized_embedding.py)** | 量化嵌入 | 嵌入优化 |

**关键功能**:
- ✅ **多模型支持**: 支持多个 LLM 提供商
- ✅ **响应缓存**: 减少 API 调用
- ✅ **批处理**: 批量调用优化
- ✅ **连接池**: 连接复用
- ✅ **嵌入优化**: 量化压缩

---

### 3.3 数据库系统

#### 💾 数据库模块 (database/)

**文件数**: 4 个  
**核心职责**: 数据库连接管理

| 模块 | 核心功能 | 数据库类型 |
|------|---------|---------|
| **[connection_pool.py](file:///E:/PROME/src/prome/database/connection_pool.py)** | 连接池 | 通用连接池 |
| **[chromadb_pool.py](file:///E:/PROME/src/prome/database/chromadb_pool.py)** | ChromaDB 池 | 向量数据库 |
| **[neo4j_pool.py](file:///E:/PROME/src/prome/database/neo4j_pool.py)** | Neo4j 池 | 图数据库 |

**关键功能**:
- ✅ **连接池**: 数据库连接管理
- ✅ **向量数据库**: ChromaDB 连接
- ✅ **图数据库**: Neo4j 连接

---

### 3.4 接口抽象层

#### 🔌 接口模块 (interfaces/)

**文件数**: 3 个  
**核心职责**: 抽象接口定义

| 模块 | 核心功能 | 接口类型 |
|------|---------|---------|
| **[memory_abc.py](file:///E:/PROME/src/prome/interfaces/memory_abc.py)** | 记忆抽象 | 记忆接口 |
| **[skill_abc.py](file:///E:/PROME/src/prome/interfaces/skill_abc.py)** | 技能抽象 | 技能接口 |
| **[sandbox_abc.py](file:///E:/PROME/src/prome/interfaces/sandbox_abc.py)** | 沙盒抽象 | 沙盒接口 |

**关键功能**:
- ✅ **依赖倒置**: 定义抽象接口
- ✅ **模块解耦**: 降低模块耦合
- ✅ **易于扩展**: 支持插件化

---

### 3.5 Agent 应用模块

#### 🖥️ Agent 应用 (agent_app/)

**文件数**: 30+ 个  
**核心职责**: 用户界面与应用

| 子模块 | 文件数 | 核心功能 | 应用类型 |
|-------|-------|---------|---------|
| **[gui/](file:///E:/PROME/src/prome/agent_app/gui/app.py)** | 5 | GUI 桌面应用 | 图形界面 |
| **[cli/](file:///E:/PROME/src/prome/agent_app/cli/main.py)** | 4 | CLI 命令行 | 命令行界面 |
| **[core/](file:///E:/PROME/src/prome/agent_app/core/workflow_engine.py)** | 5 | 工作流引擎 | 核心逻辑 |
| **[reasoning/](file:///E:/PROME/src/prome/agent_app/reasoning/model_client.py)** | 3 | 推理客户端 | 推理服务 |
| **[vision/](file:///E:/PROME/src/prome/agent_app/vision/screen_capture.py)** | 3 | 视觉服务 | 视觉处理 |
| **[control/](file:///E:/PROME/src/prome/agent_app/control/executor.py)** | 3 | 执行控制 | 控制服务 |
| **[feedback/](file:///E:/PROME/src/prome/agent_app/feedback/presenter.py)** | 3 | 反馈展示 | 反馈服务 |
| **[input/](file:///E:/PROME/src/prome/agent_app/input/parser.py)** | 4 | 输入解析 | 输入服务 |
| **[monitor/](file:///E:/PROME/src/prome/agent_app/monitor/logger.py)** | 4 | 监控日志 | 监控服务 |

**关键功能**:
- ✅ **GUI 应用**: 桌面图形界面
- ✅ **CLI 应用**: 命令行界面
- ✅ **工作流引擎**: 任务工作流管理
- ✅ **推理服务**: LLM 推理
- ✅ **视觉服务**: 屏幕分析
- ✅ **监控服务**: 执行监控

---

### 3.6 管理后台

#### 🛠️ 管理后台 (admin/)

**文件数**: 10 个  
**核心职责**: 后台管理与工具

| 模块 | 核心功能 | 管理类型 |
|------|---------|---------|
| **[app.py](file:///E:/PROME/src/prome/admin/app.py)** | 管理应用 | Web 后台 |
| **[yolo_studio.py](file:///E:/PROME/src/prome/admin/yolo_studio.py)** | YOLO 工作室 | 标注工具 |
| **[yolo_trainer.py](file:///E:/PROME/src/prome/admin/yolo_trainer.py)** | YOLO 训练 | 模型训练 |
| **[vault.py](file:///E:/PROME/src/prome/admin/vault.py)** | 知识库 | 数据存储 |
| **[tasks.py](file:///E:/PROME/src/prome/admin/tasks.py)** | 任务管理 | 任务调度 |

**关键功能**:
- ✅ **Web 后台**: 管理界面
- ✅ **YOLO 标注**: 数据标注工具
- ✅ **模型训练**: YOLO 训练
- ✅ **知识库**: 数据存储管理
- ✅ **任务调度**: 后台任务

---

### 3.7 其他支撑模块

#### 🔌 适配器 (adapter/)

**文件数**: 2 个  
**核心职责**: 兼容层

| 模块 | 核心功能 | 兼容对象 |
|------|---------|---------|
| **[claw_compat.py](file:///E:/PROME/src/prome/adapter/claw_compat.py)** | Claw 兼容 | 旧接口兼容 |

---

#### 📋 任务系统 (tasks/)

**文件数**: 2 个  
**核心职责**: 任务管理

| 模块 | 核心功能 | 任务类型 |
|------|---------|---------|
| **[web_learning_task.py](file:///E:/PROME/src/prome/tasks/web_learning_task.py)** | Web 学习任务 | 学习任务 |

---

#### 🏗️ 元控制器 (meta/)

**文件数**: 5 个  
**核心职责**: 系统编排

| 模块 | 核心功能 | 管理类型 |
|------|---------|---------|
| **[controller.py](file:///E:/PROME/src/prome/meta/controller.py)** | 元控制器 | 系统编排 |
| **[health.py](file:///E:/PROME/src/prome/meta/health.py)** | 健康检查 | 健康监控 |
| **[shutdown.py](file:///E:/PROME/src/prome/meta/shutdown.py)** | 关闭管理 | 关闭流程 |

---

#### 📐 基础模块 (foundation/)

**文件数**: 3 个  
**核心职责**: 基础数据模型

| 模块 | 核心功能 | 模型类型 |
|------|---------|---------|
| **[schemas.py](file:///E:/PROME/src/prome/foundation/schemas.py)** | 数据模型 | Pydantic 模型 |
| **[async_schemas.py](file:///E:/PROME/src/prome/foundation/async_schemas.py)** | 异步模型 | 异步数据模型 |

---

## 4️⃣ 模块归类统计

### 4.1 按维度统计

| 维度 | 模块数 | 文件数 | 占比 |
|------|-------|--------|------|
| **学习系统** | 30+ | ~40 | 35% |
| **执行系统** | 35+ | ~45 | 40% |
| **支撑系统** | 40+ | ~50 | 25% |
| **总计** | 105+ | ~135 | 100% |

### 4.2 按功能分类统计

| 功能分类 | 模块数 | 核心模块 |
|---------|-------|---------|
| **学习循环** | 7 | Inner/Middle/Outer Loop, Orchestrator |
| **知识蒸馏** | 6 | L0→L1, L1→L2, L2→L3 |
| **记忆管理** | 10 | Context RAM, VectorDB, GraphDB |
| **强化学习** | 6 | Environment, Bandit, Strategies |
| **执行引擎** | 7 | Actor, Planner, Archivist |
| **感知系统** | 9 | Capture, Detector, OCR |
| **技能管理** | 10 | Registry, Executor, SelfWriter |
| **状态管理** | 7 | GraphManager, StateNode |
| **统一架构** | 5 | Unified* 系列 |
| **LLM 系统** | 8 | Provider, Cache, Batch |
| **Agent 应用** | 30+ | GUI, CLI, WorkflowEngine |
| **基础设施** | 20+ | EventBus, Schemas, Config |

---

## 5️⃣ 模块协作关系

### 5.1 学习与执行协作

```
┌─────────────────────────────────────────────────────────┐
│              学习 - 执行协作流程                        │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  执行系统 (Execution)                                   │
│  ┌──────────┐                                          │
│  │  感知    │ 环境感知                                 │
│  └──────────┘                                          │
│       ↓                                                 │
│  ┌──────────┐                                          │
│  │  三脑    │ 实时交互                                 │
│  └──────────┘                                          │
│       ↓                                                 │
│  ┌──────────┐                                          │
│  │  技能    │ 技能执行                                 │
│  └──────────┘                                          │
│       ↓                                                 │
│  学习系统 (Learning)                                    │
│  ┌──────────┐                                          │
│  │  Inner   │ 执行中学习                               │
│  └──────────┘                                          │
│       ↓ 失败                                          │
│  ┌──────────┐                                          │
│  │  Middle  │ 反思中学习                               │
│  └──────────┘                                          │
│       ↓ 假设                                          │
│  ┌──────────┐                                          │
│  │  Outer   │ 进化中学习                               │
│  └──────────┘                                          │
│       ↓ 新技能                                        │
│  支撑系统 (Support)                                     │
│  ┌──────────┐                                          │
│  │  记忆    │ 知识存储                                 │
│  └──────────┘                                          │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 5.2 统一模块协作

```
┌─────────────────────────────────────────────────────────┐
│              统一模块协作关系                           │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │      UnifiedExecutionEngine (统一执行引擎)        │  │
│  └──────────────────────────────────────────────────┘  │
│           ⬆️ 使用                                      │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────┐  │
│  │ Unified     │  │ Unified      │  │ Unified     │  │
│  │ Skill       │  │ Perception   │  │ Memory      │  │
│  │ Executor    │  │ System       │  │ System      │  │
│  └─────────────┘  └──────────────┘  └─────────────┘  │
│           ⬆️              ⬆️               ⬆️          │
│  ┌──────────────────────────────────────────────────┐  │
│  │           底层能力模块                            │  │
│  │  - Actor / PerceptionPipeline / MemoryManager   │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

---

## 6️⃣ 总结

### 6.1 架构特点

#### 学习系统特点
- ✅ **三层循环**: Inner/Middle/Outer 完整学习闭环
- ✅ **知识蒸馏**: L0→L1→L2→L3 四层知识提炼
- ✅ **记忆支撑**: 短期 + 长期记忆三层架构
- ✅ **强化学习**: Bandit 算法 + 策略梯度

#### 执行系统特点
- ✅ **三脑架构**: Actor/Planner/Archivist 实时交互
- ✅ **感知融合**: YOLO+OCR+LLM 多模态感知
- ✅ **技能管理**: 注册 - 执行 - 评估 - 生成全生命周期
- ✅ **状态追踪**: 状态图 + 动作边完整记录

#### 支撑系统特点
- ✅ **统一架构**: 6 个统一模块消除重复
- ✅ **事件驱动**: EventBus 全局事件通信
- ✅ **依赖倒置**: 抽象接口降低耦合
- ✅ **应用丰富**: GUI+CLI+Web 多界面

### 6.2 模块优势

1. **学习能力强**: 三层循环 + 蒸馏 + 强化学习
2. **执行能力强**: 三脑架构 + 统一执行引擎
3. **架构清晰**: 统一模块消除重复
4. **扩展性好**: 抽象接口 + 插件化设计
5. **可维护性高**: 职责明确 + 代码集中

### 6.3 改进建议

1. **继续推进统一**: 完成配置系统和 LLM 调用统一
2. **增强文档**: 补充统一模块使用文档
3. **性能优化**: 统一模块性能基准测试
4. **集成优化**: WorkflowEngine 与 Orchestrator 深度集成

---

**文档结束**

> 本报告由模块架构分析系统自动生成  
> 如有疑问，请联系架构团队
