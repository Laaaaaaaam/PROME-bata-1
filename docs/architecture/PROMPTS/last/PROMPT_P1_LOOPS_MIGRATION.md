# PROME架构优化 - P1任务：迁移Loops子系统

## Context

当前迁移状态：

| 文件                      | 状态  | 旧依赖                                  |
| ----------------------- | --- | ------------------------------------ |
| inner.py                | 半迁移 | MemoryManagerImpl, SkillRegistryImpl |
| middle.py               | 未迁移 | MemoryManagerImpl                    |
| outer.py                | 未迁移 | MemoryManagerImpl, SkillRegistryImpl |
| enhanced_middle_loop.py | 未迁移 | ChromaVectorDB                       |
| orchestrator.py         | 半迁移 | MemoryManagerImpl, SkillRegistryImpl |

## Objective

将所有loops模块完全迁移到统一模块，消除对旧系统的直接依赖。

## Response Format

### 1. 迁移规则

| 旧代码                                               | 新代码                                                          |
| ------------------------------------------------- | ------------------------------------------------------------ |
| `from ..memory.manager import MemoryManagerImpl`  | `from ..core.unified_memory import UnifiedMemorySystem`      |
| `from ..skills.registry import SkillRegistryImpl` | `from ..core.unified_executor import UnifiedSkillExecutor`   |
| `self.memory = MemoryManagerImpl()`               | `self.memory = UnifiedMemorySystem(memory_manager_instance)` |

### 2. 实施步骤

**inner.py 迁移**:

```python
# 迁移前
from ..memory.manager import MemoryManagerImpl
from ..skills.registry import SkillRegistryImpl
self.memory = MemoryManagerImpl()
self.skills = SkillRegistryImpl()

# 迁移后
from ..core.unified_memory import UnifiedMemorySystem
from ..core.unified_executor import UnifiedSkillExecutor
self.memory = UnifiedMemorySystem()
self._skill_executor = UnifiedSkillExecutor(skill_registry=skills)
```

**enhanced_middle_loop.py 迁移**:

```python
# 迁移前
from ..memory.chroma_vector_db import ChromaVectorDB
self.vector_db = ChromaVectorDB(...)

# 迁移后
from ..core.unified_memory import UnifiedMemorySystem
self.memory = UnifiedMemorySystem(vector_db_instance)
# 替换: self.vector_db.retrieve_similar_errors(...)
# 为: self.memory.get_long_term_memory(...)
```

### 3. 验证

```bash
# 检查无直接导入旧实现
grep -r "from.*memory.manager import" src/prome/loops/
grep -r "from.*skills.registry import" src/prome/loops/
grep -r "from.*chroma_vector_db import" src/prome/loops/
python -m pytest tests/ -v --tb=short 2>&1 | Select-Object -Last 5
```

## Verification Criteria

- [ ] `grep` 无结果（无直接导入旧实现）
- [ ] 159个测试通过
- [ ] loops子系统功能正常

## Rollback

```bash
git checkout HEAD -- src/prome/loops/
```

## Notes

- 保持API兼容：UnifiedMemorySystem 提供与 MemoryManagerImpl 兼容的接口
- 先迁移一个文件验证，再批量迁移其他文件
- 如有兼容性问题，在 UnifiedMemorySystem 中添加适配器方法
