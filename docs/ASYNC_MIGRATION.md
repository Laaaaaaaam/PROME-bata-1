# LLM 异步调用迁移指南

## 概述

本次迁移将整个系统从同步 LLM 调用统一迁移到异步 API，包括 `LLMDecisionStrategy`、`CouncilDecisionStrategy` 以及所有使用 LLM 的模块。

## 迁移内容

### 1. 核心 LLM Provider 异步支持

#### 新版 LLMProvider (`src/prome/llm/provider.py`)
添加了以下异步方法：
- `async_generate()` - 异步版本的 generate 方法
- `async_generate_thinking()` - 异步思考模式
- `async_generate_code()` - 异步代码生成

#### 旧版 LLMProvider (`src/prome/core/llm_provider.py`)
添加了：
- `LLMProvider.async_generate()` - 异步版本
- `CloudLLMProvider.async_generate()` - 云端版本异步支持

### 2. 决策策略异步迁移

#### LLMDecisionStrategy (`src/prome/core/strategies/decision.py`)
```python
async def decide(self, goal, state, perception_result, memory, executor):
    # 优先使用异步 API
    if hasattr(self._llm, 'async_generate'):
        response = await self._llm.async_generate(prompt)
    else:
        response = self._llm.generate(prompt)
```

#### CouncilDecisionStrategy (`src/prome/core/council_minimal.py`)
- `ProposalGenerator.generate_proposal()` - 使用异步调用
- `SelfArbiter.critique()` - 使用异步调用

### 3. Loop 模块异步支持

#### InnerLoop (`src/prome/loops/inner.py`)
添加了 `async_step()` 方法：
```python
async def async_step(self, current_state, goal):
    # 使用异步 LLM 调用
    if hasattr(self.llm_client, 'async_generate'):
        llm_response = await self.llm_client.async_generate(react_prompt)
```

#### MiddleLoop (`src/prome/loops/middle.py`)
添加了 `async_run()` 方法：
```python
async def async_run(self, execution_log):
    # 使用异步 LLM 调用
    if hasattr(self.llm_provider, 'async_generate'):
        analysis = await self.llm_provider.async_generate(prompt)
```

### 4. 协议更新

#### LLMProviderProtocol (`src/prome/core/protocols.py`)
```python
@runtime_checkable
class LLMProviderProtocol(Protocol):
    def generate(self, prompt: str) -> Any:
        ...
    
    async def async_generate(self, prompt: str) -> Any:
        ...
```

### 5. 异步工具模块

新增 `src/prome/core/async_utils.py`，提供：

#### run_in_executor
```python
async def run_in_executor(func, *args, **kwargs):
    """在事件循环执行器中运行同步函数"""
```

#### to_thread
```python
async def to_thread(func, *args, **kwargs):
    """asyncio.to_thread 的兼容实现"""
```

#### AsyncLLMWrapper
```python
class AsyncLLMWrapper:
    """为同步 LLM 提供异步包装"""
    
    def __init__(self, sync_llm):
        self._sync_llm = sync_llm
    
    async def async_generate(self, *args, **kwargs):
        return await to_thread(self._sync_llm.generate, *args, **kwargs)
```

#### make_async_compatible
```python
def make_async_compatible(llm_provider):
    """确保 LLM 提供者支持异步调用"""
    if hasattr(llm_provider, 'async_generate'):
        return llm_provider
    return AsyncLLMWrapper(llm_provider)
```

#### batch_async_generate
```python
async def batch_async_generate(llm_provider, prompts, **kwargs):
    """批量异步生成 - 并发执行多个 LLM 调用"""
```

## 使用示例

### 1. 基本异步调用
```python
from prome.llm.provider import LLMProvider

llm = LLMProvider()

# 异步调用
response = await llm.async_generate("你的提示词")
```

### 2. 决策策略
```python
from prome.core.strategies.decision import LLMDecisionStrategy

strategy = LLMDecisionStrategy(llm_provider)
action = await strategy.decide(goal, state, perception, memory, executor)
```

### 3. 会谈决策
```python
from prome.core.council_minimal import CouncilDecisionStrategy

strategy = CouncilDecisionStrategy(llm_provider)
action = await strategy.decide(goal, state, perception, memory, executor)
```

### 4. Inner Loop 异步执行
```python
from prome.loops.inner import InnerLoop

loop = InnerLoop(memory, skills, llm_client)
new_state = await loop.async_step(current_state, goal)
```

### 5. 包装同步 LLM
```python
from prome.core.async_utils import make_async_compatible

# 如果 LLM 只有同步方法
sync_llm = SomeSyncLLM()
async_llm = make_async_compatible(sync_llm)

# 现在可以使用异步调用
response = await async_llm.async_generate("prompt")
```

### 6. 批量异步生成
```python
from prome.core.async_utils import batch_async_generate

prompts = ["prompt1", "prompt2", "prompt3"]
results = await batch_async_generate(llm, prompts)
# 并发执行，返回结果列表
```

## 向后兼容性

所有异步实现都保持了向后兼容：
- 原有的同步方法（`generate`）保持不变
- 新增异步方法（`async_generate`）
- 使用 `hasattr` 检测自动选择异步或同步路径
- 旧代码无需修改即可继续运行

## 迁移步骤

### 阶段 1：添加异步支持（已完成）
- ✅ 为 LLMProvider 添加异步方法
- ✅ 更新协议定义
- ✅ 创建异步工具模块

### 阶段 2：核心策略迁移（已完成）
- ✅ LLMDecisionStrategy 迁移
- ✅ CouncilDecisionStrategy 迁移

### 阶段 3：Loop 模块迁移（已完成）
- ✅ InnerLoop 添加 async_step
- ✅ MiddleLoop 添加 async_run

### 阶段 4：其他模块迁移（部分完成）
- ⚠️ browser.learning 模块（待迁移）
- ⚠️ skills.self_writer 模块（待迁移）
- ⚠️ meta.controller 模块（待迁移）

### 阶段 5：全面测试（进行中）
- ✅ 异步工具单元测试通过
- ⚠️ 集成测试待完成

## 性能优势

异步调用带来的好处：

1. **非阻塞 I/O** - LLM 调用不会阻塞事件循环
2. **并发执行** - 可同时发起多个 LLM 请求
3. **更好的资源利用** - 线程池管理底层 I/O
4. **可扩展性** - 更容易构建高并发系统

## 注意事项

1. **Python 版本要求** - 需要 Python 3.9+
2. **事件循环** - 必须在 async 上下文中调用异步方法
3. **线程安全** - 确保 LLM 客户端是线程安全的
4. **错误处理** - 异步异常需要使用 try/except 捕获

## 测试

运行异步功能测试：
```bash
python tests/test_async_standalone.py
```

## 相关文件

### 修改的文件
- `src/prome/llm/provider.py` - 添加异步方法
- `src/prome/core/llm_provider.py` - 添加异步支持
- `src/prome/core/strategies/decision.py` - 迁移到异步
- `src/prome/core/council_minimal.py` - 迁移到异步
- `src/prome/loops/inner.py` - 添加异步 step
- `src/prome/loops/middle.py` - 添加异步 run
- `src/prome/core/protocols.py` - 更新协议

### 新增的文件
- `src/prome/core/async_utils.py` - 异步工具模块
- `tests/test_async_standalone.py` - 异步功能测试

## 后续工作

1. 迁移剩余模块（browser、skills、meta）
2. 添加集成测试验证端到端功能
3. 性能基准测试对比同步/异步
4. 文档完善和示例代码

## 参考

- [asyncio 官方文档](https://docs.python.org/3/library/asyncio.html)
- [asyncio.to_thread](https://docs.python.org/3/library/asyncio-task.html#asyncio.to_thread)
- [run_in_executor](https://docs.python.org/3/library/asyncio-eventloop.html#asyncio.loop.run_in_executor)
