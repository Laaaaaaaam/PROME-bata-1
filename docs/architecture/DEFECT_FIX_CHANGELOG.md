# PROME 缺陷修复变更说明

> 修复日期：2026-04-18
> 基于审计报告：[DEFECT_AUDIT_REPORT.md](file:///e:/PROME/docs/architecture/DEFECT_AUDIT_REPORT.md)

---

## 一、P0 致命问题修复（7/7 完成）

### 1. batch_processor.py — 匿名临时锁替换为实例锁

**变更文件**: [batch_processor.py](file:///e:/PROME/src/prome/llm/batch_processor.py)

**变更内容**:
- 新增 `self.lock = threading.Lock()` 实例属性
- 将 4 处 `with threading.Lock():` 替换为 `with self.lock:`
- 将 `self.tasks[task_id] = task` 移入锁内保护

**影响范围**: BatchVectorProcessor 的所有统计计数器和任务字典操作

**潜在风险**: 无。原代码的匿名锁完全无效，替换后行为更安全。

---

### 2. event_bus.py — 核心数据结构添加锁保护

**变更文件**: [event_bus.py](file:///e:/PROME/src/prome/core/event_bus.py)

**变更内容**:
- 在 `__new__` 中新增 `self._data_lock = threading.RLock()`
- `subscribe()`、`subscribe_sync()` 方法中添加 `with self._data_lock` 保护 `_subscribers` 写入
- `publish()` 方法中添加 `with self._data_lock` 保护 `_history` 写入和 `_subscribers` 读取
- `publish_nowait()` 中无事件循环分支添加 `with self._data_lock` 保护读取
- `get_history()`、`clear_history()`、`clear_all_subscribers()` 添加锁保护

**影响范围**: UnifiedEventBus 的所有订阅/发布/历史查询操作

**潜在风险**: 锁可能增加微秒级延迟，但对事件驱动系统影响可忽略。使用 RLock 避免同线程死锁。

---

### 3. pipeline.py — 类级 asyncio.Lock 替换为 threading.Lock

**变更文件**: [pipeline.py](file:///e:/PROME/src/prome/perception/pipeline.py)

**变更内容**:
- 将 `_lock = asyncio.Lock()` 替换为 `_lock = threading.Lock()`
- 在 `__new__` 中使用 `with cls._lock` 双重检查锁定
- 在 `reset_instance()` 中使用 `with cls._lock` 保护
- 添加 `import threading`

**影响范围**: PerceptionPipeline 单例创建和重置

**潜在风险**: 无。原 asyncio.Lock 在模块加载时创建可能无事件循环导致崩溃。

---

### 4. screen_capture.py / model_client.py — 裸 except 修复

**变更文件**: [screen_capture.py](file:///e:/PROME/src/prome/agent_app/vision/screen_capture.py), [model_client.py](file:///e:/PROME/src/prome/agent_app/reasoning/model_client.py)

**变更内容**:
- `except:` 替换为 `except Exception:`
- 添加 `logger.debug/warning` 日志记录

**影响范围**: 屏幕捕获资源关闭、task_id UUID 解析

**潜在风险**: 无。`except Exception` 不会捕获 `KeyboardInterrupt`/`SystemExit`，行为更正确。

---

### 5. registry.py — exec() 安全沙箱

**变更文件**: [registry.py](file:///e:/PROME/src/prome/skills/registry.py)

**变更内容**:
- 新增 `_check_code_safety()` AST 安全检查方法，扫描危险模块导入、危险函数调用、危险属性访问
- 新增 `DANGEROUS_MODULES`、`DANGEROUS_BUILTINS`、`DANGEROUS_ATTRS` 常量
- 将 `exec(code_impl, globals(), local_vars)` 替换为 `exec(code_impl, restricted_globals, local_vars)`
- `restricted_globals` 仅包含安全的内置函数
- 添加 `import ast`、`import logging`

**影响范围**: SkillRegistryImpl.register_new_skill() 动态技能注册

**潜在风险**: 
- 已有的技能代码如果使用了 `isinstance`、`type`、`open` 等被禁用的函数，将无法注册
- AST 检查可能误报（如字符串中包含 "import os" 文本）
- 建议后续迭代中添加白名单机制，允许特定技能使用更多内置函数

---

### 6. inner.py — LLM 返回值 JSON 解析

**变更文件**: [inner.py](file:///e:/PROME/src/prome/loops/inner.py)

**变更内容**:
- 添加 `import json`
- 在获取 `llm_response` 后，检查类型是否为 `str`
- 如果是 `str`，先尝试 `json.loads()` 解析
- 解析失败时尝试提取 JSON 子串（`{` 到 `}` 之间）
- 均失败时回退为空字典 `{}`
- 修正 `async_step` 返回类型注解为 `State`（非 `Optional[State]`）

**影响范围**: InnerLoop.async_step() 的 LLM 响应处理

**潜在风险**: 
- JSON 提取逻辑可能提取到嵌套的 `}` 导致解析失败
- 回退为空字典时，thought 和 action_data 都为空，可能导致 Agent 不执行动作
- 建议后续迭代中统一 LLM Provider 的返回格式

---

## 二、P1 严重问题修复

### 7. 并发安全修复（5 个文件）

| 文件 | 变更内容 |
|------|---------|
| [token_counter.py](file:///e:/PROME/src/prome/core/token_counter.py) | 添加 `_lock = threading.Lock()` 双重检查锁定单例；添加 `_data_lock` 保护 `record_usage`；修正 `any` → `Any` 类型注解 |
| [provider_optimized.py](file:///e:/PROME/src/prome/llm/provider_optimized.py) | 添加 `_lock = threading.Lock()` 双重检查锁定单例 |
| [status_tracker.py](file:///e:/PROME/src/prome/agent_app/monitor/status_tracker.py) | `register_listener`/`unregister_listener` 使用 `self._lock`；`_notify_listeners` 先复制列表再迭代 |
| [progress.py](file:///e:/PROME/src/prome/agent_app/monitor/progress.py) | `register_callback`/`unregister_callback` 使用 `self._lock`；`_notify_callbacks` 先复制列表再迭代 |
| [shutdown.py](file:///e:/PROME/src/prome/meta/shutdown.py) | 新增 `_handlers_lock = threading.Lock()`；`register_handler` 使用 `_handlers_lock`；`execute_shutdown` 先复制 handlers 再迭代 |

### 8. 资源泄漏修复（4 个文件）

| 文件 | 变更内容 |
|------|---------|
| [workflow_engine.py](file:///e:/PROME/src/prome/agent_app/core/workflow_engine.py) | 新增 `close()` 方法调用 `executor.shutdown(wait=False)`；新增 `__del__` 调用 `close()` |
| [yolo_trainer.py](file:///e:/PROME/src/prome/admin/yolo_trainer.py) | 同上 |
| [sqlite_store.py](file:///e:/PROME/src/prome/world_state/sqlite_store.py) | 新增 `__aenter__`/`__aexit__` 上下文管理器协议；修复 `save_log` 缺少 `commit()`；修复 `get_logs` 死代码 |
| [environment_pool.py](file:///e:/PROME/src/prome/llm/environment_pool.py) | `__del__` 改为仅设置 `self.running = False`，不再调用 `stop_cleanup()`（含 join） |

### 9. 异常处理修复（20+ 个文件）

**批量修复**: 在以下文件的 `except Exception` 块中添加 `logger.warning/debug` 日志记录：

loops/middle.py, perception/ocr.py, perception/fallback.py, meta/health.py, admin/router.py, admin/launcher.py, agent_app/gui/app.py, agent_app/gui/yolo_widgets.py, agent_app/gui/macos_theme.py, core/unified_config.py, memory/chroma_vector_db.py, memory/vector_db.py, browser/learning.py, admin/yolo_annotator.py, admin/yolo_trainer.py, distillation/l1_to_l2.py, world_state/simhash_utils.py, llm/quantized_embedding.py, llm/distributed_cache.py, database/chromadb_pool.py

**新增 logger 的文件**: loops/middle.py, perception/ocr.py, perception/fallback.py, world_state/simhash_utils.py

### 10. 数据一致性修复（4 个文件）

| 文件 | 变更内容 |
|------|---------|
| [graph_db.py](file:///e:/PROME/src/prome/memory/graph_db.py) | `store_hypothesis` 使用 `session.begin_transaction()` 显式事务包裹节点创建和关系创建 |
| [state_manager.py (core)](file:///e:/PROME/src/prome/agent_app/core/state_manager.py) | 新增 `VALID_TRANSITIONS` 状态转换映射；`update_state` 中添加状态转换合法性校验 |
| [context_ram.py](file:///e:/PROME/src/prome/memory/context_ram.py) | 全面重构：添加 `threading.Lock` 保护；新增 `_log_index`/`_hypothesis_index` 字典索引（O(1) 查找）；所有方法添加锁保护 |
| [failure_tracker.py](file:///e:/PROME/src/prome/brains/failure_tracker.py) | 全面重构：添加 `threading.Lock` 保护；属性改为私有；所有读写操作添加锁保护；持久化 IO 在锁外执行 |

### 11. 安全修复（2 个文件）

| 文件 | 变更内容 |
|------|---------|
| [outer.py](file:///e:/PROME/src/prome/loops/outer.py) | 从 `restricted_globals` 中移除 `isinstance` 和 `type`（可用于反射逃逸） |
| [self_writer.py](file:///e:/PROME/src/prome/skills/self_writer.py) | 同上 |

### 12. 接口契约修复（3 个文件）

| 文件 | 变更内容 |
|------|---------|
| [protocols.py](file:///e:/PROME/src/prome/core/protocols.py) | `SkillRegistryProtocol` 新增 `register_new_skill` 方法；`MemoryProtocol` 新增 `query_graph_attribution` 方法 |
| [council_minimal.py](file:///e:/PROME/src/prome/core/council_minimal.py) | `MinimalCouncil` 添加 `CouncilProtocol` 继承 |

### 13. 性能修复（2 个文件）

| 文件 | 变更内容 |
|------|---------|
| [l2_to_l3.py](file:///e:/PROME/src/prome/distillation/l2_to_l3.py) | `_validate_principles` 和 `_detect_conflicts` 中的串行 LLM 调用改为 `asyncio.gather` 并行执行 |
| [context_ram.py](file:///e:/PROME/src/prome/memory/context_ram.py) | 新增 `_log_index`/`_hypothesis_index` 字典索引，`get_execution_log_by_id`/`get_hypothesis_by_id` 从 O(N) 降为 O(1) |

---

## 三、未修复项及原因

| # | 问题 | 未修复原因 |
|---|------|-----------|
| 12 | LLM Provider 全量 run_in_executor | 需要引入 httpx/aiohttp 替换 requests，涉及大量代码变更 |
| 23-24 | 缓存与数据库不一致 | 需要重新设计多级缓存架构，引入"先写DB再删缓存"策略 |
| 29 | subprocess 执行不受信代码 | 需要容器化隔离方案，超出当前修复范围 |
| 32 | critique() 违反语义契约 | 需要重构 CouncilRoleProtocol 接口设计 |
| 39 | Neo4j CREATE→MERGE | 需要数据迁移脚本，避免重复节点 |
| 46 | JSONVectorDB 全量读写 | 需要替换为 SQLite 或其他增量存储方案 |

---

## 四、回归测试建议

1. **事件总线**: 测试多线程并发 subscribe/publish 是否正常
2. **技能注册**: 测试使用 isinstance/type 的技能代码是否被正确拒绝
3. **InnerLoop**: 测试 LLM 返回字符串时的 JSON 解析
4. **ContextRAM**: 测试并发添加/查询执行日志和假设
5. **FailureTracker**: 测试并发记录失败/成功
6. **StateManager**: 测试非法状态转换是否被拒绝
7. **l2_to_l3**: 测试并行 LLM 调用的结果是否与串行一致
