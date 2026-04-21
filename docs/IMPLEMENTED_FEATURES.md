# PROME 项目已实现功能清单

> **文档类型**: Reference（参考文档）\
> **生成时间**: 2026-04-13\
> **文档版本**: v1.4\
> **维护者**: 架构团队\
> **更新频率**: 每次重大功能更新后

***

## 📋 文档目的

本文档记录 PROME 项目**已完成并可用**的功能模块，帮助团队成员：

- ✅ 快速了解现有能力
- ✅ 避免重复开发
- ✅ 正确复用已有模块
- ✅ 识别功能边界

***

## 🎯 核心能力总览

```
┌─────────────────────────────────────────────────────────┐
│              PROME 已实现功能架构图                      │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────────────┐      ┌──────────────────────┐ │
│  │   学习系统 ✅         │      │   执行系统 ✅         │ │
│  │                      │      │                      │ │
│  │  ✅ 三层循环          │      │  ✅ 三脑架构         │ │
│  │  ✅ 知识蒸馏          │      │  ✅ 统一感知         │ │
│  │  ✅ 记忆管理          │      │  ✅ 统一执行         │ │
│  │  ✅ 强化学习          │      │  ✅ 技能系统         │ │
│  │  ✅ 浏览器学习        │      │  ✅ 世界状态         │ │
│  │  ✅ 能力指导（增强）  │      │  ✅ 会谈决策（极简） │ │
│  └──────────────────────┘      └──────────────────────┘ │
│                                                         │
│  ┌───────────────────────────────────────────────────┐ │
│  │              支撑系统 ✅                           │ │
│  │                                                   │ │
│  │  ✅ 统一架构 (6 个 Unified 模块)                   │ │
│  │  ✅ LLM 系统                                        │ │
│  │  ✅ 核心基础设施                                   │ │
│  │  ✅ Agent 应用 (GUI/CLI)                           │ │
│  │  ✅ 管理后台                                       │ │
│  └───────────────────────────────────────────────────┘ │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

***

## 1️⃣ 学习系统 (Learning System)

### ✅ 1.1 三层循环模块

**模块路径**: `src/prome/loops/`\
**实现状态**: ✅ **已完成并集成**

| 功能                  | 文件                                                                                      | 状态   | 说明              |
| ------------------- | --------------------------------------------------------------------------------------- | ---- | --------------- |
| **Inner Loop**      | [`inner.py`](file:///E:/PROME/src/prome/loops/inner.py)                                 | ✅ 完成 | 任务执行学习，ReAct 模式 |
| **Middle Loop**     | [`middle.py`](file:///E:/PROME/src/prome/loops/middle.py)                               | ✅ 完成 | 失败分析反思          |
| **Enhanced Middle** | [`enhanced_middle_loop.py`](file:///E:/PROME/src/prome/loops/enhanced_middle_loop.py)   | ✅ 完成 | 增强的 Middle Loop |
| **Outer Loop**      | [`outer.py`](file:///E:/PROME/src/prome/loops/outer.py)                                 | ✅ 完成 | 技能进化创新（增强版）     |
| **编排器**             | [`orchestrator.py`](file:///E:/PROME/src/prome/loops/orchestrator.py)                   | ✅ 完成 | 三层循环编排          |
| **LangChain 代理**    | [`langchain_react_agent.py`](file:///E:/PROME/src/prome/loops/langchain_react_agent.py) | ✅ 完成 | 替代方案            |
| **学习策略选择器**         | [`outer.py`](file:///E:/PROME/src/prome/loops/outer.py)                                 | ✅ 完成 | 基于规则选择学习策略      |
| **策略效果追踪器**         | [`outer.py`](file:///E:/PROME/src/prome/loops/outer.py)                                 | ✅ 完成 | 记录策略使用效果        |

**核心能力**:

- ✅ **Inner Loop**: 通过 ReAct 模式逐步执行任务并学习
- ✅ **Middle Loop**: 分析失败案例，生成改进假设
- ✅ **Outer Loop**: 在沙盒中验证假设，生成新技能（增强版支持学习策略选择）
- ✅ **编排器**: 自动编排三层循环流程
- ✅ **学习策略选择**: 基于任务类型自动选择最优学习策略
- ✅ **策略效果追踪**: 记录策略使用情况，为数据驱动优化做准备

**使用示例**:

```python
from prome.loops import ThreeLoopOrchestrator, UnifiedMemorySystem, UnifiedSkillExecutor

orchestrator = ThreeLoopOrchestrator(
    memory=UnifiedMemorySystem(),
    skill_executor=UnifiedSkillExecutor(),
    llm_provider=llm,
    max_loop_cycles=5
)

result = await orchestrator.run_task(initial_state, goal)
```

**⚠️ 避免重复**:

- ❌ 不要重新实现任务执行循环
- ❌ 不要重新实现失败分析逻辑
- ❌ 不要重新实现技能生成流程

***

### ✅ 1.2 蒸馏系统

**模块路径**: `src/prome/distillation/`\
**实现状态**: ✅ **已完成并集成**

| 功能           | 文件                                                                   | 状态   | 说明         |
| ------------ | -------------------------------------------------------------------- | ---- | ---------- |
| **蒸馏引擎**     | [`engine.py`](file:///E:/PROME/src/prome/distillation/engine.py)     | ✅ 完成 | 总体协调       |
| **L0→L1 蒸馏** | [`l0_to_l1.py`](file:///E:/PROME/src/prome/distillation/l0_to_l1.py) | ✅ 完成 | 事实→经验（增强版） |
| **L1→L2 蒸馏** | [`l1_to_l2.py`](file:///E:/PROME/src/prome/distillation/l1_to_l2.py) | ✅ 完成 | 经验→模式      |
| **L2→L3 蒸馏** | [`l2_to_l3.py`](file:///E:/PROME/src/prome/distillation/l2_to_l3.py) | ✅ 完成 | 模式→原则      |
| **协议定义**     | [`protocol.py`](file:///E:/PROME/src/prome/distillation/protocol.py) | ✅ 完成 | 接口抽象       |

**核心能力**:

- ✅ **L0→L1**: 从原始执行日志提炼经验教训（增强版支持失败模式提取和最佳实践生成）
- ✅ **L1→L2**: 从经验提炼通用模式
- ✅ **L2→L3**: 从模式提炼抽象原则
- ✅ **事件触发**: 基于 EventBus 自动触发蒸馏
- ✅ **失败分析**: 从失败日志中提取应避免的错误模式
- ✅ **最佳实践**: 从成功案例中生成最佳实践建议

**知识层次**:

```
L0: 原始事实 (Facts)
    ↓ 蒸馏 (L0→L1)
L1: 经验教训 (Lessons)
    ↓ 蒸馏 (L1→L2)
L2: 通用模式 (Patterns)
    ↓ 蒸馏 (L2→L3)
L3: 抽象原则 (Principles)
```

**⚠️ 避免重复**:

- ❌ 不要重新实现知识提炼逻辑
- ❌ 不要重新实现蒸馏触发机制

***

### ✅ 1.3 记忆系统

**模块路径**: `src/prome/memory/`\
**实现状态**: ✅ **已完成并集成**

| 功能              | 文件                                                                             | 状态   | 说明        |
| --------------- | ------------------------------------------------------------------------------ | ---- | --------- |
| **统一记忆**        | [`unified_memory.py`](file:///E:/PROME/src/prome/core/unified_memory.py)       | ✅ 完成 | 统一接口      |
| **记忆管理器**       | [`manager.py`](file:///E:/PROME/src/prome/memory/manager.py)                   | ✅ 完成 | 核心管理      |
| **Context RAM** | [`context_ram.py`](file:///E:/PROME/src/prome/memory/context_ram.py)           | ✅ 完成 | 短期记忆      |
| **VectorDB**    | [`vector_db.py`](file:///E:/PROME/src/prome/memory/vector_db.py)               | ✅ 完成 | 向量检索      |
| **ChromaDB**    | [`chroma_vector_db.py`](file:///E:/PROME/src/prome/memory/chroma_vector_db.py) | ✅ 完成 | Chroma 实现 |
| **GraphDB**     | [`graph_db.py`](file:///E:/PROME/src/prome/memory/graph_db.py)                 | ✅ 完成 | 图谱检索      |
| **因果链**         | [`causal_chain.py`](file:///E:/PROME/src/prome/memory/causal_chain.py)         | ✅ 完成 | 因果推理      |

**核心能力**:

- ✅ **三层记忆**: L1 短期 + L2 语义 + L3 关系
- ✅ **错误案例存储**: 供 Middle Loop 检索
- ✅ **成功案例存储**: 供参考学习
- ✅ **假设管理**: 追踪假设状态
- ✅ **向量检索**: 相似度搜索
- ✅ **图谱查询**: 关系追踪

**使用示例**:

```python
from prome.core import UnifiedMemorySystem
from prome.foundation import ExecutionLog

memory = UnifiedMemorySystem()

# 存储日志
memory.store_log(execution_log)

# 检索上下文
context = memory.retrieve_context(current_state, top_k=5)

# 检索相似错误
errors = memory.retrieve_similar_errors("click failed", limit=5)
```

**⚠️ 避免重复**:

- ❌ 不要重新实现记忆存储逻辑
- ❌ 不要重新实现向量检索
- ❌ 不要重新实现图谱查询

***

### ✅ 1.4 强化学习模块

**模块路径**: `src/prome/rl/`\
**实现状态**: ✅ **已完成**

| 功能        | 文件                                                                             | 状态   | 说明   |
| --------- | ------------------------------------------------------------------------------ | ---- | ---- |
| **RL 环境** | [`environment.py`](file:///E:/PROME/src/prome/rl/environment.py)               | ✅ 完成 | 环境模拟 |
| **动作策略**  | [`action_strategies.py`](file:///E:/PROME/src/prome/rl/action_strategies.py)   | ✅ 完成 | 策略学习 |
| **假设学习器** | [`hypothesis_learner.py`](file:///E:/PROME/src/prome/rl/hypothesis_learner.py) | ✅ 完成 | 假设验证 |
| **集成模块**  | [`integration.py`](file:///E:/PROME/src/prome/rl/integration.py)               | ✅ 完成 | 系统集成 |
| **可视化**   | [`visualization.py`](file:///E:/PROME/src/prome/rl/visualization.py)           | ✅ 完成 | 训练监控 |

**核心能力**:

- ✅ **Bandit 算法**: 探索 - 利用平衡
- ✅ **策略梯度**: 动作策略优化
- ✅ **假设学习**: 基于假设的强化学习
- ✅ **可视化**: 训练过程监控

**⚠️ 避免重复**:

- ❌ 不要重新实现 RL 算法
- ❌ 不要重新实现策略优化逻辑

***

### ✅ 1.5 浏览器学习

**模块路径**: `src/prome/browser/`\
**实现状态**: ✅ **已完成**

| 功能       | 文件                                                              | 状态   | 说明   |
| -------- | --------------------------------------------------------------- | ---- | ---- |
| **网页学习** | [`learning.py`](file:///E:/PROME/src/prome/browser/learning.py) | ✅ 完成 | 教程抓取 |

**核心能力**:

- ✅ **教程抓取**: 从网页提取教程
- ✅ **步骤解析**: 解析教程步骤
- ✅ **技能生成**: 转化为可执行技能

**⚠️ 避免重复**:

- ❌ 不要重新实现网页抓取逻辑

***

### ✅ 1.6 能力指导系统（增强版 - 不确定性感知）

**模块路径**: `src/prome/brains/`, `src/prome/loops/`, `src/prome/core/`\
**实现状态**: ✅ **第二阶段已完成（2026-04-16）**

| 功能        | 文件                                                                                   | 状态   | 说明                  |
| --------- | ------------------------------------------------------------------------------------ | ---- | ------------------- |
| **能力评估器** | [`capability_assessor.py`](file:///E:/PROME/src/prome/brains/capability_assessor.py) | ✅ 增强 | 评估任务能力匹配度（新增不确定性感知） |
| **失败追踪器** | [`failure_tracker.py`](file:///E:/PROME/src/prome/brains/failure_tracker.py)         | ✅ 增强 | 追踪失败次数（新增趋势分析）      |
| **学习触发器** | [`planner.py`](file:///E:/PROME/src/prome/brains/planner.py)                         | ✅ 增强 | 事不过三原则触发（新增不确定性触发）  |
| **策略选择器** | [`outer.py`](file:///E:/PROME/src/prome/loops/outer.py)                              | ✅ 完成 | 基于规则选择策略            |
| **配置管理**  | [`unified_config.py`](file:///E:/PROME/src/prome/core/unified_config.py)             | ✅ 完成 | 能力指导配置              |

**核心能力**:

- ✅ **能力评估**: 综合评分 = 0.4×技能匹配 + 0.4×历史成功率 + 0.2×知识覆盖度
- ✅ **不确定性计算**: 基于维度间不一致性估计不确定性（0-1）
- ✅ **数据充分性**: 基于历史数据量估计数据是否充分
- ✅ **能力边界检测**: 识别不确定区域和超出能力边界的任务
- ✅ **置信区间**: 基于不确定性计算评分置信区间
- ✅ **失败追踪**: 记录每次失败，支持"事不过三"触发机制
- ✅ **失败趋势分析**: 检测失败是否在加速（可能暗示能力边界）
- ✅ **学习触发**: 基于失败次数、置信度、不确定性、能力边界四种触发方式
- ✅ **冷却机制**: 5 分钟冷却期避免频繁触发
- ✅ **配置化**: 所有阈值和权重可配置

**新增字段**:

```python
# CapabilityAssessment 数据类新增字段
uncertainty: float = 0.0                    # 总不确定性 (0-1)
data_sufficiency: float = 1.0               # 数据充分性 (0-1)
confidence_interval: Tuple[float, float]    # 置信区间
is_near_boundary: bool = False              # 是否接近能力边界
boundary_description: Optional[str] = None  # 边界描述
```

**使用示例**:

```python
from prome.brains import Planner, CapabilityAssessor, FailureTracker
from prome.core import UnifiedMemorySystem

# 初始化组件
memory = UnifiedMemorySystem()
assessor = CapabilityAssessor(memory)
tracker = FailureTracker(memory)
planner = Planner(store, capability_assessor=assessor, failure_tracker=tracker)

# 分析任务（自动评估能力，包含不确定性感知）
result = await planner.analyze_task(task)

if result['should_learn']:
    print(f"触发学习：{result['learning_reason']}")
    print(f"能力评分：{result['capability_score']}")
    print(f"不确定性：{result['uncertainty']}")
    print(f"数据充分性：{result['data_sufficiency']}")
    print(f"接近能力边界：{result['is_near_boundary']}")

# 记录失败
planner.record_failure(task_id, "API timeout")

# 记录成功
planner.record_success(task_id)
```

**⚠️ 避免重复**:

- ❌ 不要重新实现能力评估逻辑
- ❌ 不要重新实现失败追踪逻辑
- ❌ 不要重新实现学习触发机制

***

### ✅ 1.7 验证机制（阶段0 - 基础定义）

**模块路径**: `src/prome/core/`, `src/prome/brains/planner.py`, `src/prome/loops/inner.py`\
**实现状态**: ✅ **阶段0已完成（2026-04-16）**

| 功能          | 文件                                                                           | 状态   | 说明           |
| ----------- | ---------------------------------------------------------------------------- | ---- | ------------ |
| **预期结果数据类** | [`expected_outcome.py`](file:///E:/PROME/src/prome/core/expected_outcome.py) | ✅ 完成 | 结构化预期结果定义    |
| **验证类型推断**  | [`planner.py`](file:///E:/PROME/src/prome/brains/planner.py)                 | ✅ 完成 | 基于规则自动推断验证类型 |
| **格式兼容层**   | [`inner.py`](file:///E:/PROME/src/prome/loops/inner.py)                      | ✅ 完成 | 新旧格式兼容转换     |

**核心能力**:

- ✅ **结构化定义**: `ExpectedOutcome` 数据类，支持描述、验证类型、条件列表
- ✅ **验证类型**: `skip`（跳过）、`visual`（视觉验证）、`state`（状态验证）、`custom`（自定义验证）
- ✅ **自动推断**: 基于动作关键词自动推断验证类型
- ✅ **向后兼容**: 支持字符串、字典、对象多种格式

**使用示例**:

```python
from prome.core.expected_outcome import ExpectedOutcome
from prome.brains.planner import infer_verification_type, Planner

# 直接构造
outcome = ExpectedOutcome    description="文件下载完成",
    verification_type="state",
    conditions=[{"type": "file_exists", "path": "report.pdf"}]
)

# 从字符串构造（向后兼容）
outcome = ExpectedOutcome.from_string("文件下载成功")

# 自动推断验证类型
v_type = infer_verification_type("打开文件")  # 返回 "state"
v_type = infer_verification_type("点击按钮")  # 返回 "visual"

# Planner 生成 ExpectedOutcome
outcome = Planner.generate_expected_outcome(
    action_description="下载文件",
    description="文件已保存到下载目录"
)
```

**验证类型判定规则**:

```python
VERIFICATION_RULES = [
    (["打开", "创建", "下载", "保存", "生成"], "state"),    # 文件/数据操作
    (["点击", "选择", "输入", "滚动", "拖拽"], "visual"),   # UI交互操作
    (["设置", "配置", "修改", "切换"], "skip"),             # 确定性配置操作
    (["等待", "延迟", "暂停"], "skip"),                     # 时间操作
]
```

**⚠️ 避免重复**:

- ❌ 不要重新实现预期结果数据结构
- ❌ 不要重新实现验证类型推断逻辑
- ❌ 不要重新实现格式兼容转换

***

### ✅ 1.8 询问功能（阶段0 - 基础设施）

**模块路径**: `src/prome/brains/`, `src/prome/core/`, `src/prome/loops/`, `src/prome/foundation/`\
**实现状态**: ✅ **阶段0已完成（2026-04-16）**

| 功能         | 文件                                                                       | 状态    | 说明                         |
| ---------- | ------------------------------------------------------------------------ | ----- | -------------------------- |
| **询问事件类型** | [`event_bus.py`](file:///E:/PROME/src/prome/core/event_bus.py)           | ✅ 完成  | 扩展UnifiedEventBus新增6种询问事件  |
| **询问溯源字段** | [`schemas.py`](file:///E:/PROME/src/prome/foundation/schemas.py)         | ✅ 完成  | 增强ExecutionLog schema      |
| **询问配置项**  | [`unified_config.py`](file:///E:/PROME/src/prome/core/unified_config.py) | ✅ 完成  | 更新CapabilityGuidanceConfig |
| **自适应调度器** | `inquiry_scheduler.py`                                                   | 📋 规划 | 自适应询问调度                    |
| **指导评估器**  | `guidance_evaluator.py`                                                  | 📋 规划 | 分层评估体系                     |
| **疑惑快照**   | `doubt_snapshot.py`                                                      | 📋 规划 | 上下文快照与恢复                   |
| **源感知蒸馏**  | `source_aware.py`                                                        | 📋 规划 | 知识蒸馏源感知扩展                  |

**核心能力**（阶段0已完成）:

- ✅ **事件总线扩展**: 新增6种询问事件类型
  - `INQUIRY_DETECTED` - 疑惑检测到
  - `INQUIRY_PRIORITIZED` - 疑惑已优先级排序
  - `INQUIRY_PRESENTED` - 询问已展示给用户
  - `INQUIRY_ANSWERED` - 用户已回答
  - `INQUIRY_EVALUATED` - 回答已评估
  - `INQUIRY_INTEGRATED` - 回答已融入知识
- ✅ **ExecutionLog增强**: 新增5个询问溯源字段
  - `inquiry_context` - 询问上下文
  - `guidance_source` - 指导来源（AUTONOMOUS/USER/HYBRID）
  - `user_guidance` - 用户指导详情
  - `guidance_confidence` - 对指导来源的置信度
  - `comparative_analysis` - 自主方案与用户指导的对比分析
- ✅ **配置系统扩展**: 新增5个询问配置项
  - `enable_inquiry` - 启用询问功能（默认 True）
  - `inquiry_uncertainty_threshold` - 询问触发不确定性阈值（默认 0.4）
  - `inquiry_data_sufficiency_threshold` - 询问数据充分性阈值（默认 0.3）
  - `inquiry_max_retries` - 最大重试次数（默认 3）
  - `inquiry_cooldown_period` - 询问冷却时间（秒，默认 300）

**阶段0验收标准**:

- ✅ 所有新事件类型可正常发布/订阅
- ✅ 与现有18种事件无冲突
- ✅ 新字段可选，向后兼容
- ✅ 旧日志格式仍正常加载
- ✅ 新配置项可正常加载
- ✅ 默认值合理
- ✅ 代码通过语法验证

**后续规划**:

- 📋 阶段1: 核心功能集成（2-3周）
- 📋 阶段2: 智能调度与评估（4-6周）
- 📋 阶段3: 深度优化（8-12周）

**⚠️ 避免重复**:

- ❌ 不要独立新建DoubtDetector模块（与CapabilityAssessor重叠）
- ❌ 不要同步阻塞UserInterface（破坏时间契约）
- ❌ 不要新建独立日志系统（导致数据碎片化）

***

## 2️⃣ 执行系统 (Execution System)

### ✅ 2.1 三脑架构

**模块路径**: `src/prome/brains/`\
**实现状态**: ✅ **已完成并集成**

| 功能            | 文件                                                                                   | 状态   | 说明                                                     |
| ------------- | ------------------------------------------------------------------------------------ | ---- | ------------------------------------------------------ |
| **Actor**     | [`actor.py`](file:///E:/PROME/src/prome/brains/actor.py)                             | ✅ 完成 | 执行者——通过MouseProtocol执行click/type/scroll/wait底层操作，带重试机制 |
| **Planner**   | [`planner.py`](file:///E:/PROME/src/prome/brains/planner.py)                         | ✅ 完成 | UCB动作选择器——基于图数据库选择最优动作边，集成能力评估与学习触发                    |
| **Archivist** | [`archivist.py`](file:///E:/PROME/src/prome/brains/archivist.py)                     | ✅ 完成 | 事实提取器——通过LLM从执行结果中提取客观事实，生成L0日志，过滤推测性内容                |
| **鼠标适配**      | [`mouse_adapter.py`](file:///E:/PROME/src/prome/brains/mouse_adapter.py)             | ✅ 完成 | 硬件适配                                                   |
| **协议定义**      | [`protocols.py`](file:///E:/PROME/src/prome/brains/protocols.py)                     | ✅ 完成 | 接口抽象                                                   |
| **能力评估器**     | [`capability_assessor.py`](file:///E:/PROME/src/prome/brains/capability_assessor.py) | ✅ 增强 | 能力评估（含不确定性感知）                                          |
| **失败追踪器**     | [`failure_tracker.py`](file:///E:/PROME/src/prome/brains/failure_tracker.py)         | ✅ 增强 | 失败追踪（含趋势分析）                                            |

**核心能力**:

- ✅ **Actor**: 执行点击、输入、滚动等底层操作
- ✅ **Planner**: UCB 算法选择动作（增强版支持能力评估和学习触发）
- ✅ **Archivist**: LLM 提取事实，生成 L0 日志
- ✅ **重试机制**: 自动重试失败操作
- ✅ **异步执行**: 支持异步操作
- ✅ **能力评估**: 评估任务所需技能与现有技能匹配度
- ✅ **不确定性感知**: 评估能力评分的不确定性，识别能力边界
- ✅ **失败追踪**: 追踪失败次数，实现"事不过三"原则
- ✅ **失败趋势分析**: 检测失败是否在加速
- ✅ **学习触发**: 基于失败次数、置信度、不确定性、能力边界自动触发学习

**使用示例**:

```python
from prome.brains import Actor, Planner, Archivist
from prome.brains.mouse_adapter import PyAutoGUIMouseAdapter

mouse = PyAutoGUIMouseAdapter()
actor = Actor(mouse)
planner = Planner(graph)
archivist = Archivist(store, llm)

# 选择动作
edge = await planner.select(graph, state_id)

# 执行动作
result = await actor.execute(edge)

# 记录事实
await archivist.observe(state, result)
```

**⚠️ 避免重复**:

- ❌ 不要重新实现底层操作执行
- ❌ 不要重新实现 UCB 规划算法
- ❌ 不要重新实现事实记录逻辑

***

### ✅ 2.2 统一感知系统

**模块路径**: `src/prome/core/unified_perception.py`\
**实现状态**: ✅ **已完成并集成**

| 功能          | 状态   | 说明               |
| ----------- | ---- | ---------------- |
| **YOLO 检测** | ✅ 完成 | 目标检测             |
| **OCR 识别**  | ✅ 完成 | 文字识别 (PaddleOCR) |
| **LLM 视觉**  | ✅ 完成 | LLM 分析           |
| **混合模式**    | ✅ 完成 | YOLO+OCR+LLM     |
| **降级模式**    | ✅ 完成 | 仅 OCR            |

**感知模式**:

```python
from prome.core import UnifiedPerceptionSystem, PerceptionMode

# 模式 1: YOLO_OCR (默认)
perception = UnifiedPerceptionSystem(mode=PerceptionMode.YOLO_OCR)

# 模式 2: LLM 视觉
perception = UnifiedPerceptionSystem(mode=PerceptionMode.LLM)

# 模式 3: 混合模式
perception = UnifiedPerceptionSystem(mode=PerceptionMode.HYBRID)

# 模式 4: 降级模式
perception = UnifiedPerceptionSystem(mode=PerceptionMode.FALLBACK)
```

**核心能力**:

- ✅ **屏幕捕获**: 支持区域截图
- ✅ **YOLO 检测**: UI 元素识别 (YOLOv8)
- ✅ **OCR 识别**: 文字内容提取 (PaddleOCR)
- ✅ **LLM 视觉**: 多模态大模型分析
- ✅ **元素合并**: 合并检测结果
- ✅ **状态构建**: 生成 State 对象
- ✅ **缓存机制**: 避免重复处理

**使用示例**:

```python
from prome.core import UnifiedPerceptionSystem, PerceptionMode

perception = UnifiedPerceptionSystem(mode=PerceptionMode.YOLO_OCR)
await perception.warmup()

# 感知
result = await perception.perceive(region={"x": 0, "y": 0, "width": 100, "height": 100})

# 获取元素
elements = result.elements
state_id = result.state_id
```

**⚠️ 避免重复**:

- ❌ 不要重新实现屏幕截图
- ❌ 不要重新实现 YOLO 检测
- ❌ 不要重新实现 OCR 识别
- ❌ 不要重新实现元素合并逻辑

***

### ✅ 2.3 统一技能执行器

**模块路径**: `src/prome/core/unified_executor.py`\
**实现状态**: ✅ **已完成并集成**

| 功能         | 状态   | 说明                     |
| ---------- | ---- | ---------------------- |
| **底层操作执行** | ✅ 完成 | Actor 执行               |
| **高级技能执行** | ✅ 完成 | SkillRegistry          |
| **重试机制**   | ✅ 完成 | 自动重试                   |
| **同步/异步**  | ✅ 完成 | 双模式支持                  |
| **特殊步骤**   | ✅ 完成 | capture/analyze/report |

**核心能力**:

- ✅ **统一执行**: 所有技能统一入口
- ✅ **底层操作**: click/type/scroll/wait 等
- ✅ **高级技能**: 动态注册的技能
- ✅ **重试机制**: 失败自动重试
- ✅ **执行统计**: 记录执行时间、重试次数

**使用示例**:

```python
from prome.core import UnifiedSkillExecutor
from prome.foundation import Action

executor = UnifiedSkillExecutor(actor=actor)

# 异步执行
result = await executor.execute(action, from_state_id="state_123")

# 同步执行
result = executor.execute_sync(action, from_state_id="state_123")

# 检查是否成功
if result["success"]:
    print(f"执行成功：{result['message']}")
else:
    print(f"执行失败：{result['message']}")
```

**⚠️ 避免重复**:

- ❌ 不要重新实现技能执行逻辑
- ❌ 不要重新实现重试机制
- ❌ 不要重新实现底层操作调用

***

### ✅ 2.4 技能系统

**模块路径**: `src/prome/skills/`\
**实现状态**: ✅ **已完成并集成**

| 功能         | 文件                                                                                | 状态   | 说明   |
| ---------- | --------------------------------------------------------------------------------- | ---- | ---- |
| **技能注册表**  | [`registry.py`](file:///E:/PROME/src/prome/skills/registry.py)                    | ✅ 完成 | 动态注册 |
| **技能执行器**  | [`executor.py`](file:///E:/PROME/src/prome/skills/executor.py)                    | ✅ 完成 | 技能执行 |
| **技能自写**   | [`self_writer.py`](file:///E:/PROME/src/prome/skills/self_writer.py)              | ✅ 完成 | 技能生成 |
| **技能评估**   | [`evaluator.py`](file:///E:/PROME/src/prome/skills/evaluator.py)                  | ✅ 完成 | 技能验证 |
| **技能训练**   | [`trainer.py`](file:///E:/PROME/src/prome/skills/trainer.py)                      | ✅ 完成 | 技能优化 |
| **底层操作**   | [`mock_actions.py`](file:///E:/PROME/src/prome/skills/primitives/mock_actions.py) | ✅ 完成 | 基础技能 |
| **Web 技能** | [`web_skills.py`](file:///E:/PROME/src/prome/skills/primitives/web_skills.py)     | ✅ 完成 | 网页技能 |

**核心能力**:

- ✅ **技能注册**: 动态注册/注销技能
- ✅ **技能执行**: 统一执行接口
- ✅ **技能生成**: Outer Loop 生成新技能
- ✅ **技能评估**: 沙盒验证技能
- ✅ **技能训练**: 优化技能性能
- ✅ **Web 技能**: 网页操作技能

**技能生命周期**:

```
注册 (Registry.register_skill)
    ↓
执行 (Executor.execute_skill)
    ↓
评估 (Evaluator.evaluate)
    ↓
优化 (Trainer.optimize)
    ↓
生成 (SelfWriter.write)
```

**⚠️ 避免重复**:

- ❌ 不要重新实现技能注册逻辑
- ❌ 不要重新实现技能生成流程
- ❌ 不要重新实现技能评估逻辑

***

### ✅ 2.5 沙盒系统

**模块路径**: `src/prome/sandbox/`\
**实现状态**: ✅ **已完成**

| 功能       | 文件                                                                          | 状态   | 说明   |
| -------- | --------------------------------------------------------------------------- | ---- | ---- |
| **模拟环境** | [`environment.py`](file:///E:/PROME/src/prome/sandbox/environment.py)       | ✅ 完成 | 环境模拟 |
| **模拟器**  | [`simulator.py`](file:///E:/PROME/src/prome/sandbox/simulator.py)           | ✅ 完成 | 任务模拟 |
| **物理引擎** | [`physics_engine.py`](file:///E:/PROME/src/prome/sandbox/physics_engine.py) | ✅ 完成 | 物理模拟 |

**核心能力**:

- ✅ **环境模拟**: 模拟真实环境
- ✅ **技能验证**: Outer Loop 验证新技能
- ✅ **安全测试**: 避免真实环境风险
- ✅ **物理模拟**: 2D 物理引擎

**⚠️ 避免重复**:

- ❌ 不要重新实现环境模拟逻辑
- ❌ 不要重新实现物理引擎

***

### ✅ 2.6 世界状态模块

**模块路径**: `src/prome/world_state/`\
**实现状态**: ✅ **已完成并集成**

| 功能            | 文件                                                                            | 状态   | 说明   |
| ------------- | ----------------------------------------------------------------------------- | ---- | ---- |
| **图谱管理**      | [`graph_manager.py`](file:///E:/PROME/src/prome/world_state/graph_manager.py) | ✅ 完成 | 状态图  |
| **状态节点**      | [`state_node.py`](file:///E:/PROME/src/prome/world_state/state_node.py)       | ✅ 完成 | 状态表示 |
| **动作边**       | [`action_edge.py`](file:///E:/PROME/src/prome/world_state/action_edge.py)     | ✅ 完成 | 动作追踪 |
| **SQLite 存储** | [`sqlite_store.py`](file:///E:/PROME/src/prome/world_state/sqlite_store.py)   | ✅ 完成 | 持久化  |

**核心能力**:

- ✅ **状态追踪**: 记录所有访问状态
- ✅ **动作边管理**: 记录状态转换
- ✅ **UCB 分数**: 动作质量评估
- ✅ **持久化存储**: SQLite 存储

**⚠️ 避免重复**:

- ❌ 不要重新实现状态图管理
- ❌ 不要重新实现 UCB 分数计算

***

## 3️⃣ 支撑系统 (Support System)

### ✅ 3.1 统一架构模块

**模块路径**: `src/prome/core/`\
**实现状态**: ✅ **已完成并集成**

| 功能          | 文件                                                                               | 状态   | 说明   |
| ----------- | -------------------------------------------------------------------------------- | ---- | ---- |
| **统一执行引擎**  | [`unified_engine.py`](file:///E:/PROME/src/prome/core/unified_engine.py)         | ✅ 完成 | 高层编排 |
| **统一技能执行器** | [`unified_executor.py`](file:///E:/PROME/src/prome/core/unified_executor.py)     | ✅ 完成 | 技能执行 |
| **统一感知系统**  | [`unified_perception.py`](file:///E:/PROME/src/prome/core/unified_perception.py) | ✅ 完成 | 感知系统 |
| **统一记忆系统**  | [`unified_memory.py`](file:///E:/PROME/src/prome/core/unified_memory.py)         | ✅ 完成 | 记忆系统 |
| **统一配置**    | [`unified_config.py`](file:///E:/PROME/src/prome/core/unified_config.py)         | ✅ 完成 | 配置管理 |
| **统一事件总线**  | [`event_bus.py`](file:///E:/PROME/src/prome/core/event_bus.py)                   | ✅ 完成 | 事件通信 |

**核心能力**:

- ✅ **统一执行**: 消除三个执行引擎重复
- ✅ **统一感知**: 合并 YOLO+OCR 和 LLM 视觉
- ✅ **统一记忆**: 整合短期和长期记忆
- ✅ **统一配置**: 集中配置管理
- ✅ **统一事件**: EventBus 统一事件机制

**使用示例**:

```python
from prome.core import (
    UnifiedExecutionEngine,
    UnifiedSkillExecutor,
    UnifiedPerceptionSystem,
    UnifiedMemorySystem,
    UnifiedEventBus,
    ExecutionMode
)

# 创建统一执行引擎
engine = UnifiedExecutionEngine(
    executor=UnifiedSkillExecutor(),
    perception=UnifiedPerceptionSystem(),
    memory=UnifiedMemorySystem(),
    event_bus=UnifiedEventBus(),
    mode=ExecutionMode.AUTONOMOUS
)

# 执行任务
result = await engine.run(goal="Click the button", max_iterations=20)
```

**⚠️ 避免重复**:

- ❌ 不要重新实现执行引擎
- ❌ 不要重新实现感知系统
- ❌ 不要重新实现记忆系统
- ❌ 不要重新实现配置管理
- ❌ 不要重新实现事件总线

***

### ✅ 3.2 LLM 系统

**模块路径**: `src/prome/llm/`\
**实现状态**: ✅ **已完成**

| 功能          | 文件                                                                                | 状态   | 说明   |
| ----------- | --------------------------------------------------------------------------------- | ---- | ---- |
| **LLM 提供商** | [`provider.py`](file:///E:/PROME/src/prome/llm/provider.py)                       | ✅ 完成 | 模型调用 |
| **LLM 缓存**  | [`cache.py`](file:///E:/PROME/src/prome/llm/cache.py)                             | ✅ 完成 | 响应缓存 |
| **批处理**     | [`batch_processor.py`](file:///E:/PROME/src/prome/llm/batch_processor.py)         | ✅ 完成 | 批量调用 |
| **环境池**     | [`environment_pool.py`](file:///E:/PROME/src/prome/llm/environment_pool.py)       | ✅ 完成 | 连接池  |
| **量化嵌入**    | [`quantized_embedding.py`](file:///E:/PROME/src/prome/llm/quantized_embedding.py) | ✅ 完成 | 嵌入优化 |

**核心能力**:

- ✅ **多模型支持**: 支持多个 LLM 提供商
- ✅ **响应缓存**: 减少 API 调用
- ✅ **批处理**: 批量调用优化
- ✅ **连接池**: 连接复用
- ✅ **嵌入优化**: 量化压缩

**⚠️ 避免重复**:

- ❌ 不要重新实现 LLM 调用逻辑
- ❌ 不要重新实现缓存机制
- ❌ 不要重新实现批处理逻辑

***

### ✅ 3.3 核心基础设施

**模块路径**: `src/prome/core/`\
**实现状态**: ✅ **已完成**

| 功能       | 文件                                                                                 | 状态   | 说明          |
| -------- | ---------------------------------------------------------------------------------- | ---- | ----------- |
| **事件总线** | [`event_bus.py`](file:///E:/PROME/src/prome/core/event_bus.py)                     | ✅ 完成 | 事件通信        |
| **数据模型** | [`schemas.py`](file:///E:/PROME/src/prome/core/schemas.py)                         | ✅ 完成 | Pydantic 模型 |
| **异常定义** | [`exceptions.py`](file:///E:/PROME/src/prome/core/exceptions.py)                   | ✅ 完成 | 异常体系        |
| **配置管理** | [`config.py`](file:///E:/PROME/src/prome/core/config.py)                           | ✅ 完成 | 应用配置        |
| **日志系统** | [`logger.py`](file:///E:/PROME/src/prome/core/logger.py)                           | ✅ 完成 | 日志服务        |
| **任务队列** | [`task_queue.py`](file:///E:/PROME/src/prome/core/task_queue.py)                   | ✅ 完成 | 异步任务        |
| **资源池**  | [`resource_pool.py`](file:///E:/PROME/src/prome/core/resource_pool.py)             | ✅ 完成 | 资源管理        |
| **性能监控** | [`performance_monitor.py`](file:///E:/PROME/src/prome/core/performance_monitor.py) | ✅ 完成 | 性能分析        |

**核心能力**:

- ✅ **事件总线**: 全局事件通信
- ✅ **数据模型**: 统一数据结构
- ✅ **异常处理**: 统一异常体系
- ✅ **配置管理**: 应用配置
- ✅ **日志服务**: 日志记录
- ✅ **异步任务**: 任务队列管理

**⚠️ 避免重复**:

- ❌ 不要重新实现事件总线
- ❌ 不要重新实现数据模型
- ❌ 不要重新实现异常体系
- ❌ 不要重新实现日志系统

***

### ✅ 3.4 Agent 应用模块

**模块路径**: `src/prome/agent_app/`\
**实现状态**: ✅ **已完成**

| 子模块        | 文件数 | 状态   | 核心功能    |
| ---------- | --- | ---- | ------- |
| **GUI 应用** | 5   | ✅ 完成 | 桌面图形界面  |
| **CLI 应用** | 4   | ✅ 完成 | 命令行界面   |
| **工作流引擎**  | 5   | ✅ 完成 | 任务工作流管理 |
| **推理服务**   | 3   | ✅ 完成 | LLM 推理  |
| **视觉服务**   | 3   | ✅ 完成 | 屏幕分析    |
| **执行控制**   | 3   | ✅ 完成 | 控制服务    |
| **反馈展示**   | 3   | ✅ 完成 | 反馈服务    |
| **输入解析**   | 4   | ✅ 完成 | 输入服务    |
| **监控日志**   | 4   | ✅ 完成 | 监控服务    |

**核心能力**:

- ✅ **GUI 应用**: 桌面图形界面
- ✅ **CLI 应用**: 命令行界面
- ✅ **工作流引擎**: 任务工作流管理
- ✅ **推理服务**: LLM 推理
- ✅ **视觉服务**: 屏幕分析
- ✅ **监控服务**: 执行监控

**⚠️ 避免重复**:

- ❌ 不要重新实现工作流引擎
- ❌ 不要重新实现推理客户端
- ❌ 不要重新实现视觉分析

***

### ✅ 3.5 管理后台

**模块路径**: `src/prome/admin/`\
**实现状态**: ✅ **已完成**

| 功能           | 文件                                                                    | 状态   | 说明     |
| ------------ | --------------------------------------------------------------------- | ---- | ------ |
| **管理应用**     | [`app.py`](file:///E:/PROME/src/prome/admin/app.py)                   | ✅ 完成 | Web 后台 |
| **YOLO 工作室** | [`yolo_studio.py`](file:///E:/PROME/src/prome/admin/yolo_studio.py)   | ✅ 完成 | 标注工具   |
| **YOLO 训练**  | [`yolo_trainer.py`](file:///E:/PROME/src/prome/admin/yolo_trainer.py) | ✅ 完成 | 模型训练   |
| **知识库**      | [`vault.py`](file:///E:/PROME/src/prome/admin/vault.py)               | ✅ 完成 | 数据存储   |
| **任务管理**     | [`tasks.py`](file:///E:/PROME/src/prome/admin/tasks.py)               | ✅ 完成 | 任务调度   |

**核心能力**:

- ✅ **Web 后台**: 管理界面
- ✅ **YOLO 标注**: 数据标注工具
- ✅ **模型训练**: YOLO 训练
- ✅ **知识库**: 数据存储管理
- ✅ **任务调度**: 后台任务

**⚠️ 避免重复**:

- ❌ 不要重新实现 YOLO 标注工具
- ❌ 不要重新实现模型训练流程

***

## 4️⃣ 功能矩阵总结

### 4.1 学习系统功能矩阵

| 功能分类      | 已实现         | 状态         | 文件数    |
| --------- | ----------- | ---------- | ------ |
| 三层循环      | ✅ 完整        | 生产可用       | 7      |
| 知识蒸馏      | ✅ 完整        | 生产可用       | 6      |
| 记忆管理      | ✅ 完整        | 生产可用       | 10     |
| 强化学习      | ✅ 完整        | 生产可用       | 6      |
| 浏览器学习     | ✅ 完整        | 生产可用       | 2      |
| 能力指导      | ✅ 第二阶段（增强版） | 生产可用       | 6      |
| **小计**    | **37+**     | **✅ 全部完成** | **37** |
| <br />    | <br />      | <br />     | <br /> |
| 询问功能（阶段0） | 3           | ✅ 阶段0完成    | 3      |

***

### 4.2 执行系统功能矩阵

| 功能分类   | 已实现    | 状态         | 文件数                     |
| ------ | ------ | ---------- | ----------------------- |
| 三脑架构   | ✅ 完整   | 生产可用       | 7                       |
| 统一感知   | ✅ 完整   | 生产可用       | 1 (核心) + 9 (perception) |
| 统一执行   | ✅ 完整   | 生产可用       | 1 (核心)                  |
| 技能系统   | ✅ 完整   | 生产可用       | 10                      |
| 沙盒系统   | ✅ 完整   | 生产可用       | 4                       |
| 世界状态   | ✅ 完整   | 生产可用       | 7                       |
| **小计** | **36** | **✅ 全部完成** | **36**                  |

***

### 4.3 支撑系统功能矩阵

| 功能分类     | 已实现     | 状态         | 文件数     |
| -------- | ------- | ---------- | ------- |
| 统一架构     | ✅ 完整    | 生产可用       | 6       |
| LLM 系统   | ✅ 完整    | 生产可用       | 8       |
| 核心设施     | ✅ 完整    | 生产可用       | 20+     |
| 数据库      | ✅ 完整    | 生产可用       | 4       |
| 接口抽象     | ✅ 完整    | 生产可用       | 3       |
| Agent 应用 | ✅ 完整    | 生产可用       | 30+     |
| 管理后台     | ✅ 完整    | 生产可用       | 10      |
| **小计**   | **81+** | **✅ 全部完成** | **81+** |

***

### 4.4 总体统计

| 系统        | 已实现功能数   | 状态       | 文件数      |
| --------- | -------- | -------- | -------- |
| 学习系统      | 37+      | ✅ 完成     | 37       |
| 验证机制（阶段0） | 3        | ✅ 完成     | 3        |
| 询问功能（阶段0） | 3        | ✅ 阶段0完成  | 3        |
| 执行系统      | 36       | ✅ 完成     | 36       |
| 支撑系统      | 81+      | ✅ 完成     | 81+      |
| **总计**    | **160+** | **✅ 完成** | **160+** |

***

## 5️⃣ 快速查找指南

### 5.1 按功能查找

#### 需要任务执行能力？

→ 使用 [`UnifiedExecutionEngine`](file:///E:/PROME/src/prome/core/unified_engine.py) 或 [`ThreeLoopOrchestrator`](file:///E:/PROME/src/prome/loops/orchestrator.py)

#### 需要感知能力？

→ 使用 [`UnifiedPerceptionSystem`](file:///E:/PROME/src/prome/core/unified_perception.py)

#### 需要技能执行？

→ 使用 [`UnifiedSkillExecutor`](file:///E:/PROME/src/prome/core/unified_executor.py)

#### 需要记忆存储？

→ 使用 [`UnifiedMemorySystem`](file:///E:/PROME/src/prome/core/unified_memory.py)

#### 需要事件通信？

→ 使用 [`UnifiedEventBus`](file:///E:/PROME/src/prome/core/event_bus.py)

#### 需要 LLM 调用？

→ 使用 [`LLMProvider`](file:///E:/PROME/src/prome/llm/provider.py)

#### 需要状态管理？

→ 使用 [`GraphManager`](file:///E:/PROME/src/prome/world_state/graph_manager.py)

#### 需要能力评估和不确定性感知？

→ 使用 [`CapabilityAssessor`](file:///E:/PROME/src/prome/brains/capability_assessor.py)

#### 需要失败追踪和趋势分析？

→ 使用 [`FailureTracker`](file:///E:/PROME/src/prome/brains/failure_tracker.py)

***

### 5.2 按模块查找

| 想了解  | 查看章节  |
| ---- | ----- |
| 学习系统 | 第 1 节 |
| 执行系统 | 第 2 节 |
| 支撑系统 | 第 3 节 |
| 功能矩阵 | 第 4 节 |
| 快速查找 | 第 5 节 |

***

## 6️⃣ 待实现功能

### 🔴 高优先级（建议开发）

| 功能           | 说明                               | 优先级 |
| ------------ | -------------------------------- | --- |
| **配置系统统一**   | 完成 UnifiedConfig 全面使用            | 高   |
| **LLM 调用统一** | 统一 LLMProvider 和 ReasoningClient | 高   |

***

### 🟡 中优先级（建议优化）

| 功能                    | 说明                                 | 优先级 |
| --------------------- | ---------------------------------- | --- |
| **WorkflowEngine 集成** | WorkflowEngine 与 Orchestrator 深度集成 | 中   |
| **性能优化**              | 统一模块性能基准测试                         | 中   |
| **文档完善**              | 补充统一模块使用文档                         | 中   |

***

### 🟢 低优先级（长期规划）

| 功能             | 说明           | 优先级 |
| -------------- | ------------ | --- |
| **分布式支持**      | 分布式记忆和计算     | 低   |
| **多 Agent 协作** | 多 Agent 协同学习 | 低   |
| **可视化增强**      | 学习过程可视化      | 低   |

***

## 7️⃣ 更新记录

| 版本   | 日期         | 更新内容                                                                            | 更新者  |
| ---- | ---------- | ------------------------------------------------------------------------------- | ---- |
| v1.0 | 2026-04-13 | 初始版本，记录所有已实现功能                                                                  | 架构团队 |
| v1.1 | 2026-04-16 | 能力指导系统增强：新增不确定性感知、数据充分性、能力边界检测、置信区间、失败趋势分析                                      | 架构团队 |
| v1.2 | 2026-04-16 | 验证机制阶段0：新增 ExpectedOutcome 数据类、验证类型推断规则、格式兼容层                                   | 架构团队 |
| v1.3 | 2026-04-16 | 询问功能阶段0：扩展事件总线新增6种询问事件、增强ExecutionLog新增5个溯源字段、更新CapabilityGuidanceConfig新增5个配置项 | 架构团队 |

***

## 📝 维护指南

### 何时更新本文档

当发生以下情况时，**必须**更新本文档：

1. ✅ 实现新功能模块
2. ✅ 重构现有模块
3. ✅ 废弃旧功能
4. ✅ 合并重复功能

### 如何更新

1. 在对应章节添加功能描述
2. 更新功能矩阵统计
3. 更新快速查找指南
4. 更新更新记录

### 文档审查

- **审查频率**: 每月一次
- **审查内容**: 功能状态、文件路径、使用示例
- **审查者**: 架构团队

***

## ⚠️ 重要提示

### 开发前必读

在开始开发新功能前，**务必**:

1. ✅ 查阅本文档，确认功能是否已实现
2. ✅ 检查相关模块路径，了解现有能力
3. ✅ 优先复用已有模块，避免重复造轮子
4. ✅ 如有疑问，咨询架构团队

### 重复开发判定

以下情况视为**重复开发**（应避免）:

- ❌ 重新实现已有的执行引擎
- ❌ 重新实现已有的感知系统
- ❌ 重新实现已有的记忆管理
- ❌ 重新实现已有的技能执行
- ❌ 重新实现已有的事件总线
- ❌ 重新实现已有的 LLM 调用

### 正确做法

**应该**:

- ✅ 复用 UnifiedExecutionEngine
- ✅ 复用 UnifiedPerceptionSystem
- ✅ 复用 UnifiedMemorySystem
- ✅ 复用 UnifiedSkillExecutor
- ✅ 复用 UnifiedEventBus
- ✅ 复用 LLMProvider

***

**文档结束**

> 本文档由架构团队维护\
> 如有疑问或建议，请联系架构团队\
> **最后更新**: 2026-04-16

