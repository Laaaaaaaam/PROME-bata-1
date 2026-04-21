# Prompt: MetaController 职责拆分 - Part 2

## 前置条件
已完成 Part 1：创建 `core/storage_manager.py`

## 目标
本Part实现第二个Manager类 `ExecutionManager`，将执行相关职责（LLMClient, Archivist, Planner, Actor）从 MetaController 中分离。

## 范围
- 新建文件：`core/execution_manager.py`
- 依赖：Part 1 创建的 `StorageManager`
- 不包含：StorageManager、LearningManager、MetaController 重构

## Role
你是一位资深Python架构师，擅长大型类的单一职责重构和关注点分离。

## Context
PROME项目 `meta/controller.py` 中的 `MetaController` 类承担了12种以上职责，严重违反单一职责原则（SRP）。

**本Part需要分离的职责：**
1. LLMClient LLM客户端
2. LLMAdapter LLM适配器
3. Archivist 归档代理
4. Planner 规划器
5. Actor 执行器

## Output Format

### 新建文件：core/execution_manager.py

```python
"""
执行管理器
职责：LLM交互、归档、规划、执行
"""
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from ..world_state.sqlite_store import SQLiteStore
    from ..world_state.graph_manager import GraphManager
    from ..brains.archivist import Archivist
    from ..brains.planner import Planner
    from ..brains.actor import Actor
    from ..llm.provider import LLMProvider

class ExecutionManager:
    """执行管理 - 单一职责"""

    def __init__(
        self,
        store: "SQLiteStore",
        llm_provider: Optional["LLMProvider"] = None
    ):
        self.store = store
        self._llm_provider = llm_provider

        self._llm_client: Optional["LLMClient"] = None
        self._llm_adapter: Optional["LLMAdapter"] = None
        self._archivist: Optional["Archivist"] = None
        self._planner: Optional["Planner"] = None
        self._actor: Optional["Actor"] = None

    def initialize_llm(self) -> None:
        """初始化LLM组件"""
        from ..llm.provider import LLMProvider
        from .llm_adapter import LLMClient, LLMAdapter

        if self._llm_provider is None:
            self._llm_provider = LLMProvider()

        self._llm_client = LLMClient(self._llm_provider)
        self._llm_adapter = LLMAdapter(self._llm_client)

    def set_graph(self, graph: "GraphManager") -> None:
        """设置图管理器并初始化相关组件"""
        self.graph = graph
        self._archivist = Archivist(self.store, self._llm_client)
        self._planner = Planner(graph)

    def set_actor(self, actor: "Actor") -> None:
        """设置执行器"""
        self._actor = actor

    @property
    def archivist(self) -> "Archivist":
        if self._archivist is None:
            raise RuntimeError("Archivist not initialized. Call set_graph() first.")
        return self._archivist

    @property
    def planner(self) -> "Planner":
        if self._planner is None:
            raise RuntimeError("Planner not initialized. Call set_graph() first.")
        return self._planner

    @property
    def actor(self) -> "Actor":
        if self._actor is None:
            raise RuntimeError("Actor not initialized. Call set_actor() first.")
        return self._actor

    @property
    def llm_adapter(self) -> "LLMAdapter":
        if self._llm_adapter is None:
            raise RuntimeError("LLM adapter not initialized. Call initialize_llm() first.")
        return self._llm_adapter
```

## 验证标准
```bash
# 验证新文件可导入
python -c "from prome.core.execution_manager import ExecutionManager"

# 验证与Part1的集成
python -c "from prome.core.storage_manager import StorageManager; from prome.core.execution_manager import ExecutionManager"
```

## 回滚策略
删除 `core/execution_manager.py` 文件即可回滚。
