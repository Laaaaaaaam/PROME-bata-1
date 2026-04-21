# PROME架构优化 - P2任务：配置源抽象与类型注解

## Context

1. `UnifiedConfig` 的配置源链硬编码（缓存→Settings→AgentConfig→环境变量）
2. 多处 `Any` 类型注解，放弃类型安全

## Objective

定义 `ConfigSource` Protocol支持可插拔配置源；全面替换 `Any` 为 Protocol。

## Response Format

### Part A: ConfigSource Protocol

**步骤1**: 在 `protocols.py` 添加

```python
class ConfigSource(Protocol):
    def get(self, key: str) -> Optional[Any]: ...
    def set(self, key: str, value: Any) -> None: ...

class MemoryConfigSource:
    def __init__(self): self._store: Dict[str, Any] = {}
    def get(self, key: str) -> Optional[Any]: return self._store.get(key)
    def set(self, key: str, value: Any) -> None: self._store[key] = value

class EnvironmentConfigSource:
    def get(self, key: str) -> Optional[Any]:
        import os
        return os.environ.get(key.upper())
```

**步骤2**: 重构 `UnifiedConfig`

```python
class UnifiedConfig:
    def __init__(self, sources: List[ConfigSource] = None):
        self._sources = sources or [MemoryConfigSource(), EnvironmentConfigSource()]
        self._cache: Dict[str, Any] = {}

    def get(self, key: str, default: Any = None) -> Any:
        if key in self._cache:
            return self._cache[key]
        for src in self._sources:
            val = src.get(key)
            if val is not None:
                self._cache[key] = val
                return val
        return default

    def set(self, key: str, value: Any) -> None:
        self._cache[key] = value
        for src in self._sources:
            if hasattr(src, 'set'):
                src.set(key, value)
```

### Part B: 替换 Any 类型注解

**protocols.py** 中已定义所有Protocol，使用 `@runtime_checkable` 确保类型安全：

```python
@runtime_checkable
class ActorProtocol(Protocol):
    async def execute(self, edge: Any) -> Any: ...
    def _run(self, action_dict: Dict[str, Any]) -> bool: ...

class UnifiedSkillExecutor:
    def __init__(
        self,
        actor: Optional[ActorProtocol] = None,  # 替换 Any
        skill_registry: Optional[SkillRegistryProtocol] = None,  # 替换 Any
    ): ...
```

### 验证

```bash
python -c "
from prome.core.protocols import ActorProtocol, SkillRegistryProtocol
from prome.brains.actor import Actor
from prome.skills.registry import SkillRegistryImpl
print(isinstance(Actor(), ActorProtocol))  # True
print(isinstance(SkillRegistryImpl(), SkillRegistryProtocol))  # True
"
python -m pytest tests/core/ -v --tb=short 2>&1 | Select-Object -Last 5
```

## Verification Criteria

- [ ] 可注入自定义ConfigSource
- [ ] `isinstance(obj, Protocol)` 对所有实现类返回True
- [ ] 无残留 `Optional[Any]` 用于外部依赖
- [ ] 159个测试通过

## Rollback

```bash
git checkout HEAD -- src/prome/core/protocols.py
git checkout HEAD -- src/prome/core/unified_config.py
```

## Notes

- ConfigSource 使用 Protocol 允许任意实现，无需继承基类
- 运行时类型检查 `isinstance(obj, Protocol)` 需要 `@runtime_checkable`
- 建议添加 `PriorityConfigSource` 支持优先级配置源链
