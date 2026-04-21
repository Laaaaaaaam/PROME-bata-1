# Prompt: MetaController 职责拆分 - Part 3

## 前置条件
已完成 Part 1 和 Part 2：创建 `StorageManager` 和 `ExecutionManager`

## 目标
本Part实现第三个Manager类 `LearningManager`，将学习相关职责（DistillationEngine, WebLearningTask）从 MetaController 中分离。

## 范围
- 新建文件：`core/learning_manager.py`
- 依赖：Part 1 和 Part 2
- 不包含：MetaController 重构

## Role
你是一位资深Python架构师，擅长大型类的单一职责重构和关注点分离。

## Context
PROME项目 `meta/controller.py` 中的 `MetaController` 类承担了12种以上职责，严重违反单一职责原则（SRP）。

**本Part需要分离的职责：**
1. DistillationEngine 蒸馏引擎
2. WebLearningTask 网页学习任务

## Output Format

### 新建文件：core/learning_manager.py

```python
"""
学习管理器
职责：知识蒸馏、网页学习任务管理
"""
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.event_bus import UnifiedEventBus
    from ..world_state.sqlite_store import SQLiteStore
    from ..memory.chroma_vector_db import ChromaVectorDB
    from ..world_state.graph_manager import GraphManager
    from ..distillation.engine import DistillationEngine

class LearningManager:
    """学习管理 - 单一职责"""

    def __init__(
        self,
        event_bus: "UnifiedEventBus",
        store: "SQLiteStore",
        chroma: "ChromaVectorDB",
        graph: "GraphManager",
        llm_adapter: "LLMAdapter"
    ):
        self.event_bus = event_bus
        self.store = store
        self.chroma = chroma
        self.graph = graph
        self._llm_adapter = llm_adapter
        self._distillation_engine: Optional["DistillationEngine"] = None
        self._web_learning_task: Optional["WebLearningTask"] = None

    def initialize_distillation(self) -> None:
        """初始化蒸馏引擎"""
        from ..distillation.engine import DistillationEngine

        self._distillation_engine = DistillationEngine(
            bus=self.event_bus,
            store=self.store,
            chroma=self.chroma,
            graph=self.graph,
            llm=self._llm_adapter
        )

    def create_web_learning_task(
        self,
        actor,
        perception,
        graph_manager,
        memory_manager,
        llm_provider,
        skill_writer,
    ) -> "WebLearningTask":
        """创建网页学习任务"""
        from ..browser.learning import WebLearningTask

        self._web_learning_task = WebLearningTask(
            actor=actor,
            perception=perception,
            graph_manager=graph_manager,
            memory_manager=memory_manager,
            llm_provider=llm_provider,
            skill_writer=skill_writer,
            event_bus=self.event_bus,
            distillation_engine=self._distillation_engine
        )
        return self._web_learning_task

    @property
    def distillation_engine(self) -> "DistillationEngine":
        if self._distillation_engine is None:
            raise RuntimeError("DistillationEngine not initialized")
        return self._distillation_engine

    @property
    def web_learning_task(self) -> Optional["WebLearningTask"]:
        return self._web_learning_task
```

## 验证标准
```bash
# 验证新文件可导入
python -c "from prome.core.learning_manager import LearningManager"

# 验证与Part1、Part2的集成
python -c "
from prome.core.storage_manager import StorageManager
from prome.core.execution_manager import ExecutionManager
from prome.core.learning_manager import LearningManager
print('All managers imported successfully')
"
```

## 回滚策略
删除 `core/learning_manager.py` 文件即可回滚。
