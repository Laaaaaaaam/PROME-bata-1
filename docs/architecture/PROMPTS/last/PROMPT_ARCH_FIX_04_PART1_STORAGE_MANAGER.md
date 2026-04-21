# Prompt: MetaController 职责拆分 - Part 1

## 前置条件
无

## 目标
本Part实现第一个Manager类 `StorageManager`，将持久化相关职责（SQLiteStore, ChromaDB, GraphManager）从 MetaController 中分离。

## 范围
- 新建文件：`core/storage_manager.py`
- 不包含：ExecutionManager、LearningManager
- 不包含：MetaController 重构

## Role
你是一位资深Python架构师，擅长大型类的单一职责重构和关注点分离。

## Context
PROME项目 `meta/controller.py` 中的 `MetaController` 类承担了12种以上职责，严重违反单一职责原则（SRP）。

**本Part需要分离的职责：**
1. SQLiteStore 持久化管理
2. ChromaVectorDB 向量存储管理
3. GraphManager 图谱管理

## Output Format

### 新建文件：core/storage_manager.py

```python
"""
持久化存储管理器
职责：数据库初始化、连接管理、资源清理
"""
from typing import Optional, TYPE_CHECKING
import asyncio

if TYPE_CHECKING:
    from ..world_state.sqlite_store import SQLiteStore
    from ..memory.chroma_vector_db import ChromaVectorDB
    from ..world_state.graph_manager import GraphManager

class StorageManager:
    """持久化存储管理 - 单一职责"""

    def __init__(self, db_path: str, chroma_path: str):
        self.db_path = db_path
        self.chroma_path = chroma_path
        self.store: Optional["SQLiteStore"] = None
        self.chroma: Optional["ChromaVectorDB"] = None
        self.graph: Optional["WorldStateGraph"] = None

    async def initialize(self) -> None:
        """初始化所有存储组件"""
        from ..world_state.sqlite_store import SQLiteStore
        from ..memory.chroma_vector_db import ChromaVectorDB
        from .world_state_graph import WorldStateGraph

        self.store = SQLiteStore(self.db_path)
        await self.store.initialize()

        self.chroma = ChromaVectorDB(self.chroma_path)

        self.graph = WorldStateGraph(self.store)
        await self.graph.initialize()

    async def close(self) -> None:
        """关闭所有存储连接"""
        if self.store:
            await self.store.close()

    @property
    def is_initialized(self) -> bool:
        return self.store is not None
```

## 验证标准
```bash
# 验证新文件可导入
python -c "from prome.core.storage_manager import StorageManager"
```

## 回滚策略
删除 `core/storage_manager.py` 文件即可回滚。
