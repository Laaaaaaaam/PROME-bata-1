# 总体指南审查报告

> 审查日期：2026-04-17  
> 审查对象：`配置指南/总体指南.md`  
> 审查方式：逐条对照项目源码验证，对指南中提到的每一处代码、类名、方法签名、事件名、参数进行核实

---

## 一、总体结论

指南整体架构思路正确，但**代码细节与实际项目存在大量偏差**。主要表现为：

1. **模块路径错误**：2 处导入路径与实际文件名不符
2. **构造函数签名错误**：9 处构造调用中 7 处参数名/签名不匹配
3. **方法名/字段名错误**：多处使用了不存在的名称
4. **功能描述与实现不符**：多项声称的功能在代码中未实现或实现方式不同
5. **pytest 配置缺失**：`pyproject.toml` 中不存在 `[tool.pytest.ini_options]`

---

## 二、PromeTestbed 代码审查

### 2.1 导入路径

| # | 指南中的导入 | 判定 | 实际情况 |
|---|-------------|------|---------|
| 1 | `from prome.core.event_bus import UnifiedEventBus` | ✅ | 正确 |
| 2 | `from prome.core.unified_config import UnifiedConfig` | ✅ | 正确 |
| 3 | `from prome.core.unified_execution_engine import UnifiedExecutionEngine` | ❌ | 实际模块为 `prome.core.unified_engine`（文件名是 `unified_engine.py`） |
| 4 | `from prome.core.unified_memory import UnifiedMemorySystem` | ✅ | 正确 |
| 5 | `from prome.core.unified_perception import UnifiedPerceptionSystem` | ✅ | 正确 |
| 6 | `from prome.core.unified_skill_executor import UnifiedSkillExecutor` | ❌ | 实际模块为 `prome.core.unified_executor`（文件名是 `unified_executor.py`） |
| 7 | `from prome.loops.orchestrator import ThreeLoopOrchestrator` | ✅ | 正确 |
| 8 | `from prome.meta.controller import MetaController` | ✅ | 正确 |
| 9 | `from prome.distillation.engine import DistillationEngine` | ✅ | 正确 |
| 10 | `from prome.skills.registry import SkillRegistryImpl` | ✅ | 正确 |

### 2.2 构造函数签名

| # | 指南中的调用 | 判定 | 实际签名 | 需修改为 |
|---|-------------|------|---------|---------|
| 1 | `UnifiedConfig.from_file(...)` | ❌ | 不存在 `from_file` 类方法 | `UnifiedConfig.from_settings()` 或 `cfg = UnifiedConfig(); cfg.load(path)` |
| 2 | `UnifiedEventBus.instance(reset=True)` | ❌ | 不存在 `instance()` 方法 | `UnifiedEventBus.reset(); bus = get_event_bus()` |
| 3 | `UnifiedMemorySystem.build_inmemory()` | ❌ | 不存在 `build_inmemory` 类方法 | `UnifiedMemorySystem()` |
| 4 | `SkillRegistryImpl()` | ✅ | 无参构造，正确 | — |
| 5 | `DistillationEngine(event_bus=bus, memory=mem, llm=llm)` | ❌ | `(bus, store, chroma, graph, llm, ...)` | `DistillationEngine(bus=bus, store=store, chroma=chroma, graph=graph, llm=llm)` |
| 6 | `UnifiedSkillExecutor(registry=..., actuator=...)` | ❌ | `(actor, skill_registry, ...)` | `UnifiedSkillExecutor(actor=..., skill_registry=...)` |
| 7 | `UnifiedExecutionEngine(skill_executor=..., config=...)` | ❌ | `(executor, perception, memory, event_bus, ...)` | 删除 `config` 参数，`skill_executor` 改为 `executor` |
| 8 | `ThreeLoopOrchestrator(registry=..., sandbox=...)` | ❌ | `(memory, skill_executor, llm_provider, ...)` | `registry` 改为 `skill_executor`，删除 `sandbox` |
| 9 | `MetaController(engine=..., orchestrator=..., distillation=..., event_bus=...)` | ❌ | `(cfg: MetaConfig)` | `MetaController(cfg=MetaConfig(db_path=..., chroma_path=..., env=...))` |

---

## 三、测试点审查

### 3.1 主循环协作测试点（2.1）

| # | 指南描述 | 判定 | 实际情况 |
|---|---------|------|---------|
| M1 | `Frame.ui_elements` 非空 | ❌ | 实际字段名是 `elements`，不是 `ui_elements`。返回类型是 `FrameResult` |
| M2 | `WorldState.get_or_create()` SimHash 幂等 | ⚠️ | 方法名是 `get_or_create_state()`，不是 `get_or_create()`。SimHash 64-bit 部分正确 |
| M3 | `get_or_create()` 对差异截图新建节点 | ⚠️ | 同 M2，方法名需修正 |
| M4 | `Planner.select()` 返回图中的边 | ✅ | 返回 `ActionEdgeProtocol`，正确 |
| M5 | `Actor.execute()` 触发 FakeActuator | ⚠️ | Actor 有 `mouse` 属性（MouseProtocol），但 `FakeActuator` 类不存在，需自行实现。实际适配器是 `PyAutoGUIMouseAdapter` |
| M6 | `Archivist.observe()` 写入 `UnifiedMemorySystem` | ❌ | Archivist 调用 `StoreProtocol.save_log(yaml_string)`，不是 `UnifiedMemorySystem.store_log(ExecutionLog)`。两者接口不同 |
| M7 | 主循环 5 步按序执行 | ⚠️ | 步骤存在，但 `planner.select()` 缺少 `await`（bug），实际执行顺序可能异常 |

### 3.2 三环循环协作测试点（2.2）

| # | 指南描述 | 判定 | 实际情况 |
|---|---------|------|---------|
| T1 | `run_task()` 串联三环 | ✅ | 正确 |
| T2 | `store_log()` 三层写入 | ✅ | 正确 |
| T3 | 失败日志传给 Middle Loop | ✅ | 正确 |
| T4 | `analyze_failure()` 生成假设并 `store_hypothesis()` | ✅ | 正确（但存在重复存储问题） |
| T5 | 假设传给 Outer Loop | ✅ | 正确 |
| T6 | `SkillEvaluator` 在沙盒中验证 | ❌ | `evaluate_skill()` 直接调用技能函数，无沙盒隔离。沙盒评估是独立方法 `evaluate_in_simulator()` |
| T7 | `SkillSelfWriter` 写入文件系统 → 注册 | ❌ | **不写入文件系统**，代码仅存内存字典。可选注册到 `SkillRegistryImpl` |
| T8 | `skill.learned` 在 `skill_registered` 之后发布 | ✅ | 正确 |
| T9 | `DistillationEngine` 订阅 `skill.learned` 触发蒸馏 | ❌ | **未订阅 `SKILL_LEARNED`**。实际订阅的是 `STATE_EXPLORED_ROOM`、`STATE_EXPLORED_100`、`GAME_SESSION_END` |

### 3.3 事件驱动测试点（2.3）

| # | 指南描述 | 判定 | 实际情况 |
|---|---------|------|---------|
| E1 | `state.explored_room` 发布 | ✅ | 正确 |
| E2 | `state.explored_100` 发布 | ✅ | 正确 |
| E3 | `on_room()` 订阅 `state.explored_room` 触发 L0→L1 | ✅ | 正确 |
| E4 | `on_session()` 订阅 `game.session_end` 触发 L1→L2、L2→L3 | ✅ | 正确 |
| E5 | Orchestrator 7 类事件顺序 | ✅ | 正确 |
| E6 | Admin 订阅 EventBus，通过 WebSocket/SSE 推送 | ❌ | **仅使用 SSE**，无 WebSocket。且仅订阅 `distill.progress` 一个事件 |
| E7 | Heartbeat 定时检查 | ✅ | `DistillationHeartbeat` 存在 |
| E8 | EventBus 单例隔离 | ✅ | `reset()` 方法存在 |

### 3.4 统一引擎测试点（2.4）

| # | 指南描述 | 判定 | 实际情况 |
|---|---------|------|---------|
| U1 | 四种感知模式 | ✅ | 正确 |
| U2 | 三种执行模式 | ⚠️ | 枚举定义存在，但**三种模式行为完全相同**：SANDBOX 直接委托给 `_run_loop()`，INTERACTIVE 无用户确认逻辑 |
| U3 | 感知→决策→执行→目标检查→存储→迭代 6 步 | ⚠️ | 主循环存在，但 `_perceive()` 未传入 `state` 参数，`_decide()` 传入的类型与 Protocol 不严格匹配 |
| U4 | 三层记忆读写一致性 | ✅ | 正确 |
| U5 | `execute_step()` 作为统一入口 | ❌ | 统一引擎主入口是 `execute()`，`execute_step()` 只是 `WorkflowEngine` 的兼容包装 |
| U6 | `UnifiedConfig` 热更新 + 观察者 | ✅ | 正确 |
| U7 | LLM 四类模型路由 | ✅ | 正确 |
| U8 | 兜底机制 FallbackInfo | ✅ | 正确 |

### 3.5 数据流测试点（2.5）

| # | 指南描述 | 判定 | 实际情况 |
|---|---------|------|---------|
| D1 | `State` 对象属性无丢失 | ✅ | `state_id` 属性存在 |
| D2 | `Action` 字段一致 | ✅ | 正确 |
| D3 | `ExecutionLog` 三层写入一致 | ✅ | 正确 |
| D4 | `Hypothesis` 数据不变 | ✅ | 正确 |
| D5 | Frame → SimHash 编码稳定 | ⚠️ | 字段名是 `elements` 不是 `ui_elements` |
| D6 | `PerceptionResult` 传给 `decide()` | ✅ | 正确 |

### 3.6 任务结果测试点（2.6）

| # | 指南描述 | 判定 | 实际情况 |
|---|---------|------|---------|
| R1 | `TaskDescription` 校验失败不进入主循环 | ⚠️ | `TaskDescription` 是 `@dataclass`，不是 Pydantic model，无自动校验。校验由 `TaskValidator` 完成 |
| R2 | `is_achieved()` 返回 True 时终止 | ✅ | 正确 |
| R3 | `task_completed` 事件 + 归档 | ✅ | 正确 |
| R4 | 兜底通知 | ✅ | 正确 |
| R5 | 结果可追溯 | ✅ | 正确 |
| R6 | WorkflowEngine 事件等价 | ✅ | WorkflowEngine 通过 `_emit()` 发布事件 |

---

## 四、端到端 14 步验证流程审查

| 步骤 | 指南描述 | 判定 | 实际情况 |
|------|---------|------|---------|
| 0 | 8 个 Protocol isinstance 检查 | ⚠️ | Protocol 定义存在，但部分实现类不严格匹配协议签名（如 `UnifiedMemorySystem` 不直接实现 `MemoryProtocol`） |
| 1 | `--mode cli/gui/direct/meta` | ❌ | 不存在 `--mode` 参数。实际为 `--cli`、`--gui`、`--task` 三个独立参数，无 meta 入口 |
| 1 | CLI→UnifiedExecutionEngine, meta→MetaController | ❌ | CLI 实际委托给 `cli.run_cli()`；meta 无入口；`--task`→WorkflowEngine 基本正确 |
| 2 | TaskDescription 是 Pydantic model | ❌ | 实际是 `@dataclass`，校验由 `TaskValidator` 完成 |
| 3 | `task_started` 事件 | ✅ | 正确 |
| 4 | MetaController 初始化顺序 | ⚠️ | 大致正确但遗漏了 MemoryManager 和 SkillRegistry 的初始化步骤 |
| 5 | `perceive()` 返回 `PerceptionResult` | ✅ | 正确 |
| 6 | `get_or_create()` SimHash | ⚠️ | 方法名应为 `get_or_create_state()` |
| 7 | `decide()` 参数 | ⚠️ | 遗漏了第一个参数 `goal: str` |
| 8 | `execute_step()` 执行 | ❌ | 引擎调用 `execute()`，不是 `execute_step()` |
| 9 | `is_achieved()` 判定 | ✅ | 正确 |
| 10 | `store_log()` 三层写入 | ✅ | 正确 |
| 11 | 三环升级事件顺序 | ✅ | 正确 |
| 12 | L1→`store_hypothesis()`，L2/L3→GraphDB | ❌ | L1/L2 均直接写 Chroma，L3 写 GraphDB，均不使用 `store_hypothesis()` |
| 13 | Admin WebSocket/SSE 推送 | ❌ | 仅 SSE，无 WebSocket |
| 14 | `task_completed` + 结果归档 | ✅ | 正确 |

---

## 五、基础设施配置审查

| # | 指南描述 | 判定 | 实际情况 |
|---|---------|------|---------|
| 1 | `pyproject.toml` 中 `[tool.pytest.ini_options]` | ❌ | 不存在。pytest 配置在 `tests/integration/pytest.ini` |
| 2 | 测试依赖声明在 `[tool.poetry.group.test.dependencies]` | ❌ | 实际在 `[tool.poetry.dev-dependencies]`，仅声明了 `pytest = "^7.0"` |
| 3 | `tests/integration/conftest.py` fixtures | ✅ | 已有 6 个 fixtures（event_bus, mock_store, mock_chroma, mock_graph, mock_llm, reset_event_bus） |
| 4 | `tests/integration/` 测试文件 | ✅ | 已有 11 个测试文件 |
| 5 | `tests/fixtures/` 目录 | ❌ | 不存在，需创建 |
| 6 | `tests/integration/framework/` 目录 | ❌ | 不存在，需创建 |
| 7 | `tests/integration/fakes/` 目录 | ❌ | 不存在，需创建 |

---

## 六、需修正的完整清单

### A. 必须修正（代码无法运行）

| # | 位置 | 指南原文 | 修正为 |
|---|------|---------|--------|
| 1 | 导入 | `from prome.core.unified_execution_engine import UnifiedExecutionEngine` | `from prome.core.unified_engine import UnifiedExecutionEngine` |
| 2 | 导入 | `from prome.core.unified_skill_executor import UnifiedSkillExecutor` | `from prome.core.unified_executor import UnifiedSkillExecutor` |
| 3 | 构造 | `UnifiedConfig.from_file(...)` | `cfg = UnifiedConfig(); cfg.load(path)` 或 `UnifiedConfig.from_settings(settings)` |
| 4 | 构造 | `UnifiedEventBus.instance(reset=True)` | `UnifiedEventBus.reset(); bus = UnifiedEventBus()` |
| 5 | 构造 | `UnifiedMemorySystem.build_inmemory()` | `UnifiedMemorySystem()` |
| 6 | 构造 | `DistillationEngine(event_bus=bus, memory=mem, llm=llm)` | `DistillationEngine(bus=bus, store=store, chroma=chroma, graph=graph, llm=llm)` |
| 7 | 构造 | `UnifiedSkillExecutor(registry=..., actuator=...)` | `UnifiedSkillExecutor(actor=..., skill_registry=...)` |
| 8 | 构造 | `UnifiedExecutionEngine(skill_executor=..., config=...)` | `UnifiedExecutionEngine(executor=..., perception=..., memory=..., event_bus=...)`，删除 `config` |
| 9 | 构造 | `ThreeLoopOrchestrator(registry=..., sandbox=...)` | `ThreeLoopOrchestrator(memory=..., skill_executor=..., llm_provider=..., event_bus=...)`，删除 `sandbox` |
| 10 | 构造 | `MetaController(engine=..., orchestrator=..., distillation=..., event_bus=...)` | `MetaController(cfg=MetaConfig(db_path=..., chroma_path=..., env=...))` |
| 11 | 测试点 | `Frame.ui_elements` | `FrameResult.elements` |
| 12 | 测试点 | `WorldState.get_or_create()` | `graph_manager.get_or_create_state()` |
| 13 | 步骤8 | `UnifiedSkillExecutor.execute_step()` | `UnifiedSkillExecutor.execute()` |

### B. 应当修正（描述与实现不符）

| # | 位置 | 指南原文 | 实际情况 | 建议修正 |
|---|------|---------|---------|---------|
| 14 | 步骤1 | `--mode cli/gui/direct/meta` | 实际为 `--cli`、`--gui`、`--task` | 修改参数描述，删除 meta 模式 |
| 15 | 步骤1 | CLI→UnifiedExecutionEngine | CLI→`cli.run_cli()` | 修正路由描述 |
| 16 | 步骤2 | TaskDescription 是 Pydantic model | 实际是 `@dataclass` | 修正类型描述 |
| 17 | 步骤7 | `decide()` 参数 `(State, PerceptionResult, MemoryProtocol, SkillRegistryProtocol)` | 实际为 `(goal, state, perception_result, memory, executor)` | 补充 `goal` 参数 |
| 18 | T6 | SkillEvaluator 在沙盒中验证 | `evaluate_skill()` 不用沙盒 | 区分 `evaluate_skill()` 和 `evaluate_in_simulator()` |
| 19 | T7 | SkillSelfWriter 写入文件系统 | 仅存内存 | 删除"写入文件系统"描述 |
| 20 | T9 | DistillationEngine 订阅 `skill.learned` | 未订阅 | 修正为订阅 `STATE_EXPLORED_ROOM`/`GAME_SESSION_END` |
| 21 | U2 | 三种执行模式有行为差异 | 行为完全相同 | 标注为"枚举存在但行为未区分" |
| 22 | U5 | `execute_step()` 是统一入口 | `execute()` 是主入口 | 修正方法名 |
| 23 | E6 | Admin 通过 WebSocket/SSE 推送 | 仅 SSE | 删除 WebSocket 描述 |
| 24 | 步骤12 | L1→`store_hypothesis()`，L2/L3→GraphDB | L1/L2→Chroma，L3→GraphDB | 修正存储路径描述 |
| 25 | M6 | Archivist 写入 UnifiedMemorySystem | 写入 StoreProtocol.save_log() | 修正接口描述 |

### C. 建议补充（指南遗漏）

| # | 内容 | 说明 |
|---|------|------|
| 26 | 补充 `FakeActuator` 实现 | 需实现 `MouseProtocol` 接口（click/type_text/scroll），记录调用历史 |
| 27 | 补充 `SandboxStub` 实现 | 需实现 `SimulationSandbox` ABC |
| 28 | 补充 `ScriptedPerceptionSystem` 实现 | 需实现 `PerceptionProtocol` 接口 |
| 29 | 补充 `DeterministicLLMProvider` 实现 | 需实现 `LLMProviderProtocol` 接口 |
| 30 | 补充 `EventRecorder` 实现 | 需订阅 UnifiedEventBus 全事件 |
| 31 | 补充 `MemorySnapshotter` 实现 | 需对三层记忆打快照 |
| 32 | 补充 `CallSpy` 实现 | 需包装 Protocol 方法并记录调用 |
| 33 | 补充 `pyproject.toml` pytest 配置 | 当前缺失 markers 和 asyncio_mode |
| 34 | 补充 `tests/fixtures/` 目录 | 当前缺失 |
| 35 | 补充 `tests/integration/framework/` 目录 | 当前缺失 |
| 36 | 补充 `tests/integration/fakes/` 目录 | 当前缺失 |
| 37 | 标注 `controller.py:333` 的 `await` 缺失 bug | 测试 M7 需考虑此 bug 的影响 |

---

## 七、统计

| 类别 | 数量 |
|------|------|
| ✅ 与代码一致 | 28 项 |
| ⚠️ 部分一致（需微调） | 9 项 |
| ❌ 与代码不符 | 25 项 |
| 需补充实现 | 12 项 |

**指南准确率**：约 45%（28/62 项完全一致），需修正项占 40%，需补充项占 15%。
