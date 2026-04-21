# PROME 需求基线

> 版本: v1.0 | 日期: 2026-04-11 | 作者: PROME-Claw-Architect | 溯源: docs/ 全量精读

---

## 0. 已排除清单

以下文档位于 `docs/archive/` 目录，属于历史/废弃文档，**未纳入本次精读**：

| 排除文件                                         | 排除原因              |
| -------------------------------------------- | ----------------- |
| `archive/document-migration-checklist.md`    | /archive/ 目录      |
| `archive/README_OLD_BACKUP.md`               | *OLD* + /archive/ |
| `archive/PROME_OPERATION_MANUAL.md`          | /archive/ 目录      |
| `archive/OPTIMIZATION_CATALOG.md`            | /archive/ 目录      |
| `archive/SYSTEM_ARCHITECTURE_ASSESSMENT.md`  | /archive/ 目录      |
| `archive/PERFORMANCE_OPTIMIZATION_REPORT.md` | /archive/ 目录      |
| `archive/KNOWLEDGE_GRAPH_DOCUMENTATION.md`   | /archive/ 目录      |
| `archive/RL_EXPERIMENT_REPORT.md`            | /archive/ 目录      |
| `archive/RL_MODULE_DOCUMENTATION.md`         | /archive/ 目录      |
| `archive/SYSTEM_OPTIMIZATION.md`             | /archive/ 目录      |
| `archive/INNER_LOOP_README.md`               | /archive/ 目录      |
| `archive/MIDDLE_LOOP_README.md`              | /archive/ 目录      |

**已精读有效文档共 17 篇**，覆盖 architecture/、modules/、guides/、development/、optimization/、experiments/ 六大子目录。

---

## 1. 技术规范

| 要素       | 内容                                                  | 来源文档(章节号)                                                                                                       |
| -------- | --------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| 核心语言     | Python 3.9+                                         | [overview.md](architecture/overview.md) §5                                                                      |
| 数据验证     | Pydantic V2                                         | [overview.md](architecture/overview.md) §5                                                                      |
| 配置管理     | Pydantic Settings + .env                            | [configuration.md](guides/configuration.md) §核心配置                                                               |
| LLM 集成   | OpenAI / 智谱 AI (GLM-4)                              | [overview.md](architecture/overview.md) §5, [configuration.md](guides/configuration.md) §LLM配置                  |
| Agent 框架 | LangChain (ReAct)                                   | [inner-loop.md](modules/inner-loop.md) §核心组件, [requirements.txt](../requirements.txt)                           |
| 向量数据库    | ChromaDB (生产) / JSON Vector DB (轻量)                 | [memory-system.md](modules/memory-system.md) §核心组件, [overview.md](architecture/overview.md) §5                  |
| 图数据库     | Neo4j (主) / NetworkX (本地备选)                         | [knowledge-graph.md](modules/knowledge-graph.md) §接口说明                                                          |
| 缓存       | L1 LRU内存 + L2 Redis                                 | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-001                                         |
| 分布式缓存    | Redis Cluster + 一致性哈希分片                             | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-007                                         |
| 嵌入模型     | sentence-transformers all-MiniLM-L6-v2              | [memory-system.md](modules/memory-system.md) §参数定义                                                              |
| 嵌入量化     | INT8 量化 (75%体积缩减, <1%精度损失)                          | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-008                                         |
| Web框架    | Flask 3.0 + CORS                                    | [requirements.txt](../requirements.txt)                                                                         |
| 前端可视化    | D3.js (知识图谱)                                        | [overview.md](architecture/overview.md) §5                                                                      |
| 测试框架     | pytest + pytest-cov + pytest-asyncio                | [testing-guide.md](development/testing-guide.md) §测试环境设置                                                        |
| RL策略     | Greedy / ε-Greedy / UCB / Thompson Sampling         | [rl-module.md](modules/rl-module.md) §策略对比                                                                      |
| 并发模型     | asyncio + ThreadPoolExecutor + multiprocessing.Pool | [sandbox.md](modules/sandbox.md) §并行环境, [optimization-catalog.md](optimization/optimization-catalog.md) OPT-006 |
| 连接池      | 自研 ConnectionPool (3234 ops/s)                      | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-005                                         |
| 环境池      | 自研 EnvironmentPool (90-95%初始化缩减)                    | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-002                                         |

---

## 2. 性能指标 SLA

### 2.1 核心延迟指标

| 指标                   | 目标值              | 来源文档(章节号)                                                                                            |
| -------------------- | ---------------- | ---------------------------------------------------------------------------------------------------- |
| Inner Loop 响应时间      | <1秒              | [overview.md](architecture/overview.md) §2.1, [inner-loop.md](modules/inner-loop.md) §性能指标           |
| Inner Loop 单步执行延迟    | <100ms           | [overview.md](architecture/overview.md) §2.1, [inner-loop.md](modules/inner-loop.md) §性能指标           |
| Inner Loop 日志记录延迟    | <10ms            | [overview.md](architecture/overview.md) §2.1                                                         |
| Inner Loop LLM 调用延迟  | <3秒 (实际1-3秒)     | [inner-loop.md](modules/inner-loop.md) §性能指标                                                         |
| Context RAM 访问延迟     | <10ms            | [overview.md](architecture/overview.md) §3.1.1, [memory-system.md](modules/memory-system.md) §访问延迟目标 |
| Vector DB 检索延迟       | <100ms           | [overview.md](architecture/overview.md) §3.1.2, [memory-system.md](modules/memory-system.md) §访问延迟目标 |
| Knowledge Graph 查询延迟 | <500ms           | [overview.md](architecture/overview.md) §3.1.3, [memory-system.md](modules/memory-system.md) §访问延迟目标 |
| Middle Loop 检索延迟     | <100ms           | [middle-loop.md](modules/middle-loop.md) §性能指标                                                       |
| Middle Loop 特征提取延迟   | <50ms            | [middle-loop.md](modules/middle-loop.md) §性能指标                                                       |
| Middle Loop 假设生成延迟   | <5秒 (实际2-5秒)     | [middle-loop.md](modules/middle-loop.md) §性能指标                                                       |
| Middle Loop 存储延迟     | <50ms            | [middle-loop.md](modules/middle-loop.md) §性能指标                                                       |
| Outer Loop 沙盒初始化     | <1秒              | [outer-loop.md](modules/outer-loop.md) §性能指标                                                         |
| Outer Loop RL 训练时间   | <10分钟 (实际5-10分钟) | [outer-loop.md](modules/outer-loop.md) §性能指标                                                         |
| Outer Loop 技能生成时间    | <5秒 (实际2-5秒)     | [outer-loop.md](modules/outer-loop.md) §性能指标                                                         |
| Outer Loop 安全检查时间    | <100ms           | [outer-loop.md](modules/outer-loop.md) §性能指标                                                         |
| Outer Loop 技能评估时间    | <1秒              | [outer-loop.md](modules/outer-loop.md) §性能指标                                                         |
| 沙盒状态转换延迟             | <10ms            | [sandbox.md](modules/sandbox.md) §性能指标                                                               |
| 沙盒奖励计算延迟             | <5ms             | [sandbox.md](modules/sandbox.md) §性能指标                                                               |
| 技能注册延迟               | <100ms           | [skill-library.md](modules/skill-library.md) §性能指标                                                   |
| 技能执行延迟               | <1秒              | [skill-library.md](modules/skill-library.md) §性能指标                                                   |
| 安全检查延迟               | <100ms           | [skill-library.md](modules/skill-library.md) §性能指标                                                   |
| KG 节点查询延迟            | <50ms            | [knowledge-graph.md](modules/knowledge-graph.md) §性能指标                                               |
| KG 关系查询延迟            | <100ms           | [knowledge-graph.md](modules/knowledge-graph.md) §性能指标                                               |
| KG 路径查找延迟            | <500ms           | [knowledge-graph.md](modules/knowledge-graph.md) §性能指标                                               |

### 2.2 吞吐量与资源指标

| 指标           | 目标值                  | 来源文档(章节号)                                                               |
| ------------ | -------------------- | ----------------------------------------------------------------------- |
| RL 训练收敛成功率   | >80% (实际75-90%)      | [rl-module.md](modules/rl-module.md) §性能指标                              |
| RL 平均奖励      | >0.8 (实际0.7-0.9)     | [rl-module.md](modules/rl-module.md) §性能指标                              |
| LLM 缓存命中后延迟  | <10ms (相同请求)         | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-001 |
| LLM 缓存命中后延迟  | <100ms (相似请求)        | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-001 |
| LLM API 调用缩减 | 60-80%               | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-001 |
| 环境池创建时间      | <10ms                | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-002 |
| 向量批量嵌入吞吐     | 30+ texts/s          | [performance-report.md](optimization/performance-report.md) §执行摘要       |
| DB 连接池吞吐     | 3234 ops/s           | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-005 |
| DB 连接池并发连接数  | 50+                  | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-005 |
| L1 缓存吞吐      | 50000+ ops/s         | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-007 |
| 分布式缓存吞吐      | 30000+ ops/s         | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-007 |
| 内存占用优化       | 500MB → 300MB (40%↓) | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-004 |
| INT8 量化模型体积  | ~80MB → ~20MB (75%↓) | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-008 |
| 技能注册阈值       | ≥0.7 (ACCEPTABLE及以上) | [outer-loop.md](modules/outer-loop.md) §技能评估标准                          |
| 测试覆盖率目标      | ≥80% (核心≥90%)        | [testing-guide.md](development/testing-guide.md) §覆盖率目标                 |

---

## 3. 优化建议 (已实施 + 待增强)

| 编号        | 优化方向          | 当前状态  | 已有效果                             | 来源文档(章节号)                                                               |
| --------- | ------------- | ----- | -------------------------------- | ----------------------------------------------------------------------- |
| OPT-001   | LLM 两级缓存      | ✅ 已完成 | 相同请求99%↓, API调用60-80%↓           | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-001 |
| OPT-002   | 环境池复用         | ✅ 已完成 | 初始化90-95%↓                       | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-002 |
| OPT-003   | 向量批量处理        | ✅ 已完成 | 批量嵌入80%↓, 检索70%↓                 | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-003 |
| OPT-004   | 内存优化          | ✅ 已完成 | 内存40%↓, GC 50%↓                  | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-004 |
| OPT-005   | DB连接池         | ✅ 已完成 | 连接创建99.96%↓, 吞吐3234 ops/s        | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-005 |
| OPT-006   | 并行处理          | ✅ 已完成 | 任务提交0.05ms                       | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-006 |
| OPT-007   | 分布式缓存         | ✅ 已完成 | L1 50000+ ops/s, 分布式30000+ ops/s | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-007 |
| OPT-008   | 模型量化          | ✅ 已完成 | 体积75%↓, 内存73%↓, 精度<1%损失          | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-008 |
| **待增强-1** | 熔断/限流         | ❌ 未实施 | -                                | [configuration.md](guides/configuration.md) 无熔断配置项                      |
| **待增强-2** | 统一认证/鉴权       | ❌ 未实施 | -                                | [configuration.md](guides/configuration.md) 仅API Key, 无OAuth/JWT        |
| **待增强-3** | Prometheus 监控 | ❌ 未实施 | -                                | [performance-report.md](optimization/performance-report.md) 无metrics导出  |
| **待增强-4** | 配置中心          | ❌ 未实施 | -                                | [configuration.md](guides/configuration.md) 仅.env静态文件                   |
| **待增强-5** | 分布式追踪         | ❌ 未实施 | -                                | 全文档无OpenTelemetry/Jaeger提及                                              |

---

## 4. 编码规范 (Top 5 必须遵守)

| 编号  | 规范                                                                                                                                                                              | 来源文档(章节号)                                                                                                                    |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 1   | **所有数据结构必须继承 Pydantic BaseModel** — State/Action/ExecutionLog/Hypothesis/Skill 等核心类型均使用 Pydantic V2 定义，禁止裸 dict 传递                                                              | [inner-loop.md](modules/inner-loop.md) §参数定义, [api-reference.md](development/api-reference.md) §核心API                        |
| 2   | **技能注册必须提供 Schema** — 每个技能必须定义 name/description/parameters/returns 的完整 Schema，注册前必须通过安全检查                                                                                       | [skill-library.md](modules/skill-library.md) §安全机制, [extension-guide.md](development/extension-guide.md) §添加新技能              |
| 3   | **禁止在 Self-Writer 生成代码中使用危险模式** — `__import__`, `eval()`, `exec()`, `open()`, `os.`, `subprocess.` 等一律禁止，仅允许白名单模块                                                               | [skill-library.md](modules/skill-library.md) §禁止的操作, [outer-loop.md](modules/outer-loop.md) §安全机制                            |
| 4   | **错误必须分类归因** — 错误类型必须映射到8种标准分类 (timeout/parameter_error/not_found/permission_error/network_error/resource_error/state_error/execution_error)，严重性分为4级 (critical/high/medium/low) | [middle-loop.md](modules/middle-loop.md) §错误类型分类, [overview.md](architecture/overview.md) §2.2                               |
| 5   | **性能指标不可退化** — 任何改动不得使上述 §2 的 SLA 指标退化；测试覆盖率不得低于80%                                                                                                                             | [testing-guide.md](development/testing-guide.md) §覆盖率目标, [performance-report.md](optimization/performance-report.md) §优化效果验证 |

---

## 5. 适配性改造点

当 PROME 需求与 OpenClaw 默认设计冲突时，以下为必须标记的适配性改造点：

| 编号       | 冲突点       | PROME 要求                       | OpenClaw 默认             | 适配方案                                                 |
| -------- | --------- | ------------------------------ | ----------------------- | ---------------------------------------------------- |
| ADAPT-01 | **语言栈**   | Python 3.9+ (Pydantic V2)      | Node.js 24 + TypeScript | Prome-Claw 必须用 Python 重写，不采用 OpenClaw 的 Node.js 运行时  |
| ADAPT-02 | **编排模型**  | 三环进化 (Inner/Middle/Outer)      | Gateway 单体 + Channel 路由 | Prome-Claw 的 Engine 必须映射为三环编排器，而非 OpenClaw 的 Gateway |
| ADAPT-03 | **记忆架构**  | 三层记忆 (RAM/Vector/Graph)        | 无内置记忆层                  | Prome-Claw 需自建 MemoryManager，OpenClaw 无此概念           |
| ADAPT-04 | **技能系统**  | Self-Writer + Evaluator + 安全沙盒 | 静态 Skill 注册             | Prome-Claw 的技能必须支持运行时自动生成+评估+安全检查                    |
| ADAPT-05 | **RL 训练** | 沙盒 + 强化学习 + 假设验证               | 无 RL 模块                 | Prome-Claw 必须内置 RL 训练闭环，OpenClaw 无此能力                |
| ADAPT-06 | **监控体系**  | 需要 Prometheus + 分布式追踪          | 无内置可观测性                 | Prome-Claw 需新增 IMetrics 接口导出 Prometheus 指标           |
| ADAPT-07 | **认证鉴权**  | 需统一认证 (OAuth/JWT)              | DM Pairing 简单策略         | Prome-Claw 需适配企业级认证，而非 OpenClaw 的 pairing code       |
| ADAPT-08 | **配置管理**  | 需配置中心 (动态热加载)                  | .env 静态文件               | Prome-Claw 需支持远程配置中心 + 热加载                           |

---

## 6. 架构核心要素汇总

| 要素  | PROME 现状                                                         | 来源文档(章节号)                                                                                                  |
| --- | ---------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| 控制层 | ThreeLoopOrchestrator (状态机+事件驱动)                                 | [overview.md](architecture/overview.md) §1.2, [three-loop-system.md](architecture/three-loop-system.md) §5 |
| 记忆层 | ContextRAM + JSONVectorDB/ChromaVectorDB + KnowledgeGraph(Neo4j) | [overview.md](architecture/overview.md) §3.1, [memory-system.md](modules/memory-system.md) §系统架构           |
| 技能层 | SkillRegistryImpl + SelfWriter + SkillEvaluator                  | [overview.md](architecture/overview.md) §3.2, [skill-library.md](modules/skill-library.md) §系统架构           |
| 环境层 | SimulationEnvironment + Simulator + PhysicsEngine                | [overview.md](architecture/overview.md) §3.3, [sandbox.md](modules/sandbox.md) §系统架构                       |
| 集成层 | LLMProvider + LLMCache + EnvironmentPool                         | [overview.md](architecture/overview.md) §1.2                                                               |
| RL层 | ActionStrategy(4种) + HypothesisLearner + RLAgent                 | [rl-module.md](modules/rl-module.md) §系统架构                                                                 |
| 编排层 | AsyncOrchestrator + ResourcePool + PerformanceMonitor            | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-006                                    |
| 数据层 | ConnectionPool(Neo4j/ChromaDB) + DistributedCache                | [optimization-catalog.md](optimization/optimization-catalog.md) OPT-005/007                                |
