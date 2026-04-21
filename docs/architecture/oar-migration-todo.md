# PROME OAR架构修复 TodoList

> 生成日期：2026-04-19
> 关联方案：[OAR迁移执行方案](./oar-migration-plan.md)
> 状态：待启动

---

## 总览

| 统计项 | 数量 |
|-------|------|
| 总阶段数 | 13 |
| 总任务数 | 42 |
| 预估净工期 | 75人日 |
| 含缓冲工期 | 98人日（约4.5个月） |
| 关键路径任务 | 10个阶段 |

---

## P0-pre：预研验证（3人日）

> **目标**：用现有数据模拟OAR格式转换，验证语义兼容性
> **前置依赖**：无
> **可并行**：是（独立阶段）

- [ ] **P0-pre-1**（1人日）：收集现有数据样本
  - 收集三脑的ActionResult样本（至少10条成功+10条失败）
  - 收集三环的ExecutionLog样本（至少10条成功+10条失败）
  - 收集ActionEdge样本（至少20条）
  - 输出：`data/samples/` 目录下存放样本文件

- [ ] **P0-pre-2**（1人日）：编写OAR格式转换脚本
  - 实现 `ActionResult → Reaction` 转换函数
  - 实现 `ExecutionLog → Reaction` 转换函数
  - 实现 `ActionEdge → UnifiedAction` 转换函数
  - 输出：`scripts/oar_convert.py`

- [ ] **P0-pre-3**（0.5人日）：验证字段映射兼容性
  - 逐字段映射验证：哪些字段可以直接映射，哪些需要推导，哪些缺失
  - 输出字段映射矩阵表
  - 输出：`docs/architecture/field-mapping-matrix.md`

- [ ] **P0-pre-4**（0.5人日）：验证语义兼容性
  - 验证 Reaction 的 `expected_outcome` 能否从 ActionEdge 的 `avg_reward` 推导
  - 验证 Reaction 的 `error_type` 能否从 ExecutionLog 的 `error_delta` 提取
  - 输出：`docs/architecture/semantic-compatibility-report.md`

**验收标准**：
- [ ] 模拟转换成功率 > 90%
- [ ] 输出完整的字段映射矩阵
- [ ] 输出语义兼容性报告

---

## P0：数据结构定义（5人日）

> **目标**：定义OAR数据结构+接口契约
> **前置依赖**：P0-pre 完成
> **可并行**：否（关键路径）

- [ ] **P0-1**（1人日）：定义 Observation 数据类
  - 在 `src/prome/foundation/oar_schemas.py` 中定义 `Observation` 类
  - 包含字段：state_id, timestamp, elements, raw_frame, context, explored_ratio
  - 添加 Pydantic 验证器

- [ ] **P0-2**（1人日）：定义 UnifiedAction 数据类
  - 在 `src/prome/foundation/oar_schemas.py` 中定义 `UnifiedAction` 类
  - 包含字段：action_id, skill_name, parameters, from_state_id, expected_outcome, reasoning
  - 定义 expected_outcome 的推导逻辑（从 ActionEdge.avg_reward）

- [ ] **P0-3**（1人日）：定义 Reaction 数据类
  - 在 `src/prome/foundation/oar_schemas.py` 中定义 `Reaction` 类
  - 包含字段：reaction_id, action_id, success, actual_observation, error_type, error_message, duration_ms, reward, knowledge_hints
  - 定义 error_type 枚举（timeout, parameter_error, not_found, permission_error, network_error, resource_error, state_error, execution_error）

- [ ] **P0-4**（1人日）：定义 Knowledge 数据类
  - 在 `src/prome/foundation/oar_schemas.py` 中定义 `Knowledge` 类
  - 包含字段：knowledge_id, source_reaction_ids, knowledge_type, content, confidence, applicable_states, created_at, version
  - 定义 knowledge_type 枚举（experience, causal, skill）

- [ ] **P0-5**（1人日）：定义接口契约（Protocol）
  - 定义 `ObservationProtocol`
  - 定义 `ActionProtocol`
  - 定义 `ReactionProtocol`
  - 定义 `KnowledgeProtocol`
  - 确保 P1 和 P2 可基于契约并行开发

**验收标准**：
- [ ] 所有数据结构定义完成并通过类型检查
- [ ] 接口契约定义完成
- [ ] 团队评审通过（所有模块负责人签字确认）

---

## P1：三脑输出适配（6人日）

> **目标**：Archivist输出Reaction格式，保留旧格式兼容
> **前置依赖**：P0 完成
> **可并行**：与 P2 并行

- [ ] **P1-1**（1人日）：创建 Archivist 适配器
  - 在 `src/prome/brains/archivist_adapter.py` 中创建适配器类
  - 实现 `observe() → Reaction` 转换方法
  - 保留旧的 `observe() → L0日志` 方法

- [ ] **P1-2**（1人日）：实现 Reaction 生成逻辑
  - 从 ActionResult 提取 success, duration_ms, reward
  - 从 ActionEdge 推导 expected_outcome
  - 从 error_delta 提取 error_type 和 error_message

- [ ] **P1-3**（1人日）：实现实际观测捕获
  - 在 Actor.execute() 后捕获实际状态
  - 将实际状态包装为 Observation 格式
  - 关联到 Reaction.actual_observation

- [ ] **P1-4**（1人日）：编写单元测试
  - 测试 Reaction 生成的正确性
  - 测试 expected_outcome 推导的正确性
  - 测试 error_type 提取的正确性

- [ ] **P1-5**（1人日）：编写集成测试
  - 测试 Archivist → Reaction 完整流程
  - 测试旧格式兼容层正常工作

- [ ] **P1-6**（1人日）：代码审查与优化
  - 修复测试发现的问题
  - 性能优化（Reaction 生成延迟 < 5ms）

**验收标准**：
- [ ] 单元测试覆盖率 > 90%
- [ ] 集成测试通过
- [ ] Reaction 输出正确，旧格式兼容

---

## P2：三环输入适配（5人日）

> **目标**：MiddleLoop消费Reaction格式
> **前置依赖**：P0 完成
> **可并行**：与 P1 并行

- [ ] **P2-1**（1人日）：创建 MiddleLoop 适配器
  - 在 `src/prome/loops/middle_loop_adapter.py` 中创建适配器类
  - 实现 `Reaction → MiddleLoop输入` 转换方法
  - 保留旧的 `ExecutionLog` 输入方法

- [ ] **P2-2**（1人日）：实现失败分析逻辑
  - 从 Reaction 中提取失败案例
  - 实现错误特征提取（复用 ErrorFeatureExtractor）
  - 实现相似错误检索

- [ ] **P2-3**（1人日）：实现假设生成逻辑
  - 基于 Reaction 的错误信息生成 Hypothesis
  - 实现假设优先级评估
  - 实现假设去重

- [ ] **P2-4**（1人日）：编写单元测试
  - 测试 Reaction → Hypothesis 转换
  - 测试失败分析逻辑
  - 测试假设生成逻辑

- [ ] **P2-5**（1人日）：编写集成测试
  - 测试 MiddleLoop 处理 Reaction 完整流程
  - 测试旧格式兼容层正常工作

**验收标准**：
- [ ] 单元测试覆盖率 > 90%
- [ ] 集成测试通过
- [ ] MiddleLoop 可处理 Reaction 格式

---

## P3：事件总线骨架（6人日）

> **目标**：定义OAR事件类型，注册核心订阅者
> **前置依赖**：P0 完成
> **可并行**：与 P4a 部分并行

- [ ] **P3-1**（1人日）：定义 OAR 事件类型
  - 在 `src/prome/core/event_bus.py` 中添加事件类型：
    - `oar.observation_created`
    - `oar.action_executed`
    - `oar.reaction_generated`
    - `oar.knowledge_extracted`
    - `oar.skill_registered`

- [ ] **P3-2**（1人日）：实现事件发布器
  - 在 Archivist 中发布 `oar.reaction_generated` 事件
  - 在 Actor 中发布 `oar.action_executed` 事件
  - 在 Planner 中发布 `oar.observation_created` 事件

- [ ] **P3-3**（1人日）：实现 MemoryManager 事件订阅
  - MemoryManager 订阅 `oar.reaction_generated` 事件
  - 实现事件驱动的存储逻辑

- [ ] **P3-4**（1人日）：实现 MiddleLoop 事件订阅
  - MiddleLoop 订阅 `oar.reaction_generated` 事件（仅失败案例）
  - 实现事件驱动的分析逻辑

- [ ] **P3-5**（1人日）：编写性能测试
  - 测试事件发布-订阅延迟
  - 测试高并发场景下的事件处理能力
  - 目标：延迟 < 50ms

- [ ] **P3-6**（1人日）：实现 fallback 机制
  - 当事件总线延迟 > 50ms 时，自动切换为直接调用
  - 实现延迟监控和告警

**验收标准**：
- [ ] 所有 OAR 事件类型定义完成
- [ ] 核心模块已注册为订阅者
- [ ] 事件发布-订阅延迟 < 50ms
- [ ] Fallback 机制正常工作

---

## P4a：短期记忆迁移（4人日）

> **目标**：ContextRAM存原始Reaction
> **前置依赖**：P1 + P3 完成
> **可并行**：否

- [ ] **P4a-1**（1人日）：修改 ContextRAM 数据结构
  - 在 `src/prome/memory/context_ram.py` 中添加 Reaction 存储
  - 定义 Reaction 在内存中的存储格式
  - 实现容量限制和淘汰策略

- [ ] **P4a-2**（1人日）：实现 Reaction 存储方法
  - 实现 `store_reaction(reaction: Reaction) → str`
  - 实现 `get_reaction(reaction_id: str) → Optional[Reaction]`
  - 实现 `get_recent_reactions(limit: int) → List[Reaction]`

- [ ] **P4a-3**（1人日）：实现并发安全
  - 添加读写锁保护
  - 实现线程安全的存储和检索
  - 编写并发测试

- [ ] **P4a-4**（1人日）：编写测试
  - 单元测试：存储和检索正确性
  - 并发测试：多线程读写安全
  - 性能测试：存储延迟 < 5ms

**验收标准**：
- [ ] ContextRAM 可存储和检索 Reaction
- [ ] 并发测试通过
- [ ] 存储延迟 < 5ms

---

## P4b：知识分层（8人日）

> **目标**：VectorDB存经验，GraphDB存因果
> **前置依赖**：P4a 完成
> **可并行**：否

- [ ] **P4b-1**（2人日）：实现 VectorDB 经验存储
  - 定义经验数据结构：从 Reaction 中提取经验模式
  - 实现 `store_experience(reaction: Reaction) → str`
  - 实现 `retrieve_similar_experiences(query: str, top_k: int) → List[Experience]`
  - 经验存储格式：`{action_context, outcome, success, parameters, timestamp}`

- [ ] **P4b-2**（2人日）：实现 GraphDB 因果存储
  - 定义因果数据结构：从失败 Reaction 中提取因果关系
  - 实现 `store_causal_rule(condition: str, action: str, outcome: str) → str`
  - 实现 `query_causal_rules(condition: str) → List[CausalRule]`
  - 因果关系格式：`(error_condition) --[causes]--> (recommended_fix)`

- [ ] **P4b-3**（1人日）：实现知识提炼逻辑
  - 从成功 Reaction 中提炼经验模式
  - 从失败 Reaction 中提炼因果关系
  - 实现 LLM 辅助的知识提炼（可选）

- [ ] **P4b-4**（1人日）：实现三层差异化存储验证
  - ContextRAM：存储原始 Reaction（完整数据）
  - VectorDB：存储经验摘要（语义向量）
  - GraphDB：存储因果规则（关系图）
  - 编写验证测试确保三层内容差异化

- [ ] **P4b-5**（2人日）：编写集成测试
  - 测试三层存储的完整流程
  - 测试知识检索的正确性
  - 测试数据一致性

**验收标准**：
- [ ] 三层存储内容差异化验证通过
- [ ] 知识检索正确率 > 80%
- [ ] 集成测试通过

---

## P5a：蒸馏L0→L1（5人日）

> **目标**：实现L0→L1触发逻辑和LLM提炼，产出房间知识
> **前置依赖**：P4b 完成
> **可并行**：否

- [ ] **P5a-1**（1人日）：实现状态计数器
  - 在 `src/prome/distillation/trigger.py` 中实现计数器
  - 追踪每个 state_id 的首次/最后出现时间
  - 实现 "探索100个状态后触发" 逻辑

- [ ] **P5a-2**（1人日）：实现 L0 日志聚合
  - 从 ContextRAM 中聚合 L0 级别的原始日志
  - 按房间/场景分组
  - 实现日志去重和排序

- [ ] **P5a-3**（2人日）：实现 LLM 提炼 Prompt
  - 设计 L0→L1 的 LLM Prompt 模板
  - 实现 Prompt 参数化（场景名称、日志数量、提炼维度）
  - 编写多套 Prompt 备选方案
  - 进行 Prompt 调优测试

- [ ] **P5a-4**（1人日）：实现 L1 知识存储
  - 将提炼出的房间知识存储到 VectorDB
  - 实现知识版本管理
  - 编写端到端测试

**验收标准**：
- [ ] 状态计数器正常工作
- [ ] LLM 提炼产出至少1条有效的房间知识
- [ ] 端到端测试通过

---

## P5b：蒸馏L1→L2（5人日）

> **目标**：实现L1→L2会话汇总，产出会话知识
> **前置依赖**：P5a 完成
> **可并行**：否

- [ ] **P5b-1**（1人日）：实现会话结束回调
  - 在 SessionManager.end_session() 中触发蒸馏
  - 实现会话 L1 知识的聚合
  - 实现知识去重和合并

- [ ] **P5b-2**（1人日）：实现 LLM 会话汇总 Prompt
  - 设计 L1→L2 的 LLM Prompt 模板
  - 实现会话知识摘要生成
  - 进行 Prompt 调优

- [ ] **P5b-3**（1人日）：实现 L2 知识存储
  - 将会话知识存储到 GraphDB
  - 实现知识关联（链接到相关的 L1 知识）
  - 实现知识版本管理

- [ ] **P5b-4**（2人日）：编写端到端测试
  - 模拟完整会话流程
  - 验证 L1→L2 蒸馏触发
  - 验证 L2 知识产出质量

**验收标准**：
- [ ] 会话结束自动触发 L1→L2 蒸馏
- [ ] LLM 提炼产出至少1条有效的会话知识
- [ ] 端到端测试通过

---

## P5c：蒸馏L2→L3（8人日）

> **目标**：实现L2→L3跨会话关联，产出跨会话原则
> **前置依赖**：P5b 完成
> **可并行**：否

- [ ] **P5c-1**（2人日）：实现游戏完成追踪
  - 定义"游戏/任务完成"的判定条件
  - 实现完成次数计数器
  - 实现 "完成5+游戏后触发" 逻辑

- [ ] **P5c-2**（2人日）：实现跨会话知识聚合
  - 从 GraphDB 中聚合多个会话的 L2 知识
  - 实现知识关联分析（寻找跨会话的共同模式）
  - 实现知识去重和优先级排序

- [ ] **P5c-3**（2人日）：实现 LLM 跨会话提炼 Prompt
  - 设计 L2→L3 的 LLM Prompt 模板
  - 实现跨会话模式提取
  - 进行 Prompt 调优

- [ ] **P5c-4**（2人日）：实现 L3 知识存储和技能化
  - 将跨会话原则存储到 GraphDB
  - 实现原则到技能的转换（可选）
  - 编写端到端测试

**验收标准**：
- [ ] 跨会话追踪正常工作
- [ ] LLM 提炼产出至少1条有效的跨会话原则
- [ ] 端到端测试通过

---

## P6：真实数据导入（10人日）

> **目标**：录制工具+转换工具开发
> **前置依赖**：P0 完成
> **可并行**：是（独立进行）

- [ ] **P6-1**（3人日）：开发录制工具
  - 实现屏幕操作录制功能
  - 录制内容：截图序列 + 键鼠操作序列 + 时间戳
  - 输出格式：`recording.json`（包含 Observation + Action 序列）

- [ ] **P6-2**（3人日）：开发转换工具
  - 实现 `recording.json → InnerLoop输入` 转换
  - 将录制的 Observation 转换为 SimulationEnvironment 可消费的格式
  - 实现时间序列回放功能

- [ ] **P6-3**（2人日）：开发回放验证工具
  - 实现 InnerLoop 对录制数据的回放
  - 验证回放结果与原始操作的一致性
  - 实现差异报告生成

- [ ] **P6-4**（2人日）：编写使用文档和示例
  - 编写录制工具使用文档
  - 提供至少2个录制示例
  - 编写转换和回放的使用指南

**验收标准**：
- [ ] 录制工具可正常录制屏幕操作
- [ ] 转换工具可将录制数据转换为 InnerLoop 输入
- [ ] 回放验证通过，差异 < 10%

---

## P7：集成测试（12人日）

> **目标**：全链路测试+性能测试
> **前置依赖**：P5c + P6 完成
> **可并行**：否

- [ ] **P7-1**（2人日）：编写全链路测试用例
  - 设计端到端测试场景（至少5个）
  - 覆盖场景：排序任务、导航任务、组装任务、数据处理、物体操作
  - 定义每个场景的预期输出

- [ ] **P7-2**（2人日）：实现测试自动化框架
  - 搭建测试执行环境
  - 实现测试结果自动收集和报告生成
  - 实现失败用例自动重试

- [ ] **P7-3**（3人日）：执行全链路测试
  - 运行所有测试场景
  - 记录测试结果和性能数据
  - 分析失败原因并修复

- [ ] **P7-4**（2人日）：执行性能测试
  - 测试系统响应延迟
  - 测试事件总线延迟
  - 测试记忆系统检索延迟
  - 测试蒸馏管线处理时间

- [ ] **P7-5**（3人日）：修复集成问题
  - 修复测试中发现的 bug
  - 优化性能瓶颈
  - 重新执行测试验证修复效果

**验收标准**：
- [ ] 所有测试场景通过
- [ ] 性能指标达标（见验收标准总览）
- [ ] 无阻塞性 bug

---

## P8：性能回归测试（5人日）

> **目标**：性能对比测试
> **前置依赖**：P7 完成
> **可并行**：否

- [ ] **P8-1**（1人日）：建立性能基线
  - 测量修复前系统各项性能指标
  - 记录基线数据

- [ ] **P8-2**（2人日）：测量修复后性能
  - 测量修复后系统各项性能指标
  - 对比基线数据
  - 计算性能变化百分比

- [ ] **P8-3**（1人日）：编写性能报告
  - 整理性能对比数据
  - 分析性能变化原因
  - 提出优化建议

- [ ] **P8-4**（1人日）：性能优化（如需）
  - 如果性能降级 > 20%，进行优化
  - 重新测试验证优化效果

**验收标准**：
- [ ] 性能降级 < 20%
- [ ] 性能报告完成
- [ ] 所有优化措施已实施

---

## 里程碑计划

| 里程碑 | 包含阶段 | 预计完成时间（2人并行） | 关键交付物 |
|-------|---------|----------------------|-----------|
| M1：数据结构就绪 | P0-pre, P0 | 第2周 | OAR数据结构、接口契约 |
| M2：核心适配完成 | P1, P2, P3 | 第4周 | 三脑/三环适配、事件总线 |
| M3：记忆系统就绪 | P4a, P4b | 第6周 | 三层差异化记忆存储 |
| M4：蒸馏管线跑通 | P5a, P5b, P5c | 第10周 | L0→L1→L2→L3 全链路 |
| M5：真实数据可用 | P6 | 第8周（独立） | 录制+转换工具 |
| M6：集成完成 | P7, P8 | 第12周 | 全链路测试通过、性能报告 |

---

## 每日站会检查项

| 检查项 | 说明 |
|-------|------|
| 当前阶段 | 正在执行哪个阶段的任务？ |
| 完成进度 | 当前阶段的任务完成百分比？ |
| 阻塞项 | 是否有阻塞当前任务的依赖或问题？ |
| 风险预警 | 是否有延期风险？ |
| 明日计划 | 明天计划完成哪些任务？ |

---

## 周回顾检查项

| 检查项 | 说明 |
|-------|------|
| 本周完成 | 本周完成了哪些阶段/任务？ |
| 进度对比 | 实际进度 vs 计划进度的偏差？ |
| 问题汇总 | 本周遇到哪些问题？如何解决？ |
| 风险更新 | 风险矩阵是否有变化？ |
| 下周计划 | 下周计划完成哪些阶段？ |
| 资源需求 | 是否需要额外资源支持？ |
