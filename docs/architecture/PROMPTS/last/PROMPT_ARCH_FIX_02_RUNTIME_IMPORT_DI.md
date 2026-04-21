# Prompt: 运行时导入依赖注入重构

## Role

你是一位资深Python后端工程师，擅长依赖注入模式重构和代码解耦。

## Context

PROME项目 `memory/vector_db.py` 存在运行时动态导入（Runtime Import）问题，违反依赖注入原则，增加测试难度。

**问题代码（memory/vector_db.py 第74-80行）：**

```python
def _generate_embedding(self, text: str) -> Optional[List[float]]:
    """Generate embedding for text"""
    try:
        from prome.llm.provider import LLMProvider  # 运行时导入 ❌
        llm = LLMProvider()
        return llm.embed(text)
    except Exception:
        return None
```

## Objective

将运行时导入改为构造函数注入（Constructor Injection），提高代码可测试性和模块独立性。

## Constraints

- 保持向后兼容：在 LLMProvider 未提供时，延迟初始化
- 使用 TYPE_CHECKING 避免循环导入
- 保持原有功能不变
- 添加类型提示

## Output Format

### 重构代码

#### 1. memory/vector_db.py 重构

```python
from typing import List, Optional, TYPE_CHECKING
from ..foundation.schemas import ExecutionLog, Hypothesis
from ..core.config import settings

if TYPE_CHECKING:
    from ..llm.provider import LLMProvider

class VectorDB:
    def __init__(
        self,
        llm_provider: Optional["LLMProvider"] = None
    ):
        self.enabled = bool(settings.pinecone_api_key)
        self._llm_provider = llm_provider

        if self.enabled:
            import pinecone
            pinecone.init(
                api_key=settings.pinecone_api_key,
                environment=settings.pinecone_environment
            )
            self.index = pinecone.Index("prome-memories")

    def _get_llm_provider(self) -> "LLMProvider":
        if self._llm_provider is None:
            from ..llm.provider import LLMProvider
            self._llm_provider = LLMProvider()
        return self._llm_provider

    def store_execution_log(self, log: ExecutionLog) -> str:
        if not self.enabled:
            return str(log.log_id)

        embedding = self._generate_embedding(str(log))
        if not embedding:
            return str(log.log_id)

        self.index.upsert([
            (str(log.log_id), embedding, {
                "type": "execution_log",
                "timestamp": log.timestamp.isoformat(),
                "skill_name": log.action.skill_name,
                "success": log.success
            })
        ])
        return str(log.log_id)

    def store_hypothesis(self, hypothesis: Hypothesis) -> str:
        if not self.enabled:
            return str(hypothesis.hypothesis_id)

        embedding = self._generate_embedding(str(hypothesis))
        if not embedding:
            return str(hypothesis.hypothesis_id)

        self.index.upsert([
            (str(hypothesis.hypothesis_id), embedding, {
                "type": "hypothesis",
                "timestamp": hypothesis.created_at.isoformat(),
                "status": hypothesis.status
            })
        ])
        return str(hypothesis.hypothesis_id)

    def retrieve_similar(self, query: str, limit: int = 10) -> List[str]:
        if not self.enabled:
            return []

        embedding = self._generate_embedding(query)
        if not embedding:
            return []

        results = self.index.query(
            vector=embedding,
            top_k=limit,
            include_metadata=True
        )

        return [match['id'] for match in results['matches']]

    def _generate_embedding(self, text: str) -> Optional[List[float]]:
        try:
            llm = self._get_llm_provider()
            return llm.embed(text)
        except Exception:
            return None
```

#### 2. core/unified_memory.py 更新

```python
# 在 UnifiedMemorySystem 中添加 llm_provider 参数
class UnifiedMemorySystem:
    def __init__(
        self,
        core_memory: Optional[MemoryProtocol] = None,
        state_manager: Optional[StateManagerProtocol] = None,
        llm_provider: Optional["LLMProvider"] = None,
    ):
        self._core = core_memory
        self._state_manager = state_manager
        self._llm_provider = llm_provider

    def _ensure_core(self) -> MemoryProtocol:
        if self._core is None:
            from ..memory.manager import MemoryManagerImpl
            self._core = MemoryManagerImpl(llm_provider=self._llm_provider)
        return self._core
```

### 验证测试

```python
# 测试1: 默认行为（向后兼容）
db = VectorDB()
assert db._get_llm_provider() is not None

# 测试2: 注入mock
class MockLLM:
    def embed(self, text): return [0.1, 0.2]

mock_llm = MockLLM()
db = VectorDB(llm_provider=mock_llm)
assert db._get_llm_provider() is mock_llm

# 测试3: 延迟初始化仍可用
db2 = VectorDB()
result = db2._generate_embedding("test query")
assert result is None or isinstance(result, list)
```

### 影响分析

需要更新的文件：

- `memory/vector_db.py`
- `core/unified_memory.py`
- `meta/controller.py` 中的实例化代码（如有）

## Reasoning Steps

1. 分析当前 VectorDB 依赖 LLMProvider 的方式
2. 设计延迟初始化模式（Lazy Initialization）
3. 添加可选构造函数参数
4. 使用 TYPE_CHECKING 避免循环导入
5. 验证向后兼容性
