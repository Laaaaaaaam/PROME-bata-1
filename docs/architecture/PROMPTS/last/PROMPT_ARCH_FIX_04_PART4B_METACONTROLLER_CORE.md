# Prompt: MetaController 职责拆分 - Part 4B

## 前置条件
已完成 Part 4A：创建辅助类（EngineStateMachine, SessionManager, MouseAutomation）

## 目标
本Part实现 `MetaController` 主类，包括 `__init__`、`start()`、`stop()` 和 `_loop()` 方法。

## 范围
- 新建：MetaController主类
- 依赖：Part 4A 创建的辅助类
- 不包含：learn_from_web、get_stats 方法

## Role
你是一位资深Python架构师，擅长大型类的单一职责重构和关注点分离。

## Context
Part 4A已创建辅助类。本Part实现MetaController主类。

## Output Format

### 新增代码：meta/controller.py（MetaController主类部分）

```python
# 在 Part 4A 的辅助类之后添加以下代码

from .storage_manager import StorageManager
from .execution_manager import ExecutionManager
from .learning_manager import LearningManager


class MetaController:
    """元控制器 - 仅负责协调和生命周期"""

    def __init__(self, cfg: MetaConfig):
        self.cfg = cfg
        self.state = EngineStateMachine()
        self.shutdown_event = asyncio.Event()
        self.task: Optional[asyncio.Task] = None
        self._initialized = False

        # 委托给专门的Manager
        self.storage = StorageManager(cfg.db_path, cfg.chroma_path)
        self.session_manager = SessionManager(get_event_bus())
        self.exploration_tracker = ExplorationTracker()

        # 延迟初始化
        self.memory_manager: Optional[MemoryManagerImpl] = None
        self.skill_registry: Optional[SkillRegistryImpl] = None
        self.execution_manager: Optional[ExecutionManager] = None
        self.learning_manager: Optional[LearningManager] = None
        self.perception: Optional[PerceptionPipeline] = None

    @property
    def distillation_engine(self):
        return self.learning_manager.distillation_engine if self.learning_manager else None

    @property
    def event_bus(self) -> UnifiedEventBus:
        return get_event_bus()

    @property
    def exploration_tracker(self) -> ExplorationTracker:
        return self._exploration_tracker

    @property
    def session_manager(self) -> SessionManager:
        return self._session_manager

    async def start(self) -> None:
        if self._initialized:
            return

        await self.storage.initialize()

        llm_provider = LLMProvider()
        self.execution_manager = ExecutionManager(
            store=self.storage.store,
            llm_provider=llm_provider
        )
        self.execution_manager.initialize_llm()
        self.execution_manager.set_graph(self.storage.graph._graph_manager)
        self.execution_manager.set_actor(Actor(MouseAutomation()))

        self.learning_manager = LearningManager(
            event_bus=get_event_bus(),
            store=self.storage.store,
            chroma=self.storage.chroma,
            graph=self.storage.graph._graph_manager,
            llm_adapter=self.execution_manager.llm_adapter
        )
        self.learning_manager.initialize_distillation()

        self.memory_manager = MemoryManagerImpl()
        self.skill_registry = SkillRegistryImpl()

        self.perception = PerceptionPipeline()
        await self.perception.warmup()
        self.perception.set_env(self.cfg.env)

        app_name = next((e for e in self.cfg.env if e not in {"digital", "windows"}), "unknown")
        await self.session_manager.start_session(app_name)

        await self.state.transition(EngineStateMachine.RUNNING)
        self._initialized = True
        self.task = asyncio.create_task(self._loop())
        logger.info("MetaController started")

    async def stop(self) -> None:
        if self.state.state == EngineStateMachine.STOPPED:
            return

        self.shutdown_event.set()

        if self.task and not self.task.done():
            try:
                await asyncio.wait_for(self.task, timeout=5.0)
            except asyncio.TimeoutError:
                self.task.cancel()
                try:
                    await self.task
                except asyncio.CancelledError:
                    pass

        app_name = self.session_manager.app_name
        await self.session_manager.end_session(app_name)

        await self.state.transition(EngineStateMachine.STOPPED)
        await self.storage.close()
        logger.info("MetaController stopped")

    async def _loop(self) -> None:
        interval = 1.0 / self.cfg.max_loop_hz

        while not self.shutdown_event.is_set():
            t0 = time.perf_counter()
            try:
                frame = await self.perception.process()
                state, is_new = await self.storage.graph.get_or_create(
                    frame.state_id, frame.elements, self.cfg.env
                )
                if is_new:
                    explored_ratio = getattr(state, 'explored_ratio', 0.0)
                    await self.exploration_tracker.check_and_publish(
                        self.event_bus, state.state_id, explored_ratio,
                        self.cfg.env, self.session_manager.app_name
                    )
                    await self.exploration_tracker.increment_and_check(
                        self.event_bus, state.state_id,
                        self.cfg.env, self.session_manager.app_name
                    )
                edge = self.execution_manager.planner.select(
                    self.storage.graph._graph_manager, state.state_id
                )
                result = await self.execution_manager.actor.execute(edge)
                await self.execution_manager.archivist.observe(state, result)
            except Exception as e:
                logger.error(f"loop error: {e}", exc_info=True)

            elapsed = time.perf_counter() - t0
            await asyncio.sleep(max(0, interval - elapsed))
```

## 验证标准
```bash
# 验证MetaController可正常导入
python -c "from prome.meta.controller import MetaController, MetaConfig"

# 验证无循环导入
python -c "import prome.core; import prome.meta; print('OK')"
```

## 回滚策略
使用 git 回滚：
```bash
git checkout HEAD -- meta/controller.py
```
