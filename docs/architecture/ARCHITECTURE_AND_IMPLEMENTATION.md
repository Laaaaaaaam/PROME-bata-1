# PROME 架构与已实现功能文档

> 更新日期：2026-04-18  
> 版本：v1.5.0  
> 基于源码逐文件审查，记录每个模块的实际实现状态
> v1.5.0 变更：Phase 1 UCB-Skill MVP 完整实现；UCB1选择器接入UnifiedSkillExecutor；FailureClassifier快速失败分类；BanditStat JSON持久化；MemoryProtocol扩展bandit接口；ExecutionLog扩展6个UCB字段；skill_registry多变体注册；5个bandit事件类型

---

## 一、模块实现状态总览

| 模块 | 文件数 | 实现完成度 | 关键缺失 |
|------|--------|-----------|---------|
| foundation | 3 | 97% | `GuidanceSource` Enum 别名序列化不一致；`ExecutionLog` 职责过重（UCB字段已新增6个）；新增 `SkillErrorCode` 枚举（结构化错误码）；新增 `RewardComponents`/`SelectionMeta`/`FailureMode` 模型 |
| world_state | 4 | 90% | 完整实现 SQLite + SimHash + 图遍历 |
| interfaces | 3 | 100% | Memory/Skill/Sandbox ABC 完整 |
| core | 20+ | 82% | 统一化模块完成；event_bus 加锁保护；token_counter/LLMProvider 单例线程安全；UnifiedMemorySystem 集成 EventBus 事件驱动写入；execution_manager/learning_manager/storage_manager 应移出 core |
| llm | 3 | 88% | RateLimitedProvider 限流包装器已实现；仍使用 deprecated `asyncio.get_event_loop()`；`_select_model()` 未被调用 |
| memory | 9 | 84% | graph_db CREATE→MERGE 幂等写入+唯一约束+复合索引；context_ram 加锁+索引+BanditStat存储+属性暴露(execution_logs/hypotheses)；`query_graph_attribution()` 返回硬编码数据；新增 `bandit_store.py`(JSON文件持久化，零依赖跨任务复用) |
| skills | 12 | 95% | SkillRegistry 加 AST 安全扫描+restricted_globals+技能去重检查（代码哈希+AST签名）+多变体注册(find_candidates_for/register_variant/deactivate_variant)；UCBSkillSelector(UCB1算法+ε探索保底+冷启动bootstrap+沙盒prior)；FailureClassifier(优先级4层+结构化错误码+历史成功率查询)；BanditStat统计模型(variance/mean_reward/clone)；SkillCandidate统一数据结构(func排除序列化)；executor 加 Windows 进程隔离；`execute_step_with_ucb`核心流程集成；`_extract_skill_info` 歧义已通过 SkillCandidate 消除 |
| perception | 6 | 85% | 单例线程安全已修复（threading.Lock + DCL）；fallback_mode 不可恢复 |
| sandbox | 2 | 40% | `run_hypothesis()` 硬编码成功；`evaluate_results()` 阈值硬编码 |
| brains | 5 | 90% | Actor/Planner/Archivist 完整；MouseProtocol 定义在 actor.py 而非独立 protocols 文件 |
| loops | 5 | 85% | 三环流程完整；假设重复存储；InnerLoop 独立实现未被 orchestrator 使用 |
| distillation | 5 | 85% | 蒸馏流程完整；l2_to_l3 属性名统一修复+Semaphore 限流+asyncio.gather 并行化+confidence_decay 知识回收；`subscribe_sync` 注册 async 回调 |
| rl | 3 | 30% | 完全独立，未与主系统集成 |
| browser | 2 | 40% | 仅懒加载导入，功能未完整集成 |
| meta | 1 | 80% | MetaController 完整但构造仅接受 MetaConfig；`planner.select()` 缺少 await bug |
| agent_app | 10+ | 70% | 使用 WorkflowEngine 而非 UnifiedExecutionEngine；无 meta 入口；GUI 改进模块已实现 |
| admin | 3 | 72% | SQLite WAL 模式+outbox 表+清理+重试机制；仅 SSE 无 WebSocket；仅订阅 distill.progress |
| database | 3 | 90% | 连接池完整；SQLite WAL 模式已启用 |
| adapter | 1 | 50% | 单向适配 claw 接口 |
| tasks | 1 | 10% | 预留模块 |

---

## 二、核心类构造函数签名（已验证）

### 2.1 统一模块

```python
UnifiedConfig(settings=None, agent_config=None)
    # 类方法: from_settings(settings)
    # 实例方法: load(path) -> bool, set(key, value), watch(key, callback), unwatch(key, callback)

UnifiedEventBus()
    # 类方法: reset()
    # 工厂函数: get_event_bus() -> UnifiedEventBus

UnifiedMemorySystem(core_memory=None, state_manager=None, event_bus=None)
    # 方法: store_log(log) [写入后发布 log.stored 事件], retrieve_context(state, top_k=5), store_hypothesis(h) [写入后发布 hypothesis.stored 事件]

UnifiedSkillExecutor(actor=None, skill_registry=None, max_retry=3, retry_delay=0.5,
                     ucb_selector=None, failure_classifier=None, memory=None, event_bus=None)
    # 方法: execute(action, from_state_id=None) -> Dict  [主入口]
    # 方法: execute_step(step_action_type, params) -> Dict  [WorkflowEngine 兼容]
    # 方法: execute_step_with_ucb(action, state=None, execution_mode="real") -> ExecutionLog  [UCB核心入口]
    # 方法: _ensure_ucb_selector() -> UCBSkillSelector  [延迟初始化]
    # 方法: _execute_skill_func(skill_func, action, state) -> Dict  [单技能执行]
    # 方法: _compute_reward_components(result, duration_ms) -> RewardComponents  [MVP二值回退]

UnifiedExecutionEngine(executor=None, perception=None, memory=None, event_bus=None,
                       llm_provider=None, max_iterations=20, mode=ExecutionMode.AUTONOMOUS,
                       decision_strategy=None, goal_checker=None, notifier=None)
    # 方法: run(goal, initial_state=None, max_iterations=None) -> Dict  [主入口]

UnifiedPerceptionSystem(capture_service=None, pipeline=None, analyzer=None,
                        mode=PerceptionMode.YOLO_OCR)
    # 方法: perceive(region=None) -> PerceptionResult
```

### 2.2 编排与控制

```python
ThreeLoopOrchestrator(memory=None, skill_executor=None, llm_provider=None,
                       max_loop_cycles=5, inner_max_iterations=5,
                       outer_success_threshold=0.7, event_bus=None, app_name="orchestrator")
    # 方法: run_task(task_type, goal) -> Dict

MetaController(cfg: MetaConfig)
    # MetaConfig(db_path, chroma_path, env, ...)
    # 方法: start() -> None, stop() -> None

DistillationEngine(bus, store, chroma, graph, llm, enable_heartbeat=True, heartbeat_config=None)
    # 订阅: STATE_EXPLORED_ROOM, STATE_EXPLORED_100 -> on_room() -> L0→L1
    # 订阅: GAME_SESSION_END -> on_session() -> L1→L2, L2→L3
```

### 2.3 Brains

```python
Actor(mouse: MouseProtocol)
    # MouseProtocol 定义于 brains/actor.py（非 brains/protocols.py）
    # 方法: click(x, y) -> bool; type_text(text) -> bool; scroll(clicks, x, y) -> bool
    # Actor 方法: async execute(edge) -> ActionResult

Planner(store)
    # 方法: async select(graph, state_id) -> ActionEdgeProtocol

Archivist(store: StoreProtocol, llm: LLMProtocol)
    # StoreProtocol: async save_log(log_yaml: str) -> None
    # 方法: async observe(state, action_result) -> str
```

### 2.4 Skills

```python
SkillRegistryImpl()
    # 方法: register_new_skill(skill_name, code, schema_doc) -> bool  [含去重检查+AST安全扫描]
    # 方法: _check_duplicate(skill_name, code) -> (is_dup, existing_name)  [代码哈希+AST签名]
    # 方法: find_candidates_for(action: Action) -> list  [(func, skill_id, version), ...]
    # 方法: register_variant(skill_name, skill_func, skill_id, version, is_active=True) -> None
    # 方法: deactivate_variant(skill_name, version) -> bool
    # 内部字段: _skill_variants: Dict[str, List[Dict]]  [key=skill_name]

UCBSkillSelector(memory: MemoryProtocol, event_bus=None, classifier=None, config=None)
    # 配置: UCBSkillConfig(exploration_c=1.0, min_visits_before_exploit=3,
    #            sandbox_prior_weight=0.3, epsilon_exploration=0.05, ...)
    # 方法: select(action, candidates) -> (chosen_skill, meta)  [UCB1选臂]
    # 方法: update(log: ExecutionLog) -> None  [更新Bandit统计，过滤环境失败]
    # 内部方法: _compute_reward(log) -> float  [结构化reward或二值回退]
    # 内部方法: _bootstrap_prior(skill_id, version) -> BanditStat  [从沙盒评估加载prior]
    # 内部方法: _load_stat(candidate) -> BanditStat  [从memory加载或创建]
    # 异常: NoCandidateSkillError(action_id)

FailureClassifier(memory=None)
    # 方法: classify(log: ExecutionLog) -> (FailureMode, confidence)  [4级优先级分类]
    # 优先级1: 结构化错误码 (SkillErrorCode)
    # 优先级2: 前置条件检查
    # 优先级3: 异常类型匹配 (SKILL_BUG_EXCEPTIONS / EXTERNAL_EXCEPTIONS)
    # 优先级4: 后置条件+历史成功率查询
    # 常量: MIN_CONFIDENCE=0.7

BanditStat(skill_id, skill_version, visit_count=0, total_reward=0, squared_reward=0)
    # 属性: mean_reward (float), variance (float)
    # 方法: clone() -> BanditStat  [不可变副本]

SkillCandidate(skill_id, skill_version, skill_name, func, action_type=None)
    # 属性: key -> "{skill_id}@{skill_version}"
    # 配置: func 被 exclude=True (不序列化)

SkillSelfWriter(llm_provider)
    # 方法: generate_skill(hypothesis, use_llm=True) -> (name, code, meta)
    # 方法: register_skill(skill_name, code, schema_doc, skill_registry_target=None) -> bool
    # 注意: 不写入文件系统，代码仅存内存字典

SkillEvaluator(success_threshold=0.7)
    # 方法: evaluate_skill(skill_func, scenarios, hypothesis) -> EvaluationResult  [无沙盒隔离]
    # 方法: evaluate_in_simulator(skill_func, hypothesis, task_type) -> EvaluationResult  [使用 SimulationEnvironment]
```

### 2.5 Perception

```python
PerceptionPipeline()
    # 单例模式（非线程安全）
    # 方法: async process(region=None) -> FrameResult

FrameResult  # 定义于 perception/types.py
    # 字段: elements: List[Element], state_id: str, latency_ms: float, used_cache: bool
```

### 2.6 World State

```python
GraphManager(store)
    # 方法: async get_or_create_state(elements, env) -> (StateNode, bool)
```

### 2.7 记忆系统扩展

```python
MemoryManagerImpl
    # 方法: store_bandit_stat(stat: BanditStat) -> str  [存储到context_ram]
    # 方法: retrieve_bandit_stat(key: str) -> Optional[BanditStat]  [从context_ram检索]
    # 方法: retrieve_skill_evaluation(skill_id, version) -> Optional[dict]  [MVP返回None, Phase2实现]

ContextRAM
    # 新增字段: _bandit_stats: Dict[str, BanditStat]  [key="{skill_id}@{skill_version}"]
    # 新增属性: execution_logs -> List[ExecutionLog]  [只读属性]
    # 新增属性: hypotheses -> List[Hypothesis]  [只读属性]
    # 方法: store_bandit_stat(stat) -> str
    # 方法: retrieve_bandit_stat(key) -> Optional[BanditStat]
    # 方法: retrieve_all_bandit_stats() -> Dict[str, BanditStat]
    # 方法: clear_bandit_stats() -> None

FileBackedBanditStore(data_dir=".prome_data")
    # 存储: JSON文件持久化 (零依赖，跨任务复用)
    # 方法: store(stat) -> str, retrieve(key) -> Optional[BanditStat]
    # 方法: retrieve_all() -> Dict, clear() -> None
    # 内部: 原子写入(写.tmp后replace)，_load()启动时加载
```

### 2.8 配置扩展

```python
UCBSkillConfigData
    # 字段: enabled=True, mode="opportunistic", exploration_c=1.0
    # 字段: min_visits_before_exploit=3, sandbox_prior_weight=0.3
    # 字段: epsilon_exploration=0.05, shadow_mode=False
    # 函数: get_ucb_skill_config(unified_config=None) -> UCBSkillConfigData
    # 配置项: ucb_skill_enabled, ucb_skill_mode, ucb_exploration_c, ucb_min_visits,
    #         ucb_sandbox_weight, ucb_epsilon, ucb_shadow_mode
```

---

## 三、已知 Bug 与技术债务

| # | 位置 | 描述 | 严重程度 |
|---|------|------|---------|
| 1 | `controller.py:333` | `planner.select()` 缺少 `await`，返回 coroutine 对象而非实际结果 | 🔴 高 |
| 2 | `sandbox/simulator.py` | `run_hypothesis()` 硬编码成功计数，Outer Loop 验证形同虚设 | 🔴 高 |
| 3 | `memory/manager.py` | `query_graph_attribution()` 返回硬编码 dummy 数据 | 🟡 中 |
| 4 | `core/unified_memory.py` | 大量使用 `hasattr` 替代 Protocol 接口约束 | 🟡 中 |
| 5 | `core/unified_engine.py` | `_perceive()` 未传入 `state` 参数，state 信息被丢弃 | 🟡 中 |
| 6 | `core/unified_engine.py` | 三种执行模式（INTERACTIVE/AUTONOMOUS/SANDBOX）行为完全相同 | 🟡 中 |
| 7 | `llm/provider.py` | 使用 deprecated `asyncio.get_event_loop()` | 🟢 低 |
| 8 | `perception/pipeline.py` | 单例实现非线程安全；fallback_mode 不可恢复 | 🟢 低 |
| 9 | `distillation/engine.py` | `subscribe_sync` 注册 async 回调，可能存在同步/异步不匹配 | 🟢 低 |
| 10 | `loops/orchestrator.py` | `store_hypothesis()` 被重复调用（orchestrator + enhanced_middle_loop 各一次） | 🟢 低 |
| 11 | `skills/bandit_models.py` | BanditStat 存放于 skills 层（本应在 foundation 层），linter 已修正导入路径 | 🟢 低 |
| 12 | `core/unified_executor.py` | `execute_step_with_ucb` 中 `_ensure_memory()` 使用 try/except 兜底创建，隐藏真实依赖 | 🟡 中 |
| 13 | `skills/failure_classifier.py` | 优先级4历史成功率查询失败时静默返回0.0，无告警日志 | 🟢 低 |

---

## 四、模块间实际协作路径（已验证）

### 4.1 主循环（MetaController 模式）

```
MetaController._loop()
  → perception.process() → FrameResult
  → storage.graph.get_or_create_state() → (StateNode, is_new)
  → execution_manager.planner.select() → ActionEdgeProtocol  [⚠️ 缺少 await]
  → execution_manager.actor.execute() → ActionResult
  → execution_manager.archivist.observe() → StoreProtocol.save_log()
```

### 4.2 三环循环（Orchestrator 模式）

```
ThreeLoopOrchestrator.run_task()
  → _run_inner_loop()
      → SimulationEnvironment()
      → 选择动作 → 执行 → ExecutionLog → memory.store_log()
  → _run_middle_loop()  [仅 Inner 失败时]
      → EnhancedMiddleLoop.analyze_failure() → Hypothesis
      → memory.store_hypothesis()  [重复调用]
  → _run_outer_loop()  [仅 Middle 生成假设时]
      → EnhancedOuterLoop.run()
      → SkillSelfWriter.generate_skill() → 内存字典
      → SkillEvaluator.evaluate_skill()  [无沙盒隔离]
      → SkillRegistryImpl.register_new_skill() → exec() 编译注册
  → _publish_skill_learned_event() → EventBus
```

### 4.3 蒸馏管线

```
DistillationEngine
  订阅 STATE_EXPLORED_ROOM/100 → on_room()
      → L0L1.distill() → store.get_logs() → LLM 提炼 → chroma.add("l1_room")
  订阅 GAME_SESSION_END → on_session()
      → L1L2.distill() → chroma 查询 → LLM 提炼 → chroma.add("l2_session")
      → L2L3.check() → chroma 查询 → LLM 提炼 → graph.add_entity()
  Heartbeat → 定时积压检查
```

### 4.4 统一引擎（UnifiedExecutionEngine 模式）

```
UnifiedExecutionEngine.run()
  → _perceive() → UnifiedPerceptionSystem.perceive() → PerceptionResult
  → _decide() → DecisionStrategyProtocol.decide(goal, state, perception_result, memory, executor) → Action
  → _act() → UnifiedSkillExecutor.execute(action) → Dict
  → GoalCheckerProtocol.is_achieved(goal, state) → bool
  → UnifiedMemorySystem.store_log(ExecutionLog)
  → [未达成] → 继续迭代
  → [达到 max_iterations] → FallbackInfo + notifier.notify()
```

### 4.5 应用入口（AgentApp 模式）

```
AgentApp.__main__.main()
  → --cli → cli.run_cli()
  → --gui → gui.run_gui()  [默认]
  → --task → TaskParser → TaskValidator → WorkflowEngine.execute()
  [无 --mode meta 入口]
```

### 4.6 UCB-Skill 执行路径（Phase 1 MVP 新增）

```
UnifiedSkillExecutor.execute_step_with_ucb(action, state, execution_mode)
  → registry.find_candidates_for(action)  → [(func, skill_id, version), ...]
    → 0 候选: 回退 execute_legacy()  [旧路径]
    → 1 候选: 直接选中, meta={"reason":"single_candidate"}
    → N 候选:
      → ucb_selector.select(action, candidates)
          → ε-探索: 随机选择 (概率 epsilon_exploration)
          → 加载BanditStat (memory.retrieve_bandit_stat)
          → UCB1评分: exploit(mean_reward) + explore(c*sqrt(ln(N)/n))
          → 未充分探索(visit_count < min_visits): score=inf 强制探索
          → 选最高分 → meta={scores, chosen_index, exploitation, exploration_bonus}
  → _execute_skill_func(skill_func, action, state)
      → 计时: duration_ms
      → 捕获异常: {success, error, exception_type}
  → failure_classifier.classify(log)
      → 优先级1: 结构化错误码 (SkillErrorCode)
      → 优先级2: 前置条件检查
      → 优先级3: 异常类型匹配
      → 优先级4: 后置条件+历史成功率
      → 返回 (FailureMode, confidence)
  → 构造 ExecutionLog (含 skill_id, skill_version, execution_mode,
                       failure_mode, reward_components, selection_metadata)
  → memory.store_log(log)
  → ucb_selector.update(log)
      → failure_mode in {ENV_VARIANCE, EXTERNAL_DISTURBANCE, PRECONDITION_UNMET}
          → 跳过更新 (不惩罚非技能原因失败)
      → 计算 reward: α*success_base + β*speed_factor + γ*progress_factor - penalty
      → 沙盒数据权重降低: weight = sandbox_prior_weight (real=1.0)
      → memory.store_bandit_stat(stat)
      → event_bus.publish("bandit.reward_updated", ...)
```

---

## 五、Protocol 接口与实现匹配状态

| Protocol | 定义位置 | 主要实现类 | 严格匹配 |
|----------|---------|-----------|---------|
| ActorProtocol | core/protocols.py | PyAutoGUIMouseAdapter | ✅ |
| SkillRegistryProtocol | core/protocols.py | SkillRegistryImpl | ✅ |
| MemoryProtocol | core/protocols.py | MemoryManagerImpl | ✅ (v1.5.0 新增 store_bandit_stat/retrieve_bandit_stat/retrieve_skill_evaluation) |
| PerceptionProtocol | core/protocols.py | UnifiedPerceptionSystem | ⚠️ perceive() 签名匹配但未传入 state |
| LLMProviderProtocol | core/protocols.py | LLMProvider | ✅ |
| StateManagerProtocol | core/protocols.py | StateManager | ✅ |
| DecisionStrategyProtocol | core/protocols.py | RuleBasedDecisionStrategy / LLMDecisionStrategy | ⚠️ decide() 传入的 memory/executor 类型不严格匹配 |
| GoalCheckerProtocol | core/protocols.py | SimpleGoalChecker | ✅ |
| MouseProtocol | brains/actor.py | PyAutoGUIMouseAdapter | ✅ |
| StoreProtocol | brains/archivist.py | SQLiteStore | ✅ |

---

## 六、事件类型与订阅关系

| 事件类型 | 发布者 | 订阅者 |
|---------|--------|--------|
| `state.explored_room` | ExplorationTracker | DistillationEngine |
| `state.explored_100` | ExplorationTracker | DistillationEngine |
| `game.session_end` | SessionManager | DistillationEngine |
| `skill.learned` | ThreeLoopOrchestrator | 无订阅者 |
| `log.stored` | UnifiedMemorySystem | 待订阅（ChromaDB/Neo4j 异步持久化） |
| `hypothesis.stored` | UnifiedMemorySystem | 待订阅（GraphDB 异步持久化） |
| `hypothesis.generated` | — | 无订阅者 |
| `hypothesis.validated` | — | 无订阅者 |
| `loop.cycle_completed` | — | 无订阅者 |
| `error.occurred` | — | 无订阅者 |
| `workflow.*` (12子类型) | WorkflowEngine | 无订阅者 |
| `inquiry.*` (6子类型) | — | 无订阅者 |
| `distill.progress` | Admin Router | Admin Router SSE |
| `bandit.skill_selected` | UCBSkillSelector | 无订阅者 |
| `bandit.reward_updated` | UCBSkillSelector | 无订阅者 |
| `bandit.epsilon_exploration` | UCBSkillSelector | 无订阅者 |
| `bandit.update_skipped` | UCBSkillSelector | 无订阅者 |
| `bandit.shadow_evaluation` | — | 待实现（Shadow Mode） |

---

## 七、未集成模块

| 模块 | 状态 | 说明 |
|------|------|------|
| rl | 孤立 | 与主系统无任何导入关系，仅依赖 numpy |
| tasks | 预留 | 仅含空定义 |
| browser | 半集成 | 仅通过懒加载导入，功能未完整 |
| prome_claw / prome-claw | 独立包 | 两个包功能重叠，主包通过 adapter 单向适配 |
