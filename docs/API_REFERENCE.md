# PROME API 参考

## brains 模块

### brains.archivist

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `Archivist` | `class` | 记录者，负责观察和记录事实 |
| `Archivist.__init__` | `(store: StoreProtocol, llm: LLMProtocol) -> None` | 初始化记录者 |
| `Archivist.observe` | `async (state: StateProtocol, action_result: ActionResult) -> str` | 观察状态和动作结果，返回日志ID |

### brains.planner

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `Planner` | `class` | 规划者，负责决策和选择动作 |
| `Planner.__init__` | `(store: StoreProtocol) -> None` | 初始化规划者 |
| `Planner.total_visits` | `@property -> int` | 获取总访问次数 |
| `Planner.select` | `async (graph: GraphProtocol, state_id: str) -> ActionEdgeProtocol` | 选择最优动作边 |
| `Planner.update_visit` | `async (edge_id: str, reward: float) -> None` | 更新访问统计 |

### brains.actor

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `Actor` | `class` | 执行者，负责执行动作 |
| `Actor.__init__` | `(mouse: MouseProtocol) -> None` | 初始化执行者 |
| `Actor.execute` | `async (edge: ActionEdgeProtocol) -> ActionResult` | 执行动作并返回结果 |
| `Actor.MAX_RETRY` | `int = 3` | 最大重试次数 |
| `Actor.DELAY` | `float = 0.5` | 重试延迟(秒) |

### brains.protocols

| 类 | 字段 | 说明 |
|----|------|------|
| `Action` | `type: Literal["click", "type", "scroll", "wait"]` | 动作类型 |
| `Action` | `x: Optional[int]` | X坐标 |
| `Action` | `y: Optional[int]` | Y坐标 |
| `Action` | `text: Optional[str]` | 输入文本 |
| `ActionResult` | `success: bool` | 是否成功 |
| `ActionResult` | `message: str` | 结果消息 |
| `ActionResult` | `before_state_id: str` | 执行前状态ID |
| `ActionResult` | `after_state_id: Optional[str]` | 执行后状态ID |
| `ActionResult` | `execution_time_ms: float` | 执行时间(毫秒) |
| `ActionResult` | `retry_count: int = 0` | 重试次数 |
| `L0Log` | `log_id: str` | 日志ID |
| `L0Log` | `state_id: str` | 状态ID |
| `L0Log` | `env: list[str]` | 环境标签 |
| `L0Log` | `sources: list[str]` | 来源列表 |
| `L0Log` | `facts: list[str]` | 事实列表 |
| `L0Log` | `gaps: list[str]` | 差距列表 |
| `L0Log` | `confidence: float = 1.0` | 置信度 |
| `L0Log` | `created_at: datetime` | 创建时间 |
| `L0Log.to_yaml` | `() -> str` | 转换为YAML格式 |

---

## world_state 模块

### world_state.state_node

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `ElementType` | `Enum` | 元素类型枚举 |
| `ElementType.BUTTON` | `str = "button"` | 按钮类型 |
| `ElementType.TEXT` | `str = "text"` | 文本类型 |
| `ElementType.ICON` | `str = "icon"` | 图标类型 |
| `ElementType.WINDOW` | `str = "window"` | 窗口类型 |
| `ElementType.INPUT` | `str = "input"` | 输入框类型 |
| `Affordance` | `Enum` | 可操作性枚举 |
| `Affordance.CLICKABLE` | `str = "clickable"` | 可点击 |
| `Affordance.DRAGGABLE` | `str = "draggable"` | 可拖拽 |
| `Affordance.TYPEABLE` | `str = "typeable"` | 可输入 |
| `Element` | `class` | UI元素模型 |
| `Element.type` | `ElementType` | 元素类型 |
| `Element.name` | `str` | 元素名称 |
| `Element.position` | `tuple[int, int, int, int]` | 位置坐标 |
| `Element.affordances` | `List[Affordance]` | 可操作性列表 |
| `StateNode` | `class` | 状态节点 |
| `StateNode.state_id` | `str` | 状态ID (16位hex) |
| `StateNode.elements` | `List[Element]` | 元素列表 |
| `StateNode.env` | `List[str]` | 环境标签 |
| `StateNode.explored_ratio` | `float = 0.0` | 探索比例 |
| `StateNode.source_logs` | `List[str]` | 来源日志 |
| `StateNode.first_seen` | `datetime` | 首次发现时间 |
| `StateNode.last_seen` | `datetime` | 最后发现时间 |

### world_state.action_edge

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `ActionEdge` | `class` | 动作边模型 |
| `ActionEdge.edge_id` | `str` | 边ID (UUID) |
| `ActionEdge.from_state_id` | `str` | 起始状态ID |
| `ActionEdge.to_state_id` | `Optional[str]` | 目标状态ID |
| `ActionEdge.action` | `Dict` | 动作配置 |
| `ActionEdge.aqs` | `float = 0.0` | 动作质量分数 |
| `ActionEdge.risk_score` | `float = 0.0` | 风险分数 |
| `ActionEdge.info_gain` | `float = 0.0` | 信息增益 |
| `ActionEdge.execution_time` | `float = 1.0` | 执行时间 |
| `ActionEdge.visits` | `int = 0` | 访问次数 |
| `ActionEdge.avg_reward` | `float = 0.0` | 平均奖励 |
| `ActionEdge.is_unexplored` | `@property -> bool` | 是否未探索 |

### world_state.simhash_utils

| 函数 | 签名 | 说明 |
|------|------|------|
| `compute_state_id` | `(elements: List[Element], env: List[str]) -> str` | 计算状态ID |
| `hamming_distance` | `(id_a: str, id_b: str) -> int` | 计算汉明距离 |
| `is_same_state` | `(id_a: str, id_b: str, threshold: int = 3) -> bool` | 判断是否相同状态 |
| `calculate_aqs` | `(info_gain: float, exec_time: float, risk: float) -> float` | 计算动作质量分数 |

| 常量 | 值 | 说明 |
|------|-----|------|
| `HAMMING_THRESHOLD` | `3` | 汉明距离阈值 |

### world_state.sqlite_store

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `SQLiteStore` | `class` | SQLite存储 |
| `SQLiteStore.__init__` | `(path: str)` | 初始化存储 |
| `SQLiteStore.initialize` | `async () -> None` | 初始化数据库 |
| `SQLiteStore.close` | `async () -> None` | 关闭连接 |
| `SQLiteStore.get_state` | `async (state_id: str) -> Optional[StateNode]` | 获取状态 |
| `SQLiteStore.get_or_create` | `async (state_id: str, elements: List[Element], env: List[str]) -> Tuple[StateNode, bool]` | 获取或创建状态 |
| `SQLiteStore.find_similar` | `async (candidate_id: str, threshold: int = 3) -> Optional[StateNode]` | 查找相似状态 |
| `SQLiteStore.save_state` | `async (state: StateNode) -> None` | 保存状态 |
| `SQLiteStore.get_all_states` | `async () -> List[StateNode]` | 获取所有状态 |
| `SQLiteStore.save_edge` | `async (edge: ActionEdge) -> None` | 保存边 |
| `SQLiteStore.get_edge` | `async (edge_id: str) -> Optional[ActionEdge]` | 获取边 |
| `SQLiteStore.get_edges_from` | `async (state_id: str) -> List[ActionEdge]` | 获取从某状态出发的边 |
| `SQLiteStore.get_edges_to` | `async (state_id: str) -> List[ActionEdge]` | 获取到达某状态的边 |
| `SQLiteStore.get_unexplored_edges` | `async (threshold: float = 1.0) -> List[ActionEdge]` | 获取未探索的边 |
| `SQLiteStore.update_state` | `async (state: StateNode) -> None` | 更新状态 |

### world_state.graph_manager

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `GraphManager` | `class` | 图管理器 |
| `GraphManager.__init__` | `(db_path: str = "world_state.db")` | 初始化管理器 |
| `GraphManager.init` | `async () -> None` | 初始化 |
| `GraphManager.close` | `async () -> None` | 关闭 |
| `GraphManager.compute_state_id` | `(elements: List[Element], env: List[str]) -> str` | 计算状态ID |
| `GraphManager.add_state` | `async (elements: List[Element], env: List[str], source_log: Optional[str] = None) -> StateNode` | 添加状态 |
| `GraphManager.get_or_create_state` | `async (elements: List[Element], env: List[str]) -> Tuple[StateNode, bool]` | 获取或创建状态 |
| `GraphManager.add_edge` | `async (from_state_id: str, to_state_id: Optional[str], action: dict, ...) -> ActionEdge` | 添加边 |
| `GraphManager.get_state` | `async (state_id: str) -> Optional[StateNode]` | 获取状态 |
| `GraphManager.get_unexplored_edges` | `async (threshold: float = 1.0) -> List[ActionEdge]` | 获取未探索边 |
| `GraphManager.get_neighbors` | `async (state_id: str) -> List[StateNode]` | 获取邻居状态 |
| `GraphManager.find_similar_state` | `async (state_id: str, threshold: int = 3) -> Optional[StateNode]` | 查找相似状态 |
| `GraphManager.get_best_edge` | `async (state_id: str) -> Optional[ActionEdge]` | 获取最优边 |
| `GraphManager.update_explored_ratio` | `async (state_id: str, ratio: float) -> None` | 更新探索比例 |

---

## meta 模块

### meta.controller

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `MetaConfig` | `dataclass` | 元控制器配置 |
| `MetaConfig.db_path` | `str = "data/world_state.db"` | 数据库路径 |
| `MetaConfig.chroma_path` | `str = "data/chroma_db"` | ChromaDB路径 |
| `MetaConfig.env` | `list[str] = ["default"]` | 环境标签 |
| `MetaConfig.max_loop_hz` | `float = 10.0` | 最大循环频率 |
| `MetaConfig.llm_timeout` | `float = 10.0` | LLM超时 |
| `EventBus` | `class` | 事件总线 |
| `EventBus.subscribe` | `async (event_type: str, handler) -> None` | 订阅事件 |
| `EventBus.publish` | `async (event_type: str, data: Any = None) -> None` | 发布事件 |
| `EngineStateMachine` | `class` | 引擎状态机 |
| `EngineStateMachine.IDLE` | `str = "idle"` | 空闲状态 |
| `EngineStateMachine.RUNNING` | `str = "running"` | 运行状态 |
| `EngineStateMachine.PAUSED` | `str = "paused"` | 暂停状态 |
| `EngineStateMachine.STOPPED` | `str = "stopped"` | 停止状态 |
| `EngineStateMachine.ERROR` | `str = "error"` | 错误状态 |
| `EngineStateMachine.state` | `@property -> str` | 获取当前状态 |
| `EngineStateMachine.can_transition` | `(target: str) -> bool` | 检查是否可转换 |
| `EngineStateMachine.transition` | `async (target: str) -> None` | 转换状态 |
| `MetaController` | `class` | 元控制器 |
| `MetaController.__init__` | `(cfg: MetaConfig)` | 初始化控制器 |
| `MetaController.start` | `async () -> None` | 启动控制器 |
| `MetaController.stop` | `async () -> None` | 停止控制器 |

### meta.health

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `HealthChecker` | `class` | 健康检查器 |
| `HealthChecker.__init__` | `(ctrl) -> None` | 初始化检查器 |
| `HealthChecker.check` | `async () -> Dict[str, Any]` | 执行健康检查 |
| `HealthChecker.check_store` | `async () -> bool` | 检查存储 |
| `HealthChecker.check_loop` | `async () -> bool` | 检查循环 |
| `HealthChecker.check_chroma` | `async () -> bool` | 检查ChromaDB |

---

## distillation 模块

### distillation.engine

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `EventBus` | `class` | 事件总线 |
| `EventBus.subscribe` | `(event_type: str, handler: Callable) -> None` | 订阅事件 |
| `EventBus.publish` | `async (event_type: str, payload: Any) -> None` | 发布事件 |
| `DistillationEngine` | `class` | 蒸馏引擎 |
| `DistillationEngine.__init__` | `(bus: EventBus, store: Any, chroma: Any, graph: Any, llm: Any)` | 初始化引擎 |
| `DistillationEngine.on_room` | `async (payload: Dict[str, Any]) -> None` | 房间探索完成回调 |
| `DistillationEngine.on_session` | `async (payload: Dict[str, Any]) -> None` | 会话结束回调 |

### distillation.l0_to_l1

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `L0L1` | `class` | L0到L1蒸馏器 |
| `L0L1.__init__` | `(store: Any, chroma: Any, llm: Any)` | 初始化蒸馏器 |
| `L0L1.distill` | `async (sid: str, env: List[str]) -> Optional[str]` | 执行蒸馏 |

### distillation.l1_to_l2

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `L1L2` | `class` | L1到L2蒸馏器 |
| `L1L2.__init__` | `(chroma: Any, llm: Any)` | 初始化蒸馏器 |
| `L1L2.distill` | `async (session_id: str, app_name: str) -> Optional[str]` | 执行蒸馏 |

### distillation.l2_to_l3

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `L2L3` | `class` | L2到L3蒸馏器 |
| `L2L3.MIN_GAMES` | `int = 5` | 最小游戏数 |
| `L2L3.__init__` | `(chroma: Any, graph: Any, llm: Any)` | 初始化蒸馏器 |
| `L2L3.check` | `async () -> bool` | 检查并执行蒸馏 |

---

## loops 模块

### loops.inner

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `InnerLoop` | `class` | 内层循环 |
| `InnerLoop.__init__` | `(memory: MemoryManagerImpl, skills: SkillRegistryImpl, llm_client: LLMProvider)` | 初始化 |
| `InnerLoop.step` | `(current_state: State, goal: str) -> Optional[State]` | 执行单步迭代 |
| `InnerLoop.run` | `(current_state: State, goal: str) -> ExecutionLog` | 运行内层循环 |

### loops.middle

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `MiddleLoop` | `class` | 中层循环 |
| `MiddleLoop.__init__` | `(memory_manager: MemoryManagerImpl, llm_provider: LLMProvider)` | 初始化 |
| `MiddleLoop.run` | `(execution_log: ExecutionLog) -> List[Hypothesis]` | 运行中层循环 |

### loops.outer

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `OuterLoopResult` | `class` | 外层循环结果 |
| `OuterLoopResult.to_dict` | `() -> Dict[str, Any]` | 转换为字典 |
| `EnhancedOuterLoop` | `class` | 增强版外层循环 |
| `EnhancedOuterLoop.__init__` | `(memory_manager, skill_registry, llm_provider, ...)` | 初始化 |
| `EnhancedOuterLoop.run` | `(hypotheses: Optional[List[Hypothesis]], task_type: TaskType) -> OuterLoopResult` | 运行外层循环 |
| `EnhancedOuterLoop.get_result` | `() -> Optional[OuterLoopResult]` | 获取结果 |

---

## perception 模块

### perception.pipeline

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `PerceptionPipeline` | `class` | 感知管道（单例） |
| `PerceptionPipeline.set_env` | `(env: List[str]) -> None` | 设置环境标签 |
| `PerceptionPipeline.warmup` | `async () -> None` | 预热模型 |
| `PerceptionPipeline.process` | `async (region: Optional[dict] = None) -> FrameResult` | 处理帧 |
| `reset_pipeline` | `() -> None` | 重置管道实例 |

---

## memory 模块

### memory.manager

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `MemoryManagerImpl` | `class` | 内存管理器实现 |
| `MemoryManagerImpl.__init__` | `()` | 初始化 |
| `MemoryManagerImpl.store_log` | `(log: ExecutionLog) -> None` | 存储日志 |
| `MemoryManagerImpl.retrieve_context` | `(current_state: State, top_k: int = 5) -> Dict[str, Any]` | 检索上下文 |
| `MemoryManagerImpl.query_graph_attribution` | `(error_pattern: str) -> Dict[str, Any]` | 查询图谱归因 |
| `MemoryManagerImpl.store_execution_log` | `(log: ExecutionLog) -> str` | 存储执行日志 |
| `MemoryManagerImpl.retrieve_execution_logs` | `(query: str, limit: int = 10) -> List[ExecutionLog]` | 检索执行日志 |
| `MemoryManagerImpl.store_hypothesis` | `(hypothesis: Hypothesis) -> str` | 存储假设 |
| `MemoryManagerImpl.retrieve_hypotheses` | `(status: Optional[str] = None) -> List[Hypothesis]` | 检索假设 |
| `MemoryManagerImpl.update_hypothesis_status` | `(hypothesis_id: str, status: str) -> bool` | 更新假设状态 |

---

## skills 模块

### skills.registry

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `SkillRegistryImpl` | `class` | 技能注册表实现 |
| `SkillRegistryImpl.__init__` | `()` | 初始化 |
| `SkillRegistryImpl.execute_skill` | `(action: Action) -> Dict[str, Any]` | 执行技能 |
| `SkillRegistryImpl.get_available_skills` | `() -> List[Dict[str, Any]]` | 获取可用技能 |
| `SkillRegistryImpl.register_new_skill` | `(skill_name: str, code_impl: str, schema_doc: str) -> bool` | 注册新技能 |
| `SkillRegistryImpl.register_skill` | `(name: str, skill_func: callable) -> None` | 注册技能 |
| `SkillRegistryImpl.get_skill` | `(name: str) -> Optional[callable]` | 获取技能 |
| `SkillRegistryImpl.list_skills` | `() -> list` | 列出所有技能 |

---

## llm 模块

### llm.provider

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `LLMProvider` | `class` | LLM提供者 |
| `LLMProvider.__init__` | `()` | 初始化 |
| `LLMProvider.generate` | `(prompt: str, messages: Optional[List[Dict]] = None, ...) -> str` | 生成文本 |
| `LLMProvider.generate_with_vision` | `(prompt: str, image_url: Optional[str] = None, ...) -> str` | 带图像生成 |
| `LLMProvider.generate_stream` | `(prompt: str, ...) -> Iterator[str]` | 流式生成 |
| `LLMProvider.embed` | `(text: str) -> List[float]` | 生成嵌入 |
| `LLMProvider.batch_embed` | `(texts: List[str]) -> List[List[float]]` | 批量嵌入 |
| `get_llm_provider` | `() -> LLMProvider` | 获取LLM提供者实例 |

---

## core 模块

### core.config

| 函数/类 | 签名 | 说明 |
|---------|------|------|
| `Settings` | `class` | 应用设置 |
| `settings` | `Settings` | 全局设置实例 |

### core.exceptions

| 异常类 | 说明 |
|--------|------|
| `PromeException` | PROME基础异常 |
| `MemoryException` | 内存操作异常 |
| `SkillException` | 技能操作异常 |
| `SandboxException` | 沙盒操作异常 |
| `LLMException` | LLM操作异常 |
| `AsyncTaskException` | 异步任务异常 |
| `TaskTimeoutException` | 任务超时异常 |
| `TaskDependencyException` | 任务依赖异常 |
| `ResourcePoolException` | 资源池异常 |
| `TaskQueueFullException` | 任务队列满异常 |
| `TaskCancelledException` | 任务取消异常 |
