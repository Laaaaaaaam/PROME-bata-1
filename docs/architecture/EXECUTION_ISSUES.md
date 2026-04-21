# 执行过程发现的潜在隐患与问题

> 日期：2026-04-18
> 基于：DCALL 第一轮 T1-T7 + DCALL 第二轮 T1-T9 执行过程
> 版本：v2.0 — 合并第一轮隐患，标注已解决项，新增第二轮发现
> 
> **⚠️ 搁置策略**：所有未解决风险已记录，暂不修复，优先推进 Phase 1 UCB-Skill MVP。
> 后续开发中发现的新风险同样记录到本文档，不中断开发流程。

---

## 一、已解决的隐患（第一轮）

| # | 问题 | 原风险等级 | 解决方式 |
|---|------|-----------|---------|
| 1 | l2_to_l3.py `_init_stores` 未调用导致属性名不一致 | 🔴 致命 | T1修复：统一为 `self.chroma/self.graph/self.llm`，删除 `_init_stores` |
| 6 | Outbox 无清理机制 | 🟡 中 | T3修复：添加 `cleanup_outbox()` + `mark_outbox_failed()` + `retry_failed_outbox()` |

---

## 二、执行过程发现的新问题（第二轮）

### 1. UnifiedMemorySystem._publish_event 使用 publish_nowait 的可靠性

**文件**: [unified_memory.py](file:///e:/PROME/src/prome/core/unified_memory.py#L49-L53)

**问题**: `store_log` 和 `store_hypothesis` 写入成功后通过 `publish_nowait` 发布事件。`publish_nowait` 在没有运行中的事件循环时会退化为同步调用，此时 async handler 会被跳过并关闭。如果 ChromaDB/Neo4j 的写入依赖 async handler，在非 async 上下文中调用 `store_log` 时事件会丢失。

**严重程度**: 🟠 高 — 非异步调用路径中事件丢失

**建议**: 
- 短期：在 `_publish_event` 中记录事件到 outbox 表作为兜底
- 中期：确保所有调用 `store_log` 的路径都是 async 的

---

### 2. RateLimitedProvider 的 asyncio.Lock 在非 async 上下文不可用

**文件**: [rate_limiter.py](file:///e:/PROME/src/prome/llm/rate_limiter.py#L28)

**问题**: `RateLimitedProvider._lock` 是 `asyncio.Lock`，如果 `__getattr__` 代理的同步方法被调用（如 `generate()`），不会经过限流。当前设计只对 async 方法限流，同步方法直接透传。如果调用方混用 sync/async 方法，同步调用会绕过限流。

**严重程度**: 🟡 中 — 取决于调用方是否混用 sync/async

**建议**: 在同步方法中也加入 `time.sleep` 限流，或在文档中明确标注"仅限 async 调用路径"

---

### 3. CausalEntity 新增字段的向后兼容性

**文件**: [schemas.py](file:///e:/PROME/src/prome/foundation/schemas.py#L117-L122)

**问题**: `CausalEntity` 新增了 `confidence`、`confidence_decay_rate`、`evidence_count`、`last_validated_at` 四个字段，都有默认值，不会破坏现有代码。但如果已有代码通过 `**kwargs` 或 `model_dump()` 序列化/反序列化 CausalEntity，新字段会自动包含在输出中，可能导致：
- 存储到 Neo4j 的节点属性增加
- JSON 序列化体积增大
- 与旧版本数据格式不兼容

**严重程度**: 🟡 中 — 默认值保证不崩溃，但数据格式变化需注意

**建议**: 在 Neo4j 写入时使用 `ON CREATE SET` 而非全量覆盖，避免新字段覆盖旧数据

---

### 4. SkillRegistry 去重检查的 AST 签名碰撞

**文件**: [registry.py](file:///e:/PROME/src/prome/skills/registry.py#L48-62)

**问题**: `_compute_ast_signature` 只提取函数名和调用名，不包含函数体逻辑。两个功能完全不同但结构相似的技能（如 `click_button_A` 和 `click_button_B`）可能产生相同的 AST 签名，导致误判为重复。

**严重程度**: 🟡 中 — 误判会导致合法技能被拒绝注册

**建议**: 
- 在去重检查中增加参数名/常量值的提取
- 或将 AST 签名匹配改为"警告但不拒绝"，由人工确认

---

### 5. Neo4j MERGE 与唯一约束的交互

**文件**: [graph_db.py](file:///e:/PROME/src/prome/memory/graph_db.py#L53-L60)

**问题**: `store_execution_log` 使用 `MERGE (el:ExecutionLog {id: $id})`，如果已有重复数据（在添加唯一约束之前创建的），MERGE 可能匹配到多个节点，导致 `CardinalityViolation` 错误。

**严重程度**: 🟠 高 — 首次部署到有历史数据的 Neo4j 时可能崩溃

**缓解**: `_ensure_constraints` 在 `__init__` 中调用，如果约束创建失败会 warning 但不阻止启动

**建议**: 在 MERGE 操作中添加 `try/except` 处理 `CardinalityViolation`，或提供数据清理脚本

---

### 6. Outbox retry_failed_outbox 的 SQL 逻辑可能不准确

**文件**: [admin/store.py](file:///e:/PROME/src/prome/admin/store.py)

**问题**: `retry_failed_outbox` 的 SQL 子查询 `GROUP BY event_type, payload HAVING COUNT(*) > max_retries` 逻辑有误。它统计的是"同一 event_type+payload 组合的失败记录数"，而非"同一条记录的重试次数"。如果同一事件类型+负载失败3次（3条不同记录），所有3条都不会被重试，即使每条只失败了一次。

**严重程度**: 🟡 中 — 重试逻辑不够精确

**建议**: 在 outbox 表中添加 `retry_count` 字段，直接按重试次数判断

---

### 7. graph_db.py _ensure_constraints 中 State 约束与现有数据

**文件**: [graph_db.py](file:///e:/PROME/src/prome/memory/graph_db.py#L29-31)

**问题**: 新增的 `CREATE CONSTRAINT FOR (s:State) REQUIRE s.state_id IS UNIQUE` 如果数据库中已存在 `state_id` 重复的 State 节点，约束创建会失败。但当前代码中没有任何地方使用 `MERGE` 写入 State 节点（`store_execution_log` 和 `store_hypothesis` 只操作 ExecutionLog 和 Hypothesis），State 节点可能由其他模块（如 `GraphManager`）写入。

**严重程度**: 🟡 中 — 取决于 State 节点是否有重复

**建议**: 在 `_ensure_constraints` 中为每个约束创建单独 try/except，避免一个约束失败影响其他约束

---

### 8. executor.py 环境变量不足（延续第一轮 #2）

**文件**: [executor.py](file:///e:/PROME/src/prome/skills/executor.py#L30-40)

**问题**: `_build_safe_env()` 仅传递 7 个环境变量。第二轮未修改此文件，问题仍然存在。特别是 `APPDATA` 和 `LOCALAPPDATA` 缺失可能导致某些 Python 包无法找到配置文件。

**严重程度**: 🟡 中 — 取决于技能代码的依赖

**建议**: 添加 `APPDATA`、`LOCALAPPDATA`、`PROGRAMDATA` 到白名单

---

## 三、架构级隐患（延续 + 新增）

### 9. 指导文档的 `resource.setrlimit` 在 Windows 不可用（延续 #8）

**来源**: DC1 在 DCALL 第一轮讨论中指出

**问题**: 指导文档 B2 节建议使用 `resource.setrlimit` 限制子进程资源，PROME 运行在 Windows 上完全不可用。

**严重程度**: 🟠 高 — 指导文档的方案在当前平台不可行

**当前缓解**: executor.py 使用 `CREATE_NO_WINDOW` + 最小化环境变量替代

---

### 10. 缓存一致性仍未完全解决（延续 #10）

**来源**: 原审计报告 #23, #24

**问题**: T6 实现了"写DB+发事件"模式，但 `log.stored` 和 `hypothesis.stored` 事件尚无订阅者消费。ChromaDB 和 Neo4j 的异步写入仍依赖原有同步路径。

**严重程度**: 🟠 高 — 事件驱动写入的完整闭环尚未形成

**当前状态**: 事件已发布，订阅者待实现

---

### 11. 知识污染正反馈（DCALL 第二轮 DC2 提出）

**来源**: 指导文档A E节

**问题**: L1 幻觉 → L2 扩散 → L3 固化。T8 添加了 `confidence_decay` 字段和 `decay_confidence()`/`reinforce_confidence()` 方法，但没有调用点。当前蒸馏管线不会在验证失败时调用 `decay_confidence()`。

**严重程度**: 🟡 中 — 机制已就绪但未接入

**建议**: 在 L2→L3 蒸馏的 `_validate_principles` 中，当验证不通过时调用 `decay_confidence()`

---

### 12. 技能库膨胀（DCALL 第二轮 DC2 提出）

**来源**: 指导文档A E节

**问题**: T9 实现了注册时去重检查，但已有技能库中没有 GC 机制。长期运行后，技能库可能包含大量低质量或过时的技能。

**严重程度**: 🟡 中 — 短期不会爆发，长期需要解决

**建议**: 实现 `SkillRegistryImpl.prune_low_confidence(threshold=0.3)` 方法，定期清理低置信度技能

---

## 四、待验证项

| # | 项目 | 验证方法 | 优先级 |
|---|------|---------|--------|
| 1 | Neo4j MERGE 在有重复数据时的行为 | 在有历史数据的 Neo4j 实例上测试 `store_execution_log` | 高 |
| 2 | `publish_nowait` 在非 async 上下文的事件丢失 | 编写测试用例验证同步调用 `store_log` 时事件是否到达 | 高 |
| 3 | RateLimitedProvider 同步方法绕过限流 | 混用 sync/async 调用并检查限流效果 | 中 |
| 4 | AST 签名碰撞率 | 生成 100 个不同技能代码，检查碰撞率 | 中 |
| 5 | CausalEntity 新字段对 Neo4j 存储的影响 | 对比新旧版本写入的节点属性 | 低 |
| 6 | `retry_failed_outbox` SQL 逻辑准确性 | 构造失败场景验证重试行为 | 中 |

---

## 五、风险矩阵

| # | 问题 | 可能性 | 影响 | 风险等级 |
|---|------|--------|------|---------|
| 1 | publish_nowait 事件丢失 | 高 | 高 | 🔴 |
| 5 | Neo4j MERGE + 重复数据 | 中 | 高 | 🟠 |
| 8 | rlimit Windows 不可用 | 确定 | 中 | 🟠 |
| 10 | 缓存一致性闭环未形成 | 高 | 高 | 🟠 |
| 2 | RateLimitedProvider 同步绕过 | 中 | 中 | 🟡 |
| 3 | CausalEntity 向后兼容 | 低 | 中 | 🟡 |
| 4 | AST 签名碰撞 | 中 | 中 | 🟡 |
| 6 | retry_failed_outbox SQL | 中 | 低 | 🟡 |
| 7 | State 约束与现有数据 | 低 | 中 | 🟡 |
| 11 | 知识污染未接入 | 高 | 中 | 🟡 |
| 12 | 技能库膨胀 | 高 | 低 | 🟡 |

---

## 六、建议的下一步优先行动

1. **🔴 紧急**：为 `store_log`/`store_hypothesis` 添加 outbox 兜底写入，确保事件不丢失
2. **🟠 重要**：在 Neo4j MERGE 操作中添加 `CardinalityViolation` 异常处理
3. **🟠 重要**：实现 `log.stored`/`hypothesis.stored` 事件的订阅者，完成事件驱动写入闭环
4. **🟡 建议**：在 `_validate_principles` 中接入 `decay_confidence()` 调用
5. **🟡 建议**：实现 `SkillRegistryImpl.prune_low_confidence()` 方法

---

## 七、Phase 1 UCB-Skill MVP 实现过程发现的新风险

### 13. BanditStat import 路径错误（已修复）

**来源**: Layer 2 实现过程

**问题**: `context_ram.py`、`manager.py`、`protocols.py`、`unified_memory.py` 中 `from ..foundation.bandit_models import BanditStat` 路径错误，`bandit_models.py` 位于 `skills/` 而非 `foundation/`。

**严重程度**: 🔴 致命 — 运行时 ImportError

**状态**: ✅ 已修复，统一为 `from ..skills.bandit_models import BanditStat`

---

### 14. FailureMode/RewardComponents/SelectionMeta 定义顺序错误（已修复）

**来源**: Layer 0 Schema 扩展

**问题**: `ExecutionLog` 引用了 `FailureMode`、`RewardComponents`、`SelectionMeta`，但这些类原本定义在文件末尾（`ExecutionLog` 之后），导致 `NameError`。

**严重程度**: 🔴 致命 — 运行时 NameError

**状态**: ✅ 已修复，将三个类移到 `ExecutionLog` 之前

---

### 15. UCB 冷启动时所有臂分数为 inf，总是选第一个候选

**来源**: Layer 3 UCB 选择器测试

**问题**: 当所有候选的 `visit_count < min_visits_before_exploit` 时，UCB 分数全部为 `inf`，`max(scores)` 总是返回第一个 `inf`（即第一个候选）。这意味着冷启动阶段 UCB 不会探索不同候选，而是反复选同一个。

**严重程度**: 🟡 中 — 冷启动探索不充分

**建议**: 在所有分数为 `inf` 时，改为随机选择未充分探索的候选，而非总是选第一个

---

### 16. UnifiedSkillExecutor._ensure_memory() 每次创建新实例

**来源**: Layer 5 执行器改造

**问题**: `_ensure_memory()` 方法每次调用都创建新的 `UnifiedMemorySystem()` 实例，导致 BanditStat 存储在临时实例中，下次调用时数据丢失。

**严重程度**: 🟠 高 — UCB 统计无法持久化

**建议**: 将 memory 实例缓存为 `self._memory` 属性，或通过构造函数注入

---

### 17. execute_step_with_ucb 中 _execute_skill_func 不走 Actor 路径

**来源**: Layer 5 执行器改造

**问题**: `execute_step_with_ucb` 直接调用 `skill_func(**action.parameters)`，绕过了 `execute()`/`execute_sync()` 的 primitive/skill 分发逻辑。对于底层操作（click/type/scroll），应该走 Actor 路径。

**严重程度**: 🟡 中 — 底层操作可能执行失败

**建议**: 在 `execute_step_with_ucb` 中判断是否为 primitive action，如果是则走 Actor 路径
