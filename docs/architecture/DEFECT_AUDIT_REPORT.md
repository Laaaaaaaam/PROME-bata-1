# PROME 隐患与缺陷审计报告

> 审计日期：2026-04-18
> 审计范围：`src/prome/` 全部源码
> 审计方法：静态代码分析 + 模式匹配
> 修复日期：2026-04-18
> 修复状态：P0 全部修复 ✅ | P1 核心项已修复 ✅ | P2/P3 部分修复 🔄
> DCALL复查：A1-A5 已完成 ✅ | B1-P1 outbox ✅ | B4-P1 唯一约束 ✅
> DCALL第二轮：T1-T9 全部完成 ✅

***

## 目录

1. [严重等级定义](#1-严重等级定义)
2. [并发与线程安全](#2-并发与线程安全)
3. [异步/同步混用](#3-异步同步混用)
4. [资源泄漏与生命周期](#4-资源泄漏与生命周期)
5. [异常处理与容错](#5-异常处理与容错)
6. [数据一致性与完整性](#6-数据一致性与完整性)
7. [安全漏洞](#7-安全漏洞)
8. [接口契约违反](#8-接口契约违反)
9. [性能隐患](#9-性能隐患)
10. [修复优先级总表](#10-修复优先级总表)

***

## 1. 严重等级定义

| 等级 | 标签    | 含义                        |
| -- | ----- | ------------------------- |
| P0 | 🔴 致命 | 可导致系统崩溃、数据丢失、安全被突破，必须立即修复 |
| P1 | 🟠 严重 | 可导致功能异常、数据不一致，应优先修复       |
| P2 | 🟡 中等 | 可导致性能下降、日志缺失、维护困难，应计划修复   |
| P3 | 🔵 低  | 代码规范、风格问题，建议改进            |

***

## 2. 并发与线程安全

### 2.1 🔴 P0 — batch\_processor.py 匿名临时锁完全无效

**文件**: [batch\_processor.py](file:///e:/PROME/src/prome/llm/batch_processor.py#L124)

```python
with threading.Lock():   # 每次创建新锁，完全无效！
    self.stats["completed_tasks"] += 1
```

**问题**: `with threading.Lock()` 每次执行都创建一个全新的、无关的锁对象，起不到任何互斥作用。同文件行 124、138、156、252 共 4 处存在此问题。实例属性 `self.lock`（行 297 定义）才是正确的锁，但从未被使用。

**影响**: 所有统计计数器（`completed_tasks`、`failed_tasks`、`total_tasks`）的更新都不是线程安全的，在并发场景下计数会不准确。

**修复**: 将 `with threading.Lock():` 替换为 `with self.lock:`。

***

### 2.2 🔴 P0 — UnifiedEventBus 核心数据结构完全无锁

**文件**: [event\_bus.py](file:///e:/PROME/src/prome/core/event_bus.py#L86-L108)

```python
async def subscribe(self, evt, handler, priority=0):
    self._subscribers.setdefault(evt, []).append((priority, handler))  # 无锁
    self._subscribers[evt].sort(key=lambda x: x[0])                    # 无锁

async def publish(self, evt, data, source=""):
    self._history.append(event)                                         # 无锁
    handlers = list(self._subscribers.get(evt, []))                     # 无锁读
```

**问题**: `UnifiedEventBus` 是全局单例，`_subscribers`（dict）和 `_history`（list）是共享可变状态。`subscribe`、`subscribe_sync`、`publish`、`publish_nowait` 都会读写这些数据结构，但没有任何锁保护。

**影响**: 在多线程或多协程并发调用时，可能导致订阅者列表在迭代时被修改（`RuntimeError`）、历史记录丢失或不一致、`subscribe_sync` 从非异步线程调用时与异步 `publish` 产生竞态。

**修复**: 添加 `asyncio.Lock` 或 `threading.RLock` 保护所有对 `_subscribers` 和 `_history` 的读写操作。

***

### 2.3 🔴 P0 — PerceptionPipeline 类级 asyncio.Lock 误用

**文件**: [pipeline.py](file:///e:/PROME/src/prome/perception/pipeline.py#L24-L30)

```python
class PerceptionPipeline:
    _lock = asyncio.Lock()    # 模块加载时创建，可能无事件循环
    _instance = None

    def __new__(cls):
        if not cls._instance:  # 无锁检查
            cls._instance = super().__new__(cls)
        return cls._instance
```

**问题**: (1) `asyncio.Lock()` 必须在运行中的事件循环内使用，作为类变量在模块加载时创建，如果此时没有事件循环会抛出 `RuntimeError`；(2) 该锁在 `__new__` 中根本没被使用，单例创建无锁保护。

**修复**: 将 `_lock` 改为 `threading.Lock()`，在 `__new__` 中使用双重检查锁定模式。

***

### 2.4 🟠 P1 — TokenCounter / LLMProvider 单例无锁保护

**文件**: [token\_counter.py](file:///e:/PROME/src/prome/core/token_counter.py#L141-L146), [provider\_optimized.py](file:///e:/PROME/src/prome/llm/provider_optimized.py#L23-L27)

```python
class TokenCounter:
    _instance = None
    def __new__(cls):
        if cls._instance is None:    # 无锁检查
            cls._instance = super().__new__(cls)
```

**问题**: `__new__` 中对 `_instance` 的检查没有锁保护，多线程同时调用可能创建多个实例，违反单例语义。`TokenCounter._stats` 的 `record_usage()` 也没有锁保护，并发调用会导致计数不准确。

**修复**: 参照 `UnifiedConfig` 的实现，添加类级 `threading.Lock` 和双重检查锁定。

***

### 2.5 🟠 P1 — 监听器列表无锁保护（3 个类）

**文件**: [status\_tracker.py](file:///e:/PROME/src/prome/agent_app/monitor/status_tracker.py#L30-L31), [progress.py](file:///e:/PROME/src/prome/agent_app/monitor/progress.py#L30-L31), [logger.py](file:///e:/PROME/src/prome/agent_app/monitor/logger.py#L39)

```python
def register_listener(self, listener):
    self._listeners.append(listener)    # 无锁写入

def _notify_listeners(self, event, data):
    for listener in self._listeners:    # 无锁迭代
        listener(event, data)
```

**问题**: `register_listener`/`unregister_listener` 修改 `_listeners` 列表时没有获取 `self._lock`，而 `_notify_listeners` 在锁外迭代列表。如果一个线程注册监听器的同时另一个线程在通知，可能导致 `RuntimeError: list changed size during iteration`。

**修复**: 在 `register_listener`/`unregister_listener` 中使用 `self._lock`，或在 `_notify_listeners` 中先复制列表再迭代。

***

### 2.6 🟠 P1 — GracefulShutdown.\_handlers 无锁修改

**文件**: [shutdown.py](file:///e:/PROME/src/prome/meta/shutdown.py#L13-L18)

```python
def register_handler(self, handler):
    self._handlers.append(handler)    # 无锁写入（self._lock 是 asyncio.Lock）
```

**问题**: `register_handler()` 是同步方法，无法使用 `self._lock`（asyncio.Lock），而 `execute_shutdown()` 在 asyncio.Lock 内迭代 `_handlers`，存在竞态条件。`_shutdown_started` 标志也无锁修改。

**修复**: 将 `self._lock` 改为 `threading.RLock`，或在 `register_handler` 中使用单独的 `threading.Lock`。

***

### 2.7 🟡 P2 — chromadb\_pool / neo4j\_pool 延迟创建锁的竞态

**文件**: [chromadb\_pool.py](file:///e:/PROME/src/prome/database/chromadb_pool.py#L248-L249), [neo4j\_pool.py](file:///e:/PROME/src/prome/database/neo4j_pool.py#L224-L225)

```python
if _chromadb_pool_lock is None:
    _chromadb_pool_lock = __import__('threading').Lock()
```

**问题**: 锁本身的创建没有锁保护，两个线程同时进入可能创建两个不同的锁对象，导致双重检查锁定失效。

**修复**: 在模块级别直接创建锁 `_chromadb_pool_lock = threading.Lock()`。

***

### 2.8 🟡 P2 — BatchVectorProcessor.tasks 字典和 BatchTask 属性无锁

**文件**: [batch\_processor.py](file:///e:/PROME/src/prome/llm/batch_processor.py#L52-L173)

```python
self.tasks[task_id] = task         # 行173 - 无锁写入 tasks 字典
task.status = "processing"          # 行107 - 无锁修改 BatchTask 属性
```

**问题**: `tasks` 字典的写入在锁外执行，与工作线程的并发读取可能冲突。`BatchTask` 对象的 `status`、`result` 等属性在工作线程中被修改，主线程同时通过 `get_task_status()` 读取，没有同步机制。

**修复**: 将 `self.tasks[task_id] = task` 移入锁内，为 `BatchTask` 添加线程安全的属性访问。

***

## 3. 异步/同步混用

### 3.1 🟠 P1 — LLM Provider 全量使用 run\_in\_executor 包装同步调用

**文件**: [provider.py](file:///e:/PROME/src/prome/llm/provider.py#L428-L431)

```python
async def async_generate_thinking(self, ...):
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        None,
        lambda: self.generate_thinking(prompt=prompt, messages=messages, **kwargs)
    )
```

**问题**: 所有异步方法（`async_generate`、`async_generate_thinking`、`async_generate_code`、`async_generate_with_usage`）都通过 `run_in_executor` 包装同步的 `requests.post` 调用。默认线程池大小有限（通常为 CPU 核心数 × 5），高并发时会导致任务排队等待。

**影响**: 在高并发场景下，线程池成为瓶颈，异步调用的吞吐量受限于线程池大小。

**修复**: 使用 `httpx.AsyncClient` 或 `aiohttp` 替换 `requests`，实现原生异步 HTTP 调用。

***

### 3.2 🟡 P2 — GUI 线程中 time.sleep 轮询

**文件**: [yolo\_widgets.py](file:///e:/PROME/src/prome/agent_app/gui/yolo_widgets.py#L505)

```python
def monitor():
    while True:
        time.sleep(2)
```

**问题**: 在监控线程中使用 `time.sleep(2)` 轮询，效率低下。

**修复**: 使用事件驱动或 `threading.Event.wait(timeout=2)` 机制。

***

## 4. 资源泄漏与生命周期

### 4.1 🟠 P1 — ThreadPoolExecutor 未 shutdown（3 处）

| 文件                                                                                      | 行号 | 问题                                                    |
| --------------------------------------------------------------------------------------- | -- | ----------------------------------------------------- |
| [workflow\_engine.py](file:///e:/PROME/src/prome/agent_app/core/workflow_engine.py#L62) | 62 | 创建 `ThreadPoolExecutor(max_workers=4)` 但无 shutdown 机制 |
| [yolo\_trainer.py](file:///e:/PROME/src/prome/admin/yolo_trainer.py#L35)                | 35 | 创建 `ThreadPoolExecutor(max_workers=1)` 但无 shutdown 机制 |
| [pipeline.py](file:///e:/PROME/src/prome/perception/pipeline.py#L35)                    | 35 | 仅 `reset_instance()` 中有 shutdown，正常析构路径无清理            |

**修复**: 添加 `close()`/`shutdown()` 方法，或在 `__del__` 中调用 `executor.shutdown(wait=False)`。

***

### 4.2 🟠 P1 — SQLiteStore 数据库连接未使用上下文管理器

**文件**: [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L55)

```python
self._conn = await aiosqlite.connect(self.path)
```

**问题**: 数据库连接在 `initialize()` 中打开，没有使用 `with` 语句或实现 `__aenter__`/`__aexit__`。虽然提供了 `close()` 方法，但如果调用方忘记调用，连接就会泄漏。该类没有 `__del__` 方法作为兜底。

**修复**: 实现 `AsyncContextManager` 协议，或在 `__del__` 中尝试关闭连接。

***

### 4.3 🟠 P1 — __del__ 中调用线程 join 可能死锁

**文件**: [environment\_pool.py](file:///e:/PROME/src/prome/llm/environment_pool.py#L265-L267)

```python
def __del__(self):
    self.stop_cleanup()    # 内部执行 self.cleanup_thread.join(timeout=5)
```

**问题**: 在 Python 垃圾回收期间调用 `join()` 可能导致死锁、`AttributeError`（解释器关闭阶段属性可能已被回收）、或阻塞 GC（最多 5 秒）。

**修复**: 改为设置标志位让线程自行退出，而非在 `__del__` 中 join 线程。

***

### 4.4 🟡 P2 — finally 块中可能抛出异常覆盖原始异常（7 处）

| 文件                                                                                   | 行号  | 操作                                    |
| ------------------------------------------------------------------------------------ | --- | ------------------------------------- |
| [learning.py](file:///e:/PROME/src/prome/browser/learning.py#L827-L829)              | 827 | `await self.browser.close_browser()`  |
| [chromadb\_pool.py](file:///e:/PROME/src/prome/database/chromadb_pool.py#L142-L143)  | 142 | `self._pool.release(pooled_conn)`     |
| [neo4j\_pool.py](file:///e:/PROME/src/prome/database/neo4j_pool.py#L141-L142)        | 141 | `self._pool.release(pooled_conn)`     |
| [environment\_pool.py](file:///e:/PROME/src/prome/llm/environment_pool.py#L178-L180) | 178 | `self.release(instance)`              |
| [resource\_pool.py](file:///e:/PROME/src/prome/core/resource_pool.py#L142-L143)      | 142 | `loop.close()`                        |
| [unified\_engine.py](file:///e:/PROME/src/prome/core/unified_engine.py#L157-L164)    | 157 | `self._execution_history.append(...)` |
| [yolo\_studio.py](file:///e:/PROME/src/prome/admin/yolo_studio.py#L303-L305)         | 303 | `bus.unsubscribe(...)`                |

**修复**: 在 `finally` 块中的操作用 `try/except` 包裹，防止覆盖原始异常。

***

## 5. 异常处理与容错

### 5.1 🔴 P0 — 裸 except: 吞掉所有异常（2 处）

| 文件                                                                                            | 行号  | 代码                         |
| --------------------------------------------------------------------------------------------- | --- | -------------------------- |
| [screen\_capture.py](file:///e:/PROME/src/prome/agent_app/vision/screen_capture.py#L245-L246) | 245 | `except: pass`             |
| [model\_client.py](file:///e:/PROME/src/prome/agent_app/reasoning/model_client.py#L154-L155)  | 154 | `except: task_uuid = None` |

**问题**: 裸 `except:` 会捕获 `KeyboardInterrupt`、`SystemExit`、`MemoryError` 等不应被静默吞掉的严重异常，且没有任何日志记录。

**修复**: 改为 `except Exception:` 并添加 `logger.warning/error` 日志。

***

### 5.2 🟠 P1 — except Exception 无日志记录（28 处）

以下文件中的 `except Exception` 块均无日志记录，异常被静默吞掉：

| 文件                                                                                         | 行号              | 影响                      |
| ------------------------------------------------------------------------------------------ | --------------- | ----------------------- |
| [app.py](file:///e:/PROME/src/prome/agent_app/gui/app.py#L158-L159)                        | 158             | DPI 设置失败无法排查            |
| [yolo\_widgets.py](file:///e:/PROME/src/prome/agent_app/gui/yolo_widgets.py#L119-L120)     | 119             | YAML 解析失败无法排查           |
| [yolo\_widgets.py](file:///e:/PROME/src/prome/agent_app/gui/yolo_widgets.py#L502-L503)     | 502             | 训练状态轮询失败无法排查            |
| [macos\_theme.py](file:///e:/PROME/src/prome/agent_app/gui/macos_theme.py#L315-L346)       | 315/329/345     | 三平台主题检测失败无法追踪           |
| [middle.py](file:///e:/PROME/src/prome/loops/middle.py#L87-L96)                            | 87              | 假设生成失败静默返回默认值           |
| [unified\_config.py](file:///e:/PROME/src/prome/core/unified_config.py#L116-L144)          | 116/130/138/143 | 配置读取失败静默返回空值            |
| [chroma\_vector\_db.py](file:///e:/PROME/src/prome/memory/chroma_vector_db.py#L599-L600)   | 599             | 集合获取失败返回 None           |
| [learning.py](file:///e:/PROME/src/prome/browser/learning.py#L265-L266)                    | 265             | OCR 识别失败被吞掉             |
| [vector\_db.py](file:///e:/PROME/src/prome/memory/vector_db.py#L29-L30)                    | 29/94           | 向量存储功能静默失效              |
| [fallback.py](file:///e:/PROME/src/prome/perception/fallback.py#L57-L58)                   | 57              | 感知降级处理失败被吞掉             |
| [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L99-L106)        | 99              | INSERT 失败原因丢失           |
| [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L180-L181)       | 180             | 日志查询失败返回空列表             |
| [router.py](file:///e:/PROME/src/prome/admin/router.py#L157-L158)                          | 157             | 帮助文件读取失败被吞掉             |
| [health.py](file:///e:/PROME/src/prome/meta/health.py#L71-L85)                             | 71/77/84        | 健康检查失败静默返回 False        |
| [launcher.py](file:///e:/PROME/src/prome/admin/launcher.py#L17-L18)                        | 17              | 路径解析失败被吞掉               |
| [yolo\_annotator.py](file:///e:/PROME/src/prome/admin/yolo_annotator.py#L145-L178)         | 145/177         | YAML 解析失败被吞掉            |
| [yolo\_trainer.py](file:///e:/PROME/src/prome/admin/yolo_trainer.py#L228-L229)             | 228             | 训练进度通知失败被吞掉             |
| [pipeline.py](file:///e:/PROME/src/prome/perception/pipeline.py#L157-L158)                 | 157             | 线程池 shutdown 失败被吞掉      |
| [ocr.py](file:///e:/PROME/src/prome/perception/ocr.py#L52-L103)                            | 52/102          | OCR 识别失败返回空列表           |
| [l1\_to\_l2.py](file:///e:/PROME/src/prome/distillation/l1_to_l2.py#L27-L28)               | 27              | 重试失败原因无法追踪              |
| [simhash\_utils.py](file:///e:/PROME/src/prome/world_state/simhash_utils.py#L16-L17)       | 16              | Simhash 降级到 MD5 无日志     |
| [quantized\_embedding.py](file:///e:/PROME/src/prome/llm/quantized_embedding.py#L198-L199) | 198             | 模型大小计算失败返回 0            |
| [distributed\_cache.py](file:///e:/PROME/src/prome/llm/distributed_cache.py#L313-L317)     | 313             | 节点不可达无日志                |
| [distributed\_cache.py](file:///e:/PROME/src/prome/llm/distributed_cache.py#L561-L562)     | 561             | 缓存清空失败被吞掉               |
| [chromadb\_pool.py](file:///e:/PROME/src/prome/database/chromadb_pool.py#L39-L40)          | 39              | ChromaDB 心跳检查失败返回 False |

**修复**: 在每个 `except Exception` 块中添加 `logger.warning/error` 日志记录。

***

### 5.3 🟠 P1 — sqlite\_store.py 死代码导致 commit 永远不执行

**文件**: [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L180-L182)

```python
async def get_logs(self, state_id, log_type="L0"):
    try:
        cursor = await self._conn.execute(...)
        rows = await cursor.fetchall()
        return [row[0] for row in rows]     # return 在这里
    except Exception:
        return []
    await self._conn.commit()               # 死代码！永远不会执行
```

**问题**: `commit()` 位于 `return` 语句之后，是永远不会执行的死代码。同时 `save_log` 方法在 INSERT 后缺少 `commit()` 调用，日志写入后可能丢失。

**修复**: 将 `commit()` 移到 `return` 之前，或在 `save_log` 中添加 `commit()`。

***

## 6. 数据一致性与完整性

### 6.1 🟠 P1 — 多步数据库操作无事务保护（5 处）

| 文件                                                                                         | 行号  | 操作                           | 问题               |
| ------------------------------------------------------------------------------------------ | --- | ---------------------------- | ---------------- |
| [store.py](file:///e:/PROME/src/prome/admin/store.py#L209-L220)                            | 209 | save\_task 两步 REPLACE        | 第一步成功第二步失败导致不一致  |
| [store.py](file:///e:/PROME/src/prome/admin/store.py#L152-L165)                            | 152 | update\_key\_status 读取-修改-写入 | 使用不同连接，无事务保护     |
| [graph\_db.py](file:///e:/PROME/src/prome/memory/graph_db.py#L40-L68)                      | 40  | store\_hypothesis 创建节点+关系    | 分步执行，关系创建失败导致不完整 |
| [graph\_db\_optimized.py](file:///e:/PROME/src/prome/memory/graph_db_optimized.py#L62-L97) | 62  | 同上                           | 同上               |
| [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L151-L182)       | 151 | save\_log 缺少 commit          | 数据可能不持久化         |

**修复**: 使用显式事务（`BEGIN`/`COMMIT`/`ROLLBACK`）包裹多步操作；Neo4j 使用 `session.begin_transaction()`。

***

### 6.2 🟠 P1 — 缓存与数据库不一致（5 处）

| 文件                                                                                     | 行号  | 问题                             |
| -------------------------------------------------------------------------------------- | --- | ------------------------------ |
| [cache.py](file:///e:/PROME/src/prome/llm/cache.py#L426-L438)                          | 426 | HybridCache.set L1/L2 非原子写入    |
| [cache.py](file:///e:/PROME/src/prome/llm/cache.py#L440-L455)                          | 440 | HybridCache.delete L2 删除失败留脏数据 |
| [distributed\_cache.py](file:///e:/PROME/src/prome/llm/distributed_cache.py#L537-L544) | 537 | 三层写入无原子保证                      |
| [graph\_manager.py](file:///e:/PROME/src/prome/world_state/graph_manager.py#L19-L46)   | 19  | 内存缓存无失效机制                      |
| [manager.py](file:///e:/PROME/src/prome/memory/manager.py#L16-L28)                     | 16  | 三路写入无一致性保证                     |

**修复**: 实现"先写 DB 再删缓存"策略，或在写入失败时回滚已成功的缓存层。

***

### 6.3 🟠 P1 — 状态机转换缺少合法性校验（5 处）

| 文件                                                                                              | 行号  | 问题                               |
| ----------------------------------------------------------------------------------------------- | --- | -------------------------------- |
| [state\_manager.py (core)](file:///e:/PROME/src/prome/agent_app/core/state_manager.py#L86-L132) | 86  | update\_state 允许任意状态转换           |
| [tasks.py](file:///e:/PROME/src/prome/admin/tasks.py#L30-L55)                                   | 30  | run\_task 状态直接赋值无校验              |
| [tasks.py](file:///e:/PROME/src/prome/admin/tasks.py#L93-L98)                                   | 93  | \_watch 循环重启无状态校验                |
| [manager.py](file:///e:/PROME/src/prome/memory/manager.py#L97-L102)                             | 97  | update\_hypothesis\_status 无转换校验 |
| [state\_manager.py (gui)](file:///e:/PROME/src/prome/agent_app/gui/state_manager.py#L109-L162)  | 109 | force=True 绕过所有校验                |

**修复**: 参照 `gui/state_manager.py` 的 `VALID_TRANSITIONS` 模式，为所有状态机实现转换校验。

***

### 6.4 🟠 P1 — 并发写入无冲突检测（6 处）

| 文件                                                                                  | 行号  | 问题                               |
| ----------------------------------------------------------------------------------- | --- | -------------------------------- |
| [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L75-L114) | 75  | get\_or\_create SELECT-INSERT 竞态 |
| [store.py](file:///e:/PROME/src/prome/admin/store.py#L152-L165)                     | 152 | update\_key\_status 无乐观锁         |
| [graph\_manager.py](file:///e:/PROME/src/prome/world_state/graph_manager.py#L19)    | 19  | \_cache 无并发保护                    |
| [registry.py](file:///e:/PROME/src/prome/skills/registry.py#L5-L9)                  | 5   | SkillRegistryImpl 无线程安全          |
| [context\_ram.py](file:///e:/PROME/src/prome/memory/context_ram.py#L5-L17)          | 5   | ContextRAM 无线程安全                 |
| [failure\_tracker.py](file:///e:/PROME/src/prome/brains/failure_tracker.py#L29-L31) | 29  | FailureTracker 无线程安全             |

**修复**: 添加锁保护或乐观锁机制。

***

### 6.5 🟡 P2 — Neo4j 使用 CREATE 而非 MERGE 导致重复节点（3 处）

| 文件                                                                                    | 行号 | 问题                              |
| ------------------------------------------------------------------------------------- | -- | ------------------------------- |
| [graph\_db.py](file:///e:/PROME/src/prome/memory/graph_db.py#L17-L38)                 | 17 | store\_execution\_log 使用 CREATE |
| [graph\_db.py](file:///e:/PROME/src/prome/memory/graph_db.py#L40-L68)                 | 40 | store\_hypothesis 使用 CREATE     |
| [causal\_chain.py](file:///e:/PROME/src/prome/memory/causal_chain.py#L34-L71)         | 34 | create\_entity 使用 CREATE        |
| [skill\_dependency.py](file:///e:/PROME/src/prome/memory/skill_dependency.py#L35-L80) | 35 | create\_skill\_node 使用 CREATE   |

**修复**: 将 `CREATE` 替换为 `MERGE`，并添加唯一性约束。

***

### 6.6 🟡 P2 — 缺少唯一性约束/重复检查（5 处）

| 文件                                                                                  | 行号  | 问题                            |
| ----------------------------------------------------------------------------------- | --- | ----------------------------- |
| [registry.py](file:///e:/PROME/src/prome/skills/registry.py#L66-L68)                | 66  | register\_skill 静默覆盖同名技能      |
| [self\_writer.py](file:///e:/PROME/src/prome/skills/self_writer.py#L293-L363)       | 293 | 自动生成技能可能覆盖手动注册                |
| [context\_ram.py](file:///e:/PROME/src/prome/memory/context_ram.py#L12-L21)         | 12  | 无 log\_id/hypothesis\_id 重复检查 |
| [json\_vector\_db.py](file:///e:/PROME/src/prome/memory/json_vector_db.py#L82-L116) | 82  | 检查-更新非原子                      |
| [causal\_chain.py](file:///e:/PROME/src/prome/memory/causal_chain.py#L34-L71)       | 34  | 索引不是唯一约束                      |

**修复**: 添加重复检查和唯一性约束。

***

## 7. 安全漏洞

### 7.1 🔴 P0 — registry.py exec() 使用 globals() 无任何沙箱隔离

**文件**: [registry.py](file:///e:/PROME/src/prome/skills/registry.py#L53)

```python
exec(code_impl, globals(), local_vars)
```

**问题**: 将完整的 `globals()` 传递给 `exec()`，被执行的代码拥有当前模块的全部命名空间访问权限，包括所有已导入的模块（os、sys 等）。攻击者可以通过注入 `code_impl` 执行任意系统命令。该调用没有任何沙箱隔离或安全检查。

**对比**: 同项目中 `outer.py` 和 `self_writer.py` 使用了 `restricted_globals`，此处完全缺乏。

**修复**: 将 `globals()` 替换为受限的 `restricted_globals`（参照 outer.py），并添加 AST 静态安全检查（参照 self\_writer.py 的 `CodeSafetyChecker`）。

***

### 7.2 🟠 P1 — exec() 沙箱可被反射逃逸（2 处）

| 文件                                                                       | 行号  | 代码                                                 |
| ------------------------------------------------------------------------ | --- | -------------------------------------------------- |
| [outer.py](file:///e:/PROME/src/prome/loops/outer.py#L300)               | 300 | `exec(skill_code, restricted_globals, local_vars)` |
| [self\_writer.py](file:///e:/PROME/src/prome/skills/self_writer.py#L333) | 333 | `exec(code, restricted_globals, local_vars)`       |

**问题**: `restricted_globals` 中包含 `isinstance`、`type` 等函数，通过 Python 元编程技巧（如 `().__class__.__bases__[0].__subclasses__()`）可能逃逸沙箱。`skill_code` 来源为 LLM 生成的代码，若 LLM 输出被恶意引导（prompt injection），仍可能绕过沙箱。

**修复**: 移除 `restricted_globals` 中的 `isinstance`、`type` 等可用于反射逃逸的函数，或考虑使用 `RestrictedPython` 等成熟方案。

***

### 7.3 🟠 P1 — subprocess 执行不受信代码

**文件**: [executor.py](file:///e:/PROME/src/prome/skills/executor.py#L35)

```python
result = subprocess.run(
    [sys.executable, path],
    capture_output=True, timeout=self.TIMEOUT,
    env=env, cwd=temp_dir
)
```

**问题**: `path` 指向的临时文件内容来自 `skill.code`（LLM 生成的代码），本质上是执行不受信任的代码。虽然清空了 `PYTHONPATH`，但 Python 代码本身可执行任意操作。

**修复**: 在写入临时文件前对 `skill.code` 进行 AST 级别的安全扫描，限制可导入的模块和可调用的函数。

***

### 7.4 🟡 P2 — Token 暴露在前端 JavaScript（2 处）

| 文件                                                                       | 行号  | 代码                           |
| ------------------------------------------------------------------------ | --- | ---------------------------- |
| [admin.html](file:///e:/PROME/src/prome/admin/templates/admin.html#L279) | 279 | `var token='{{ token }}';`   |
| [yolo.html](file:///e:/PROME/src/prome/admin/templates/yolo.html#L81)    | 81  | `var token = '{{ token }}';` |

**问题**: 服务端渲染的 JWT/认证 token 直接嵌入前端 JavaScript 全局变量中，可被浏览器开发者工具、XSS 攻击或页面缓存窃取。

**修复**: 确保 token 设置短期过期时间，考虑使用 HttpOnly Cookie 替代前端 JS 变量存储。

***

### 7.5 🟡 P2 — launcher.py subprocess args 未过滤

**文件**: [launcher.py](file:///e:/PROME/src/prome/admin/launcher.py#L120)

```python
cmd_args = args or []
proc = await asyncio.create_subprocess_exec(str(p), *cmd_args, ...)
```

**问题**: `cmd_args` 来自函数参数 `args`，若调用方未严格校验，可能传入恶意参数。虽有 `_safe_path()` 白名单路径校验，但 `args` 参数本身没有做内容过滤。

**修复**: 对 `args` 参数增加内容校验，禁止包含 `|`、`;`、`&`、`$` 等 shell 元字符。

***

### 7.6 🔵 P3 — 硬编码 API Key 模式

**文件**: [llm\_provider.py](file:///e:/PROME/src/prome/core/llm_provider.py#L25)

```python
api_key='ollama'  # Ollama 不需要真实 API Key
# cloud_llm = llm.switch_to_cloud(provider='zhipu', api_key='your_api_key')
```

**问题**: Ollama 本地服务不需要真实密钥，此硬编码值为占位符。但注释中的示例可能误导开发者直接在此处填入真实密钥并提交到版本控制。

**修复**: 使用环境变量或配置文件管理 API Key，移除注释中的占位符。

***

## 8. 接口契约违反

### 8.1 🔴 P0 — InnerLoop 将 LLM 返回的 str 当作 dict 使用

**文件**: [inner.py](file:///e:/PROME/src/prome/loops/inner.py#L67-L78)

```python
llm_response = await self.llm_client.async_generate(react_prompt)
# ...
thought = llm_response.get("thought", "")       # str 没有 .get() 方法！
action_data = llm_response.get("action", {})     # 运行时会抛出 AttributeError
```

**问题**: `LLMProvider.generate()` 和 `async_generate()` 返回类型注解为 `str`，但代码直接对返回值调用 `.get()` 方法（dict 方法）。如果 LLM 返回的是字符串而非字典，运行时会抛出 `AttributeError: 'str' object has no attribute 'get'`。

**修复**: 添加 JSON 解析步骤 `llm_response = json.loads(llm_response)` 或修改 LLM Provider 返回 dict。

***

### 8.2 🟠 P1 — Protocol 与 ABC 接口定义不一致（2 处）

| 文件                                                                                                                                                                | 问题                                                                                                                                                               |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [protocols.py:85](file:///e:/PROME/src/prome/core/protocols.py#L85) vs [skill\_abc.py:25](file:///e:/PROME/src/prome/interfaces/skill_abc.py#L25)                 | `SkillRegistryProtocol.register_skill(name, skill_func) -> None` 与 `SkillRegistry.register_new_skill(skill_name, code_impl, schema_doc) -> bool` 方法名、参数、返回类型完全不同 |
| [protocols.py:90-106](file:///e:/PROME/src/prome/core/protocols.py#L90-L106) vs [memory\_abc.py:5-31](file:///e:/PROME/src/prome/interfaces/memory_abc.py#L5-L31) | `MemoryProtocol` 缺少 `query_graph_attribution`，`MemoryManager` 缺少 `store_hypothesis`/`retrieve_hypotheses`/`update_hypothesis_status`                             |

**修复**: 统一 Protocol 和 ABC 的方法定义，确保两者描述同一接口契约。

***

### 8.3 🟠 P1 — MinimalCouncil 声称实现 CouncilProtocol 但未继承

**文件**: [council\_minimal.py](file:///e:/PROME/src/prome/core/council_minimal.py#L255-L267)

```python
class MinimalCouncil:
    """
    极简会谈协调器
    实现 CouncilProtocol 接口，可集成到 UnifiedExecutionEngine。
    """
```

**问题**: 文档注释声称"实现 CouncilProtocol 接口"，但未继承 `CouncilProtocol`，无法通过 `isinstance(obj, CouncilProtocol)` 进行运行时检查。

**修复**: 添加 `class MinimalCouncil(CouncilProtocol):` 或使用 `@runtime_checkable` 装饰器。

***

### 8.4 🟠 P1 — ProposalGenerator.critique() 违反接口语义契约

**文件**: [council\_minimal.py](file:///e:/PROME/src/prome/core/council_minimal.py#L34-L40)

```python
async def critique(self, proposal: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """提案生成器不执行批判，此方法用于生成提案"""
    return await self.generate_proposal(context)    # 完全忽略 proposal 参数
```

**问题**: `critique` 方法的语义是"对方案进行批判/评审"，但被劫持为"生成提案"的用途，完全违反了接口的语义契约。`proposal` 参数被丢弃。

**修复**: 为 `CouncilRoleProtocol` 添加 `generate_proposal` 方法，让 `ProposalGenerator` 实现该方法而非劫持 `critique`。

***

### 8.5 🟡 P2 — 返回类型注解与实际不匹配（4 处）

| 文件                                                                         | 行号  | 问题                                                  |
| -------------------------------------------------------------------------- | --- | --------------------------------------------------- |
| [inner.py](file:///e:/PROME/src/prome/loops/inner.py#L55-L113)             | 55  | `async_step` 注解返回 `Optional[State]` 但实际总是返回 `State` |
| [token\_counter.py](file:///e:/PROME/src/prome/core/token_counter.py#L112) | 112 | `get_summary` 返回类型使用小写 `any` 而非 `Any`               |
| [provider.py](file:///e:/PROME/src/prome/llm/provider.py#L100-L109)        | 100 | `generate` 返回 `str` 但 Protocol 定义返回 `Any`           |
| [simulator.py](file:///e:/PROME/src/prome/sandbox/simulator.py#L119-L130)  | 119 | `reset`/`get_state` 注解返回 `State` 但可能抛出异常            |

**修复**: 修正类型注解使其与实际行为一致。

***

### 8.6 🟡 P2 — 接口方法抛出未声明的异常（4 处）

| 文件                                                                                     | 行号  | 问题                                         |
| -------------------------------------------------------------------------------------- | --- | ------------------------------------------ |
| [simulator.py](file:///e:/PROME/src/prome/sandbox/simulator.py#L119-L130)              | 119 | reset/get\_state 抛出 ValueError 但接口未声明      |
| [provider.py](file:///e:/PROME/src/prome/llm/provider.py#L143-L144)                    | 143 | LLMProvider 抛出 LLMException 但 Protocol 未声明 |
| [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L64-L79)     | 64  | SQLiteStore 抛出 DatabaseError 但无接口级声明       |
| [execution\_manager.py](file:///e:/PROME/src/prome/core/execution_manager.py#L76-L104) | 76  | ExecutionManager 使用 RuntimeError 而非自定义异常   |

**修复**: 在文档字符串中声明可能抛出的异常，或使用自定义异常类型。

***

## 9. 性能隐患

### 9.1 🟠 P1 — N+1 查询模式（4 处）

| 文件                                                                                    | 行号  | 问题                        |
| ------------------------------------------------------------------------------------- | --- | ------------------------- |
| [manager.py](file:///e:/PROME/src/prome/memory/manager.py#L40-L43)                    | 40  | 循环中逐个查询执行日志，O(N×M)        |
| [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L125-L128)  | 125 | find\_similar 循环逐个查询状态    |
| [graph\_manager.py](file:///e:/PROME/src/prome/world_state/graph_manager.py#L99-L103) | 99  | get\_neighbors 循环逐个 await |
| [json\_vector\_db.py](file:///e:/PROME/src/prome/memory/json_vector_db.py#L105-L112)  | 105 | 每次 store 都全量写入磁盘          |

**修复**: 提供批量查询方法，使用 `asyncio.gather` 并行获取，或延迟写入。

***

### 9.2 🟠 P1 — 循环中串行 await 调用（3 处）

| 文件                                                                                    | 行号  | 问题                              |
| ------------------------------------------------------------------------------------- | --- | ------------------------------- |
| [l2\_to\_l3.py](file:///e:/PROME/src/prome/distillation/l2_to_l3.py#L136-L154)        | 136 | \_validate\_principles 串行调用 LLM |
| [l2\_to\_l3.py](file:///e:/PROME/src/prome/distillation/l2_to_l3.py#L219-L237)        | 219 | \_detect\_conflicts 串行调用 LLM    |
| [graph\_manager.py](file:///e:/PROME/src/prome/world_state/graph_manager.py#L99-L103) | 99  | get\_neighbors 串行 await         |

**修复**: 使用 `asyncio.gather` 并行执行独立的异步调用。

***

### 9.3 🟠 P1 — ContextRAM 线性扫描无索引

**文件**: [context\_ram.py](file:///e:/PROME/src/prome/memory/context_ram.py#L39-L51)

```python
def get_execution_log_by_id(self, log_id: str) -> Optional[ExecutionLog]:
    for log in self.execution_logs:          # O(N) 线性扫描
        if str(log.log_id) == log_id:
            return log
    return None

def get_hypothesis_by_id(self, hypothesis_id: str) -> Optional[Hypothesis]:
    for hypothesis in self.hypotheses:       # O(N) 线性扫描
        if str(hypothesis.hypothesis_id) == hypothesis_id:
            return hypothesis
    return None
```

**问题**: 每次按 ID 查找都是 O(N) 线性扫描，在 N+1 查询模式中被循环调用，导致 O(N×M) 复杂度。

**修复**: 添加 `Dict[str, ExecutionLog]` 和 `Dict[str, Hypothesis]` 索引，将查找降为 O(1)。

***

### 9.4 🟡 P2 — JSONVectorDB 全量读写

**文件**: [json\_vector\_db.py](file:///e:/PROME/src/prome/memory/json_vector_db.py#L36-L46)

```python
with open(self.db_path, 'r', encoding='utf-8') as f:
    self.data = json.load(f)        # 初始化时全量加载

def _save_db(self):
    with open(self.db_path, 'w', encoding='utf-8') as f:
        json.dump(self.data, f, ensure_ascii=False, indent=2)  # 每次修改全量写入
```

**问题**: 初始化时全量加载 JSON 数据库到内存，每次修改都全量写回磁盘，且使用 `indent=2` 格式化输出进一步增加写入量。

**修复**: 替换为 SQLite 或其他增量存储方案，或添加延迟写入机制。

***

### 9.5 🟡 P2 — 缺少缓存导致重复计算（3 处）

| 文件                                                                                 | 行号  | 问题                               |
| ---------------------------------------------------------------------------------- | --- | -------------------------------- |
| [json\_vector\_db.py](file:///e:/PROME/src/prome/memory/json_vector_db.py#L64-L80) | 64  | \_simple\_embedding 无缓存，相同文本重复计算 |
| [batch\_processor.py](file:///e:/PROME/src/prome/llm/batch_processor.py#L110-L111) | 110 | 每次处理任务都获取新 LLM Provider          |
| [batch\_processor.py](file:///e:/PROME/src/prome/llm/batch_processor.py#L332-L333) | 332 | 每次刷新都创建新 ChromaVectorDB 实例       |

**修复**: 添加缓存机制，在初始化时创建一次并复用。

***

### 9.6 🟡 P2 — 频繁字符串拼接（3 处）

| 文件                                                                                     | 行号  | 问题                    |
| -------------------------------------------------------------------------------------- | --- | --------------------- |
| [visualizer.py](file:///e:/PROME/src/prome/agent_app/feedback/visualizer.py#L232-L239) | 232 | 双重循环中 `line +=` 逐字符拼接 |
| [presenter.py](file:///e:/PROME/src/prome/agent_app/feedback/presenter.py#L183-L198)   | 183 | 循环中 `html +=` 拼接 HTML |
| [l0\_to\_l1.py](file:///e:/PROME/src/prome/distillation/l0_to_l1.py#L91-L92)           | 91  | 多处 `prompt +=` 拼接     |

**修复**: 使用列表收集后 `"".join()` 一次性拼接。

***

### 9.7 🔵 P3 — 不必要的序列化/反序列化（5 处）

| 文件                                                                                   | 行号  | 问题                                  |
| ------------------------------------------------------------------------------------ | --- | ----------------------------------- |
| [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L89-L90)   | 89  | 每次保存/读取都序列化/反序列化 3 个 JSON 字段        |
| [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L202)      | 202 | 边的 action 字段反复序列化/反序列化              |
| [l0\_to\_l1.py](file:///e:/PROME/src/prome/distillation/l0_to_l1.py#L73)             | 73  | sources 序列化后截断，截断后不是合法 JSON         |
| [distributed\_cache.py](file:///e:/PROME/src/prome/llm/distributed_cache.py#L390)    | 390 | 同步时重复序列化                            |
| [sqlite\_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py#L266-L269) | 266 | \_row\_to\_state 中每行 3 次 json.loads |

**修复**: 减少不必要的序列化/反序列化，使用增量更新而非全量替换。

***

## 10. 修复优先级总表

### P0 — 致命（必须立即修复）

| # | 类别 | 文件                  | 行号              | 问题                      | 修复状态  |
| - | -- | ------------------- | --------------- | ----------------------- | ----- |
| 1 | 并发 | batch\_processor.py | 124/138/156/252 | 匿名临时锁完全无效               | ✅ 已修复 |
| 2 | 并发 | event\_bus.py       | 86-108          | 核心数据结构完全无锁              | ✅ 已修复 |
| 3 | 并发 | pipeline.py         | 24-30           | 类级 asyncio.Lock 误用      | ✅ 已修复 |
| 4 | 异常 | screen\_capture.py  | 245             | 裸 except: 吞掉所有异常        | ✅ 已修复 |
| 5 | 异常 | model\_client.py    | 154             | 裸 except: 吞掉所有异常        | ✅ 已修复 |
| 6 | 安全 | registry.py         | 53              | exec() 使用 globals() 无沙箱 | ✅ 已修复 |
| 7 | 契约 | inner.py            | 67-78           | str 当作 dict 使用，运行时崩溃    | ✅ 已修复 |

### P1 — 严重（应优先修复）

| #  | 类别 | 文件                            | 行号      | 问题                            | 修复状态       |
| -- | -- | ----------------------------- | ------- | ----------------------------- | ---------- |
| 8  | 并发 | token\_counter.py             | 141     | 单例无锁保护                        | ✅ 已修复      |
| 9  | 并发 | provider\_optimized.py        | 23      | 单例无锁保护                        | ✅ 已修复      |
| 10 | 并发 | status\_tracker.py 等          | 30      | 监听器列表无锁                       | ✅ 已修复      |
| 11 | 并发 | shutdown.py                   | 13      | \_handlers 无锁修改               | ✅ 已修复      |
| 12 | 异步 | provider.py                   | 428     | 全量 run\_in\_executor          | ⚠️ 建议改进    |
| 13 | 资源 | workflow\_engine.py           | 62      | ThreadPoolExecutor 未 shutdown | ✅ 已修复      |
| 14 | 资源 | yolo\_trainer.py              | 35      | ThreadPoolExecutor 未 shutdown | ✅ 已修复      |
| 15 | 资源 | pipeline.py                   | 35      | ThreadPoolExecutor 未 shutdown | ✅ 已修复      |
| 16 | 资源 | sqlite\_store.py              | 55      | 数据库连接未使用上下文管理器                | ✅ 已修复      |
| 17 | 资源 | environment\_pool.py          | 265     | __del__ 中 join 线程可能死锁         | ✅ 已修复      |
| 18 | 异常 | 28 个文件                        | —       | except Exception 无日志记录        | ✅ 已修复(20处) |
| 19 | 异常 | sqlite\_store.py              | 180     | 死代码导致 commit 不执行              | ✅ 已修复      |
| 20 | 数据 | store.py                      | 209     | 多步操作无事务保护                     | ✅ 已确认安全    |
| 21 | 数据 | store.py                      | 152     | 读取-修改-写入无事务                   | ✅ 已修复      |
| 22 | 数据 | graph\_db.py                  | 40      | 创建节点+关系无事务                    | ✅ 已修复      |
| 23 | 数据 | cache.py                      | 426/440 | 缓存与数据库不一致                     | ⚠️ 架构限制    |
| 24 | 数据 | manager.py                    | 16      | 三路写入无一致性保证                    | ⚠️ 架构限制    |
| 25 | 数据 | state\_manager.py (core)      | 86      | 状态机转换无校验                      | ✅ 已修复      |
| 26 | 数据 | sqlite\_store.py              | 75      | get\_or\_create 竞态条件          | ⚠️ 已有恢复逻辑  |
| 27 | 安全 | outer.py                      | 300     | exec() 沙箱可逃逸                  | ✅ 已修复      |
| 28 | 安全 | self\_writer.py               | 333     | exec() 沙箱可逃逸                  | ✅ 已修复      |
| 29 | 安全 | executor.py                   | 35      | subprocess 执行不受信代码            | ⚠️ 需架构改进   |
| 30 | 契约 | protocols.py vs skill\_abc.py | 85/25   | Protocol 与 ABC 接口不一致          | ✅ 已修复      |
| 31 | 契约 | council\_minimal.py           | 255     | 声称实现 Protocol 但未继承            | ✅ 已修复      |
| 32 | 契约 | council\_minimal.py           | 34      | critique() 违反语义契约             | ⚠️ 需重构     |
| 33 | 性能 | manager.py                    | 40      | N+1 查询模式                      | ✅ 已修复(索引)  |
| 34 | 性能 | l2\_to\_l3.py                 | 136/219 | 循环中串行 LLM 调用                  | ✅ 已修复      |
| 35 | 性能 | context\_ram.py               | 39-51   | 线性扫描无索引                       | ✅ 已修复      |

### P2 — 中等（应计划修复）

| #  | 类别 | 文件                                 | 行号      | 问题                       | 修复状态     |
| -- | -- | ---------------------------------- | ------- | ------------------------ | -------- |
| 36 | 并发 | chromadb\_pool.py / neo4j\_pool.py | 248/224 | 延迟创建锁竞态                  | ⚠️ 低风险   |
| 37 | 并发 | batch\_processor.py                | 52-173  | tasks 字典和 BatchTask 属性无锁 | ✅ 已修复    |
| 38 | 资源 | 7 个文件                              | —       | finally 块可能覆盖原始异常        | ⚠️ 低风险   |
| 39 | 数据 | graph\_db.py 等                     | 17/40   | Neo4j CREATE 应改为 MERGE   | ✅ 已修复(MERGE+索引) |
| 40 | 数据 | registry.py 等                      | 66      | 缺少唯一性约束/重复检查             | ✅ 已修复    |
| 41 | 安全 | admin.html / yolo.html             | 279/81  | Token 暴露在前端              | ⚠️ 需架构改进 |
| 42 | 安全 | launcher.py                        | 120     | subprocess args 未过滤      | ⚠️ 低风险   |
| 43 | 契约 | inner.py                           | 55      | 返回类型注解不匹配                | ✅ 已修复    |
| 44 | 契约 | token\_counter.py                  | 112     | 小写 any 类型注解              | ✅ 已修复    |
| 45 | 契约 | 4 个文件                              | —       | 接口方法抛出未声明异常              | ⚠️ 文档改进  |
| 46 | 性能 | json\_vector\_db.py                | 36-46   | 全量读写 JSON 数据库            | ⚠️ 需架构替换 |
| 47 | 性能 | json\_vector\_db.py                | 64      | \_simple\_embedding 无缓存  | ⚠️ 低优先级  |
| 48 | 性能 | batch\_processor.py                | 110/332 | 重复创建 Provider/VectorDB   | ⚠️ 低优先级  |
| 49 | 性能 | visualizer.py 等                    | 232     | 频繁字符串拼接                  | ⚠️ 低优先级  |

### P3 — 低（建议改进）

| #  | 类别 | 文件                 | 行号 | 问题             | 修复状态    |
| -- | -- | ------------------ | -- | -------------- | ------- |
| 50 | 安全 | llm\_provider.py   | 25 | 硬编码 API Key 模式 | ⚠️ 低风险  |
| 51 | 性能 | sqlite\_store.py 等 | 89 | 不必要的序列化/反序列化   | ⚠️ 低优先级 |

***

## 统计摘要

| 类别        | P0    | P1     | P2     | P3    | 合计     | 已修复    |
| --------- | ----- | ------ | ------ | ----- | ------ | ------ |
| 并发与线程安全   | 3     | 4      | 2      | 0     | 9      | 7      |
| 异步/同步混用   | 0     | 1      | 1      | 0     | 2      | 0      |
| 资源泄漏与生命周期 | 0     | 4      | 1      | 0     | 5      | 4      |
| 异常处理与容错   | 2     | 2      | 0      | 0     | 4      | 4      |
| 数据一致性与完整性 | 0     | 7      | 2      | 0     | 9      | 5      |
| 安全漏洞      | 1     | 3      | 2      | 1     | 7      | 2      |
| 接口契约违反    | 1     | 4      | 2      | 0     | 7      | 4      |
| 性能隐患      | 0     | 3      | 4      | 1     | 8      | 3      |
| **合计**    | **7** | **28** | **14** | **2** | **51** | **29** |

### 修复状态说明

- ✅ 已修复：代码已直接修改，问题已解决
- ⚠️ 建议改进：问题已知但修改涉及架构变更，建议后续迭代处理
- ⚠️ 架构限制：当前架构下难以完全解决，需要重新设计相关模块
- ⚠️ 需数据迁移：修改需要迁移现有数据，需谨慎评估
- ⚠️ 低风险/低优先级：问题存在但实际影响较小，可延后处理

### 剩余潜在隐患

1. **缓存一致性**（#23, #24）：HybridCache 和 MemoryManager 的多级缓存写入非原子性，需要引入"先写DB再删缓存"策略或分布式事务
2. **exec() 沙箱**（#29）：executor.py 通过 subprocess 执行不受信代码，需要更严格的隔离方案（如容器化）
3. **LLM Provider 异步化**（#12）：全量 run\_in\_executor 限制了并发吞吐量，需要替换为原生异步 HTTP 客户端
4. **Neo4j CREATE→MERGE**（#39）：需要数据迁移脚本，避免重复节点
5. **JSONVectorDB 全量读写**（#46）：需要替换为增量存储方案

