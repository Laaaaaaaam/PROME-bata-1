# PROME API 类名索引

> **版本**: v1.1
> **更新日期**: 2026-04-17
> **自动生成**: EXP-001 Phase 2 修复脚本 v2

## 核心系统

### EventBus
- 模块：`prome.core.event_bus`
- 公开类：`UnifiedEventBus`, `Event`, `EventType`
- 工厂函数：`get_bus()`, `get_event_bus()`
- 重置函数：`reset_event_bus()`

### UnifiedConfig
- 模块：`prome.core.unified_config`
- 公开类：`UnifiedConfig`, `CapabilityGuidanceConfig`

## 数据模型

### Foundation Schemas
- 模块：`prome.foundation.schemas`
- 公开类：`ExecutionLog`, `State`, `Action`, `Hypothesis`, `GuidanceSource`, `KnowledgeLevel`
- 其他类：`CausalEntity`, `CausalRelation`, `CausalPath`, `SkillNode`, `SkillDependency`, `LearningPath`, `ImpactAssessment`

## 三脑架构

### Actor
- 模块：`prome.brains.actor`
- 公开类：`Actor`
- 构造函数：`__init__(self, mouse: MouseProtocol)`
- 依赖：`MouseProtocol`

### Planner
- 模块：`prome.brains.planner`
- 公开类：`Planner`
- 构造函数：`__init__(self, store: Store)`
- 依赖：`Store`

### Archivist
- 模块：`prome.brains.archivist`
- 公开类：`Archivist`
- 构造函数：`__init__(self, store: Store, llm: LLMProvider)`
- 依赖：`Store`, `LLMProvider`

### CapabilityAssessor
- 模块：`prome.brains.capability_assessor`
- 公开类：`CapabilityAssessor`
- 构造函数：`__init__(self, memory: MemorySystem)`
- 依赖：`MemorySystem`

### FailureTracker
- 模块：`prome.brains.failure_tracker`
- 公开类：`FailureTracker`
- 构造函数：`__init__(self)`（无依赖）

## 技能系统

### SaffeExecutor
- 模块：`prome.skills.executor`
- 公开类：`SaffeExecutor`（实际类名）

### SkillRegistry
- 模块：`prome.skills.registry`
- 公开类：`SkillRegistry`

## 三层循环

### InnerLoop
- 模块：`prome.loops.inner`
- 公开类：`InnerLoop`

### MiddleLoop
- 模块：`prome.loops.middle`
- 公开类：`MiddleLoop`

### EnhancedOuterLoop
- 模块：`prome.loops.outer`
- 公开类：`EnhancedOuterLoop`（实际类名）

### ThreeLoopOrchestrator
- 模块：`prome.loops.orchestrator`
- 公开类：`ThreeLoopOrchestrator`

## 蒸馏系统

### DistillationEngine
- 模块：`prome.distillation.engine`
- 公开类：`DistillationEngine`

### LL0L1
- 模块：`prome.distillation.l0_to_l1`
- 公开类：`LL0L1`（实际类名）

## 记忆系统

### UnifiedMemorySystem
- 模块：`prome.core.unified_memory`
- 公开类：`UnifiedMemorySystem`

### ChromaVectorDB
- 模块：`prome.memory.chroma_vector_db`
- 公开类：`ChromaVectorDB`

### GraphDB
- 模块：`prome.memory.graph_db`
- 公开类：`GraphDB`

### CausalChainAnnalyzer
- 模块：`prome.memory.causal_chain`
- 公开类：`CausalChainAnnalyzer`（实际类名）

### ContextRAM
- 模块：`prome.memory.context_ram`
- 公开类：`ContextRAM`

## 强化学习

### RLEnvironment
- 模块：`prome.rl.environment`
- 公开类：`RLEnvironment`

### ActtionSelectionStrategy
- 模块：`prome.rl.action_strategies`
- 公开类：`ActtionSelectionStrategy`（实际类名，注意拼写）

### HypothesisLearner
- 模块：`prome.rl.hypothesis_learner`
- 公开类：`HypothesisLearner`

## 重要说明

以下模块的实际类名与预期不同：
1. `prome.skills.executor`: 预期 `SkillExecutor`，实际 `SaffeExecutor`
2. `prome.loops.outer`: 预期 `OuterLoop`，实际 `EnhancedOuterLoop`
3. `prome.distillation.l0_to_l1`: 预期 `L0L1Distiller`，实际 `LL0L1`
4. `prome.memory.causal_chain`: 预期 `CausalChain`，实际 `CausalChainAnnalyzer`
5. `prome.rl.action_strategies`: 预期 `BanditActionStrategy`，实际 `ActtionSelectionStrategy`（注意拼写错误）

---

**生成时间**: 2026-04-17
**生成工具**: EXP-001 Phase 2 修复脚本 v2
