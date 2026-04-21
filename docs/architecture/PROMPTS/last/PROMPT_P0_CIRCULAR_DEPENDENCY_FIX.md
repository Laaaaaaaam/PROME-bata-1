# PROME架构优化 - P0任务：消除循环依赖

## Context

PROME系统中 `prome.core` 与 `prome.memory`、`prome.skills` 存在包级循环依赖：

- `core.unified_memory` → `memory.manager` → `core.schemas`
- `core.unified_executor` → `skills.registry` → `core.schemas`

`core.schemas` 是纯数据模型，被所有模块依赖，形成循环。

## Objective

将 `core/schemas.py` 等基础模块迁移到 `prome.foundation` 子包，消除循环依赖。

## Response Format

### 1. 分析阶段

列出每个参与循环的模块，按依赖深度排序：

```markdown
## 循环依赖分析

| 优先级 | 模块 | 被依赖次数 | 迁移难度 |
|--------|------|------------|----------|
| P0 | schemas | N | 低 |
```

### 2. 实施阶段

**步骤1**: 创建 `src/prome/foundation/__init__.py`

**步骤2**: 迁移文件

```bash
cp src/prome/core/schemas.py src/prome/foundation/schemas.py
```

**步骤3**: 更新 `core/__init__.py` re-export

```python
# 从
from .schemas import Action
# 改为
from ..foundation.schemas import Action
```

**步骤4**: 查找所有依赖方

```bash
grep -r "from.*core.*schemas import" src/prome/
grep -r "from \.\.core.*schemas import" src/prome/
```

**步骤5**: 更新所有导入路径

| 原导入                            | 新导入                                  |
| ------------------------------ | ------------------------------------ |
| `from ..core.schemas import X` | `from ..foundation.schemas import X` |

### 3. 验证

```bash
python -c "from prome.foundation import Action, State, ExecutionLog"
python -c "import prome.core; import prome.memory; import prome.skills"
python -m pytest tests/ -v --tb=short 2>&1 | Select-Object -Last 5
```

## Verification Criteria

- [ ] `python -c "from prome.foundation import Action"` 成功
- [ ] 无循环依赖ImportError
- [ ] 159个测试全部通过

## Rollback

```bash
git checkout HEAD -- src/prome/foundation/
git checkout HEAD -- src/prome/core/schemas.py
# 恢复所有导入语句
```

## Notes

- 先分析再实施，确保不遗漏任何依赖方
- 使用grep验证所有导入已更新
- 保持向后兼容：旧导入路径可通过 `core/__init__.py` re-export 保留
