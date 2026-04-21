# PROME 项目技术咨询文档

> 准备日期：2026-04-18
> 咨询目的：寻求专业架构指导

---

## 一、项目概述

PROME 是一个基于 LLM 的自主 Agent 系统，采用三层循环架构（Inner Loop / Middle Loop / Outer Loop）实现智能推理与技能进化。

### 核心技术栈

- **语言**: Python 3.10+
- **LLM Provider**: Ollama / VolcEngine / OpenAI / Anthropic
- **记忆系统**: 三层架构（ContextRAM / VectorDB / GraphDB）
- **知识蒸馏**: L0→L1→L2→L3 流水线
- **协议驱动**: `runtime_checkable` Protocol 接口
- **事件驱动**: UnifiedEventBus 统一事件总线

---

## 二、已修复的关键问题（2026-04-18）

### 1. 并发安全（7 处）

| 问题 | 修复方案 |
|------|---------|
| batch_processor.py 匿名锁无效 | 改为实例锁 `self.lock` |
| event_bus.py 核心数据结构无锁 | 添加 `threading.RLock` 保护 |
| pipeline.py asyncio.Lock 模块级误用 | 改为 `threading.Lock` + 双重检查锁定 |
| TokenCounter/LLMProvider 单例无锁 | 添加双重检查锁定 |
| 监听器列表无锁（3处） | 添加锁保护 |
| ContextRAM/FailureTracker 并发修改 | 全面重构添加锁+索引 |

### 2. 安全漏洞（2 处）

| 问题 | 修复方案 |
|------|---------|
| registry.py exec() 使用 globals() | 改为 restricted_globals + AST 安全扫描 |
| outer.py/self_writer.py 沙箱反射逃逸 | 移除 isinstance/type |

### 3. 运行时崩溃（2 处）

| 问题 | 修复方案 |
|------|---------|
| screen_capture.py/model_client.py 裸 except | 改为 except Exception + 日志 |
| inner.py LLM 返回 str 当 dict 使用 | 添加 JSON 解析 + 回退逻辑 |

### 4. 数据一致性（4 处）

| 问题 | 修复方案 |
|------|---------|
| graph_db.py 节点/关系创建无事务 | 添加 Neo4j 显式事务 |
| state_manager.py 状态转换无校验 | 添加 VALID_TRANSITIONS 映射 |
| store.py update_key_status 读写不同连接 | 改为同一连接事务 |
| sqlite_store.py save_log 缺少 commit | 添加 commit + 修复死代码 |

### 5. 性能优化（3 处）

| 问题 | 修复方案 |
|------|---------|
| l2_to_l3.py 串行 LLM 调用 | 改为 asyncio.gather 并行 |
| context_ram.py O(N) 线性扫描 | 添加 Dict 索引 O(1) 查找 |

### 6. 异常处理（日志）

修复了 20+ 处 `except Exception: pass` 缺失日志的问题。

---

## 三、剩余潜在隐患（需要专业指导）

以下是当前架构下难以自行解决的架构级问题，恳请指导：

### 问题 1：缓存与数据库不一致

**现状**：
- `HybridCache.set()` 先写 L1 缓存，再写 L2（Redis）
- 如果 L2 写入失败，L1 有数据而 L2 没有
- 没有回滚机制

**影响**：分布式部署时可能出现数据不一致

**当前缓解**：依赖 L1 缓存过期刷新

**期望指导**：
1. "先写 DB 再删缓存" vs "写缓存后异步写 DB" 哪种策略更适合本项目？
2. 是否需要引入分布式事务？还是接受最终一致性？

---

### 问题 2：exec() 沙箱与技能执行隔离

**现状**：
- `SkillRegistryImpl.register_new_skill()` 使用 `exec()` 执行 LLM 生成的代码
- 已添加 AST 安全扫描和 restricted_globals
- 但 Python 沙箱本质上不安全（可绕过）

**影响**：恶意 prompt 可能诱导执行危险操作

**当前缓解**：
- 清空 PYTHONPATH 环境变量
- 限制可导入模块列表
- AST 静态扫描

**期望指导**：
1. 本项目是否应该完全禁止动态代码执行？
2. 如果必须执行，是否应该引入容器化隔离（如 gVisor）？
3. 是否有更安全的替代方案（如 WebAssembly）？

---

### 问题 3：LLM Provider 异步化

**现状**：
- 所有 `async_generate_*` 方法内部使用 `loop.run_in_executor()` 包装同步的 `requests.post()`
- 默认线程池大小有限（CPU 核心数 × 5）

**影响**：高并发场景下，线程池成为瓶颈，异步调用吞吐量受限

**期望指导**：
1. 引入 `httpx.AsyncClient` 或 `aiohttp` 替换 `requests` 的工程量评估？
2. 是否应该保留同步 Provider 作为降级方案？
3. 连接池配置建议？

---

### 问题 4：Neo4j 节点幂等性

**现状**：
- `graph_db.py` 使用 `CREATE` 而非 `MERGE` 创建节点
- 重复调用可能创建重复节点

**影响**：图数据库中存在重复节点，影响查询准确性

**期望指导**：
1. 数据迁移方案：如何安全地将 CREATE 改为 MERGE？
2. 是否应该添加唯一性约束（Unique Constraint）？
3. 现有重复数据如何清理？

---

### 问题 5：JSONVectorDB 全量读写

**现状**：
- 每次 `store()` 都调用 `_save_db()` 全量写入 JSON 文件
- 使用 `indent=2` 格式化，I/O 开销大

**影响**：高频写入场景下性能差

**期望指导**：
1. 迁移到 SQLite 的数据迁移方案？
2. 或保留 JSON 格式但改为增量写入？

---

### 问题 6：接口契约不一致

**现状**：
- `SkillRegistryProtocol.register_skill()` vs `SkillRegistry.register_new_skill()` 方法名不同
- `MemoryProtocol` vs `MemoryManager` 方法集不同
- `MinimalCouncil` 声称实现 `CouncilProtocol` 但未继承

**影响**：类型检查失效，IDE 提示不准确

**当前缓解**：已部分修复

**期望指导**：
1. Protocol vs ABC 的最佳实践？应该用哪个？
2. 是否有工具可以自动检查 Protocol 实现完整性？

---

## 四、架构咨询问题清单

### 优先级 P0（紧急）

1. **动态代码执行**：项目是否应该完全禁止 `exec()`/`eval()`？如果必须，如何实现生产级安全隔离？

2. **缓存一致性**：在分布式部署场景下，多级缓存（L1/L2）与数据库的一致性策略是什么？

### 优先级 P1（重要）

3. **异步 HTTP**：是否应该将 `requests` 替换为原生异步客户端？替换成本与收益分析？

4. **图数据库**：CREATE→MERGE 迁移的推荐方案？唯一性约束的最佳实践？

### 优先级 P2（优化）

5. **存储方案**：JSONVectorDB 是否值得迁移到 SQLite？增量写入方案？

6. **接口设计**：Protocol vs ABC 的选择标准？接口契约的自动化验证？

---

## 五、代码仓库信息

- **主目录**: `E:\PROME`
- **源码**: `src/prome/`
- **关键模块**:
  - `core/` — 核心引擎、事件总线、配置
  - `loops/` — Inner/Middle/Outer Loop
  - `memory/` — 三层记忆系统
  - `skills/` — 技能注册与执行
  - `distillation/` — 知识蒸馏引擎
  - `perception/` — 感知模块

- **已创建文档**:
  - `docs/architecture/DEFECT_AUDIT_REPORT.md` — 完整审计报告
  - `docs/architecture/DEFECT_FIX_CHANGELOG.md` — 修复变更日志
  - `docs/architecture/ARCHITECTURE_AND_IMPLEMENTATION.md` — 架构与实现文档

---

## 六、期望的指导形式

1. **架构评审会**：针对上述 6 个问题进行深度讨论
2. **代码审查**：对已修复代码的安全性审查
3. **最佳实践建议**：Python 高并发、异步、容器化相关
4. **后续路线图**：哪些问题可以暂时容忍，哪些必须优先解决

---

> 本文档旨在帮助指导老师快速了解项目现状和待解决的技术挑战。
> 建议配合 `DEFECT_AUDIT_REPORT.md` 和源码一起阅读。
