# EXP_002_PROME 真实任务执行验证实验规范

> **文档类型**: Experiment Specification（实验规范）
> **实验编号**: EXP-002
> **创建时间**: 2026-04-16
> **制定依据**: `docs/IMPLEMENTED_FEATURES.md` v1.4
> **核心原则**: 全量状态采集，宁多勿缺，严格映射三大系统功能模块

---

## 一、实验架构映射

### 1.1 三大系统功能映射

基于 `IMPLEMENTED_FEATURES.md`，PROME 包含**三大系统**：

```
┌─────────────────────────────────────────────────────────┐
│              PROME 已实现功能架构图                      │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────────────┐      ┌──────────────────────┐ │
│  │   学习系统 ✅         │      │   执行系统 ✅         │ │
│  │  37+ 功能             │      │  36 功能             │ │
│  │  - 三层循环          │      │  - 三脑架构         │ │
│  │  - 知识蒸馏          │      │  - 统一感知         │ │
│  │  - 记忆管理          │      │  - 统一执行         │ │
│  │  - 强化学习          │      │  - 技能系统         │ │
│  │  - 浏览器学习        │      │  - 世界状态         │ │
│  │  - 能力指导（增强）  │      │  - 会谈决策（极简） │ │
│  │  - 验证机制（阶段 0） │      │                      │ │
│  │  - 询问功能（阶段 0） │      │                      │ │
│  └──────────────────────┘      └──────────────────────┘ │
│                                                         │
│  ┌───────────────────────────────────────────────────┐ │
│  │              支撑系统 ✅                           │ │
│  │  81+ 功能                                          │ │
│  │  - 统一架构 (6 个 Unified 模块)                    │ │
│  │  - LLM 系统                                         │ │
│  │  - 核心基础设施                                   │ │
│  │  - Agent 应用 (GUI/CLI)                            │ │
│  │  - 管理后台                                       │ │
│  └───────────────────────────────────────────────────┘ │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 1.2 状态采集目标

**EXP-002 必须采集的状态**：
1. ✅ **执行系统**：160+ 功能中每个功能的运行状态
2. ✅ **学习系统**：37+ 功能中每个功能的工作状态
3. ✅ **支撑系统**：81+ 功能中每个功能的协作状态
4. ✅ **跨系统协作**：三大系统间的数据流动和交互日志

---

## 二、执行系统状态采集

### 2.1 三脑架构（`src/prome/brains/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **Actor** (`actor.py`) | - 当前执行的 action<br>- pyautogui 命令序列<br>- 鼠标位置轨迹<br>- 键盘输入内容<br>- 执行结果（成功/失败）<br>- 重试次数<br>- 执行耗时 | - ExecutionLog.action<br>- 实时截图（执行前后）<br>- pyautogui 日志<br>- Actor 内部状态 | `execution_logs/actor_step_{index}.json`<br>`screenshots/actor_step_{index}_before.png`<br>`screenshots/actor_step_{index}_after.png` |
| **Planner** (`planner.py`) | - 任务分析结果<br>- 可用动作列表<br>- UCB 分数计算<br>- 动作选择决策<br>- 选择理由<br>- 能力评估结果<br>- 学习触发决策 | - ExecutionLog.decision_chain<br>- Planner 内部状态<br>- UCB 分数历史<br>- CapabilityAssessment | `execution_logs/planner_decision_{index}.json`<br>`collaboration_logs/planner_state_{index}.json` |
| **Archivist** (`archivist.py`) | - 事实提取内容<br>- L0 日志生成<br>- 日志完整性评分<br>- 缺失字段列表<br>- LLM 调用记录 | - ExecutionLog.archivist_recording<br>- Archivist 内部状态<br>- LLM 响应原文 | `execution_logs/archivist_record_{index}.json`<br>`llm_logs/archivist_call_{index}.json` |
| **CapabilityAssessor** (`capability_assessor.py`) | - 技能匹配度评分<br>- 历史成功率<br>- 知识覆盖度<br>- 综合评分<br>- 不确定性计算<br>- 数据充分性<br>- 能力边界检测<br>- 置信区间 | - CapabilityAssessment 对象<br>- 评估过程日志<br>- 记忆检索记录 | `capability_assessments/assessment_{index}.json`<br>`memory_logs/capability_retrieval_{index}.json` |
| **FailureTracker** (`failure_tracker.py`) | - 失败计数<br>- 失败序列<br>- 失败趋势分析<br>- 加速检测<br>- 学习触发建议 | - FailureTracker 状态<br>- 失败日志列表<br>- 趋势分析结果 | `failure_tracking/failure_log_{index}.json`<br>`failure_tracking/trend_analysis_{index}.json` |

**截图要求**：
- Actor 每次执行动作**前**截图
- Actor 每次执行动作**后**截图
- 状态变化时截图
- 失败时立即截图

### 2.2 统一感知系统（`src/prome/core/unified_perception.py`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **屏幕捕获** | - 截图区域<br>- 截图时间<br>- 分辨率<br>- 截图耗时 | - 截图元数据<br>- 性能日志 | `perception_logs/screen_capture_{index}.json` |
| **YOLO 检测** | - 检测到的元素列表<br>- 元素坐标<br>- 元素类别<br>- 置信度分数<br>- 检测耗时 | - YOLO 输出<br>- 检测结果可视化 | `perception_logs/yolo_detections_{index}.json`<br>`perception_images/yolo_viz_{index}.png` |
| **OCR 识别** | - 识别的文字列表<br>- 文字坐标<br>- 置信度<br>- 识别耗时<br>- PaddleOCR 日志 | - OCR 输出<br>- 文字位置可视化 | `perception_logs/ocr_results_{index}.json`<br>`perception_images/ocr_viz_{index}.png` |
| **LLM 视觉** | - LLM 分析结果<br>- 多模态响应<br>- token 消耗<br>- 响应时间 | - LLM 响应原文<br>- 视觉分析日志 | `perception_logs/llm_vision_{index}.json`<br>`llm_logs/vision_call_{index}.json` |
| **混合模式** | - YOLO+OCR+LLM 融合结果<br>- 元素合并逻辑<br>- 冲突解决 | - 融合结果<br>- 合并日志 | `perception_logs/hybrid_fusion_{index}.json` |

### 2.3 统一技能执行器（`src/prome/core/unified_executor.py`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **底层操作执行** | - 执行的 action_type<br>- action_params<br>- 执行结果<br>- 执行耗时 | - ExecutionLog.action<br>- Executor 日志 | `execution_logs/executor_action_{index}.json` |
| **高级技能执行** | - 技能名称<br>- 技能参数<br>- 执行结果<br>- 技能来源 | - SkillRegistry 调用记录<br>- 技能执行日志 | `execution_logs/skill_execution_{index}.json` |
| **重试机制** | - 重试次数<br>- 重试原因<br>- 每次重试结果<br>- 最终结果 | - Executor 重试日志<br>- 重试间隔记录 | `execution_logs/retry_log_{index}.json` |
| **同步/异步** | - 执行模式<br>- 异步等待时间<br>- 同步阻塞时间 | - Executor 模式日志 | `execution_logs/execution_mode_{index}.json` |

### 2.4 技能系统（`src/prome/skills/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **技能注册表** (`registry.py`) | - 已注册技能列表<br>- 技能元数据<br>- 注册时间<br>- 技能来源 | - SkillRegistry 状态<br>- 注册日志 | `skills/registered_skills.json`<br>`skills/registration_log.json` |
| **技能执行器** (`executor.py`) | - 技能调用记录<br>- 执行参数<br>- 执行结果 | - SkillExecutor 日志 | `skills/execution_log.json` |
| **技能自写** (`self_writer.py`) | - 生成的技能代码<br>- 代码长度<br>- 生成耗时<br>- LLM 调用记录 | - 生成的代码文件<br>- LLM 响应 | `skills/generated_skills/skill_{name}.py`<br>`llm_logs/skill_generation_{index}.json` |
| **技能评估** (`evaluator.py`) | - 评估结果<br>- 沙盒执行记录<br>- 安全性检查 | - Evaluator 报告<br>- 沙盒日志 | `skills/evaluation_reports/eval_{name}.json` |
| **Web 技能** (`web_skills.py`) | - 执行的 Web 技能<br>- 浏览器状态<br>- pyautogui 命令 | - Web 技能日志<br>- 浏览器截图 | `skills/web_skills_log.json`<br>`screenshots/browser_state_{index}.png` |

### 2.5 世界状态模块（`src/prome/world_state/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **图谱管理** (`graph_manager.py`) | - 状态节点数<br>- 动作边数<br>- UCB 分数更新<br>- SQLite 写入记录 | - GraphManager 状态<br>- 图谱快照<br>- SQLite 日志 | `world_state/graph_snapshots/graph_{timestamp}.json`<br>`world_state/sqlite_log.json` |
| **状态节点** (`state_node.py`) | - 创建的状态节点<br>- 节点特征<br>- 节点评分 | - 状态节点列表<br>- 节点元数据 | `world_state/state_nodes/nodes_{timestamp}.json` |
| **动作边** (`action_edge.py`) | - 创建的动作边<br>- 边权重<br>- UCB 分数<br>- 成功/失败计数 | - 动作边列表<br>- 边元数据 | `world_state/action_edges/edges_{timestamp}.json` |

---

## 三、学习系统状态采集

### 3.1 三层循环模块（`src/prome/loops/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **Inner Loop** (`inner.py`) | - 执行的步骤序列<br>- 每步决策链<br>- 每步执行链<br>- 每步验证链<br>- 步骤耗时<br>- 超时情况<br>- ReAct 模式状态 | - ExecutionLog 列表<br>- InnerLoop 内部状态<br>- 步骤时间戳 | `loops/inner_loop/execution_logs.json`<br>`loops/inner_loop/step_timeline.json` |
| **Middle Loop** (`middle.py`) | - 失败分析触发<br>- 分析的失败日志<br>- 生成的假设列表<br>- 假设存储记录<br>- 分析耗时 | - MiddleLoop 日志<br>- Hypothesis 对象列表<br>- 记忆存储记录 | `loops/middle_loop/analysis_log.json`<br>`loops/middle_loop/hypotheses.json` |
| **Enhanced Middle** (`enhanced_middle_loop.py`) | - 向量检索记录<br>- 相似错误检索<br>- 检索结果<br>- 检索耗时 | - EnhancedMiddle 日志<br>- 向量检索记录 | `loops/enhanced_middle/retrieval_log.json` |
| **Outer Loop** (`outer.py`) | - 假设验证触发<br>- 沙盒验证记录<br>- 技能生成记录<br>- 学习策略选择<br>- 策略效果追踪 | - OuterLoop 日志<br>- 技能生成记录<br>- 策略选择日志 | `loops/outer_loop/verification_log.json`<br>`loops/outer_loop/skill_generation.json`<br>`loops/outer_loop/strategy_selection.json` |
| **编排器** (`orchestrator.py`) | - 循环编排记录<br>- 循环次数<br>- 循环终止条件<br>- 事件发布记录<br>- 内部事件日志 | - Orchestrator 日志<br>- 循环计数<br>- EventBus 发布记录 | `loops/orchestrator/cycle_log.json`<br>`loops/orchestrator/internal_events.json` |
| **学习策略选择器** (`outer.py`) | - 选择的策略<br>- 选择理由<br>- 策略元数据 | - 策略选择日志 | `loops/outer_loop/selected_strategy.json` |

### 3.2 蒸馏系统（`src/prome/distillation/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **蒸馏引擎** (`engine.py`) | - 蒸馏触发事件<br>- 蒸馏流程协调<br>- 蒸馏级别<br>- 蒸馏耗时 | - DistillationEngine 日志<br>- EventBus 事件记录 | `distillation/engine_log.json`<br>`distillation/triggered_events.json` |
| **L0→L1 蒸馏** (`l0_to_l1.py`) | - 输入 ExecutionLog<br>- 提炼的经验教训<br>- 失败模式提取<br>- 最佳实践生成<br>- 蒸馏结果存储 | - L0→L1 蒸馏日志<br>- 生成的经验对象 | `distillation/l0_to_l1/distillation_log.json`<br>`distillation/l0_to_l1/generated_experiences.json` |
| **L1→L2 蒸馏** (`l1_to_l2.py`) | - 输入经验列表<br>- 提炼的模式<br>- 模式泛化程度<br>- 蒸馏结果存储 | - L1→L2 蒸馏日志<br>- 生成的模式对象 | `distillation/l1_to_l2/distillation_log.json`<br>`distillation/l1_to_l2/generated_patterns.json` |
| **L2→L3 蒸馏** (`l2_to_l3.py`) | - 输入模式列表<br>- 提炼的原则<br>- CausalEntity 构建<br>- 蒸馏结果存储 | - L2→L3 蒸馏日志<br>- 生成的原则对象 | `distillation/l2_to_l3/distillation_log.json`<br>`distillation/l2_to_l3/generated_principles.json` |

### 3.3 记忆系统（`src/prome/memory/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **统一记忆** (`unified_memory.py`) | - ExecutionLog 存储记录<br>- 假设存储记录<br>- 检索记录<br>- 检索结果<br>- 存储/检索耗时 | - MemorySystem 日志<br>- 存储记录<br>- 检索记录 | `memory/unified/storage_log.json`<br>`memory/unified/retrieval_log.json` |
| **记忆管理器** (`manager.py`) | - 记忆管理操作<br>- 记忆分类<br>- 记忆清理记录 | - MemoryManager 日志 | `memory/manager/operations_log.json` |
| **Context RAM** (`context_ram.py`) | - 短期记忆存储<br>- 短期记忆检索<br>- 容量管理<br>- 遗忘记录 | - ContextRAM 状态<br>- 短期记忆列表 | `memory/context_ram/short_term_memory.json` |
| **VectorDB** (`vector_db.py`) | - 向量存储记录<br>- 相似度检索<br>- 检索结果<br>- 检索耗时 | - VectorDB 日志<br>- 向量检索记录 | `memory/vector_db/storage_log.json`<br>`memory/vector_db/similarity_search.json` |
| **ChromaDB** (`chroma_vector_db.py`) | - Chroma 集合<br>- 向量嵌入<br>- 查询结果<br>- Chroma 日志 | - ChromaDB 日志<br>- 集合状态 | `memory/chromadb/collections.json`<br>`memory/chromadb/query_results.json` |
| **GraphDB** (`graph_db.py`) | - 图谱存储<br>- 关系查询<br>- 查询结果<br>- GraphDB 日志 | - GraphDB 日志<br>- 关系查询记录 | `memory/graphdb/relationships.json`<br>`memory/graphdb/query_results.json` |
| **因果链** (`causal_chain.py`) | - 因果实体<br>- 因果关系<br>- 因果路径查询<br>- 影响评估 | - CausalChain 日志<br>- 因果图 | `memory/causal_chain/causal_graph.json` |

### 3.4 强化学习模块（`src/prome/rl/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **RL 环境** (`environment.py`) | - 环境初始化<br>- 状态空间<br>- 动作空间<br>- 奖励函数 | - RL 环境日志<br>- 环境状态 | `rl/environment/init_log.json`<br>`rl/environment/states.json` |
| **动作策略** (`action_strategies.py`) | - Bandit 算法<br>- 策略梯度<br>- 策略更新记录 | - 策略日志<br>- 策略参数 | `rl/strategies/policy_log.json` |
| **假设学习器** (`hypothesis_learner.py`) | - 假设验证<br>- 假设更新<br>- 假设淘汰 | - 假设学习日志<br>- 假设状态 | `rl/hypothesis_learner/hypotheses.json` |

### 3.5 浏览器学习（`src/prome/browser/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **网页学习** (`learning.py`) | - 浏览器打开记录<br>- URL 导航记录<br>- 搜索结果<br>- 页面遍历记录<br>- OCR 提取内容<br>- LLM 解析结果<br>- 生成的技能代码 | - WebLearningTask 日志<br>- 浏览器截图<br>- 页面内容<br>- 生成技能 | `browser/learning_task_log.json`<br>`browser/screenshots/page_{index}.png`<br>`browser/extracted_content/content_{index}.json`<br>`browser/generated_skills/skill_{name}.py` |

### 3.6 能力指导系统（增强版）

已在**执行系统 - 三脑架构**中采集（CapabilityAssessor + FailureTracker）。

### 3.7 验证机制（阶段 0）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **预期结果数据类** (`expected_outcome.py`) | - ExpectedOutcome 对象<br>- 描述<br>- 验证类型<br>- 条件列表 | - ExecutionLog.expected_outcome<br>- 对象序列化 | `validation/expected_outcomes/outcome_{index}.json` |
| **验证类型推断** (`planner.py`) | - 推断的验证类型<br>- 推断规则<br>- 推断结果 | - Planner 推断日志 | `validation/inference_log.json` |
| **格式兼容层** (`inner.py`) | - 输入格式（字符串/字典/对象）<br>- 转换记录<br>- 兼容性处理 | - InnerLoop 格式转换日志 | `validation/format_conversion_log.json` |

### 3.8 询问功能（阶段 0）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **询问事件类型** (`event_bus.py`) | - INQUIRY_DETECTED 事件<br>- INQUIRY_PRIORITIZED 事件<br>- INQUIRY_PRESENTED 事件<br>- INQUIRY_ANSWERED 事件<br>- INQUIRY_EVALUATED 事件<br>- INQUIRY_INTEGRATED 事件<br>- 事件发布记录<br>- 事件订阅记录 | - EventBus 历史<br>- 事件数据 | `inquiry/events/event_history.json`<br>`inquiry/events/published_events.json` |
| **询问溯源字段** (`schemas.py`) | - inquiry_context<br>- guidance_source<br>- user_guidance<br>- guidance_confidence<br>- comparative_analysis | - ExecutionLog 询问字段<br>- 字段值 | `inquiry/execution_logs/inquiry_context_{index}.json` |
| **询问配置项** (`unified_config.py`) | - enable_inquiry<br>- inquiry_uncertainty_threshold<br>- inquiry_data_sufficiency_threshold<br>- inquiry_max_retries<br>- inquiry_cooldown_period | - 配置加载记录<br>- 配置值 | `inquiry/config/inquiry_config.json` |

---

## 四、支撑系统状态采集

### 4.1 统一架构模块（`src/prome/core/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **统一执行引擎** (`unified_engine.py`) | - 执行模式<br>- 迭代次数<br>- 执行结果<br>- 超时处理<br>- 错误处理 | - Engine 日志<br>- 执行记录 | `unified/engine_execution_log.json` |
| **统一配置** (`unified_config.py`) | - 配置加载<br>- 配置变更<br>- watch/unwatch 通知<br>- 配置持久化 | - Config 变更日志<br>- 配置快照 | `unified/config_change_log.json`<br>`unified/config_snapshots/config_{timestamp}.json` |
| **统一事件总线** (`event_bus.py`) | - 事件发布记录<br>- 事件订阅记录<br>- 事件处理记录<br>- 事件历史<br>- 事件脱敏<br>- 事件耗时 | - EventBus 历史<br>- 订阅者日志<br>- 处理记录 | `unified/event_bus/event_history.json`<br>`unified/event_bus/subscriber_log.json`<br>`unified/event_bus/sanitized_events.json` |

### 4.2 LLM 系统（`src/prome/llm/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **LLM 提供商** (`provider.py`) | - LLM 调用记录<br>- 调用模型<br>- 输入 prompt<br>- 输出响应<br>- token 消耗<br>- 响应时间<br>- 错误处理 | - LLMProvider 日志<br>- API 调用记录<br>- token 统计 | `llm/provider_calls/call_{index}.json`<br>`llm/token_usage.json` |
| **LLM 缓存** (`cache.py`) | - 缓存命中记录<br>- 缓存键<br>- 缓存值<br>- 缓存大小 | - Cache 日志<br>- 缓存状态 | `llm/cache/cache_log.json`<br>`llm/cache/cache_state.json` |
| **批处理** (`batch_processor.py`) | - 批量调用记录<br>- 批次大小<br>- 批处理耗时 | - BatchProcessor 日志 | `llm/batch/batch_log.json` |

### 4.3 核心基础设施（`src/prome/core/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **数据模型** (`schemas.py`) | - ExecutionLog 创建<br>- State 创建<br>- Action 创建<br>- Hypothesis 创建<br>- 序列化/反序列化 | - Schema 创建日志<br>- 序列化记录 | `core/schemas/creation_log.json` |
| **异常定义** (`exceptions.py`) | - 抛出的异常<br>- 异常类型<br>- 异常堆栈<br>- 异常处理 | - 异常日志<br>- 堆栈跟踪 | `core/exceptions/exception_log.json` |
| **日志系统** (`logger.py`) | - 日志记录<br>- 日志级别<br>- 日志文件<br>- 日志轮转 | - 日志文件<br>- 日志配置 | `core/logs/app_{timestamp}.log` |
| **性能监控** (`performance_monitor.py`) | - CPU 使用率<br>- 内存使用率<br>- GPU 使用率<br>- 性能指标 | - 性能监控日志<br>- 指标快照 | `core/performance/metrics_{timestamp}.json` |

### 4.4 Agent 应用模块（`src/prome/agent_app/`）

| 功能模块 | 采集状态 | 采集方式 | 日志文件 |
|---------|---------|---------|---------|
| **GUI 应用** | - 任务提交记录<br>- 执行控制操作<br>- 进度更新<br>- 用户交互 | - GUI 日志<br>- 任务提交记录 | `agent_app/gui/task_submission_log.json`<br>`agent_app/gui/control_operations.json` |
| **CLI 应用** | - 命令输入<br>- 命令执行<br>- 命令输出<br>- 交互式对话 | - CLI 日志<br>- 命令历史 | `agent_app/cli/command_history.json`<br>`agent_app/cli/command_output.json` |
| **工作流引擎** | - 工作流创建<br>- 步骤执行<br>- 进度更新<br>- 错误处理 | - WorkflowEngine 日志<br>- 工作流状态 | `agent_app/workflow/workflow_log.json` |

---

## 五、跨系统协作状态采集

### 5.1 执行系统 ↔ 学习系统

| 协作点 | 采集状态 | 采集方式 | 日志文件 |
|--------|---------|---------|---------|
| **InnerLoop 执行 → MemorySystem 存储** | - ExecutionLog 传递<br>- 存储成功/失败<br>- 存储耗时 | - MemorySystem 存储日志<br>- ExecutionLog 传递记录 | `cross_system/execution_to_memory/storage_log.json` |
| **InnerLoop 失败 → MiddleLoop 分析** | - 失败日志传递<br>- 分析触发<br>- 假设生成 | - MiddleLoop 触发日志<br>- 失败日志传递记录 | `cross_system/inner_to_middle/failure_handoff.json` |
| **MiddleLoop 假设 → OuterLoop 验证** | - 假设传递<br>- 验证触发<br>- 验证结果 | - OuterLoop 验证日志<br>- 假设传递记录 | `cross_system/middle_to_outer/hypothesis_handoff.json` |
| **OuterLoop 技能生成 → SkillRegistry 注册** | - 技能代码传递<br>- 注册成功/失败<br>- 技能元数据 | - SkillRegistry 注册日志<br>- 技能传递记录 | `cross_system/outer_to_skills/skill_registration.json` |
| **蒸馏触发 → EventBus 事件** | - 触发事件类型<br>- 事件发布<br>- 订阅者响应 | - EventBus 事件日志<br>- 蒸馏触发记录 | `cross_system/distillation_events/event_log.json` |

### 5.2 学习系统 ↔ 支撑系统

| 协作点 | 采集状态 | 采集方式 | 日志文件 |
|--------|---------|---------|---------|
| **MemorySystem → ChromaDB 存储** | - 向量嵌入<br>- 集合操作<br>- 存储结果 | - ChromaDB 存储日志<br>- 向量嵌入记录 | `cross_system/memory_to_chroma/storage_log.json` |
| **MemorySystem → GraphDB 存储** | - 关系存储<br>- 图谱操作<br>- 存储结果 | - GraphDB 存储日志<br>- 关系存储记录 | `cross_system/memory_to_graph/storage_log.json` |
| **LLMProvider → InnerLoop/MiddleLoop/OuterLoop** | - LLM 调用<br>- 响应传递<br>- token 消耗 | - LLMProvider 调用日志<br>- 响应传递记录 | `cross_system/llm_to_loops/call_log.json` |

### 5.3 执行系统 ↔ 支撑系统

| 协作点 | 采集状态 | 采集方式 | 日志文件 |
|--------|---------|---------|---------|
| **UnifiedEngine → EventBus 事件发布** | - 事件类型<br>- 事件数据<br>- 发布成功/失败 | - EventBus 发布日志<br>- 事件数据 | `cross_system/engine_to_eventbus/publish_log.json` |
| **UnifiedEngine → MemorySystem 存储** | - ExecutionLog 传递<br>- 存储结果 | - MemorySystem 存储日志 | `cross_system/engine_to_memory/storage_log.json` |
| **Actor → pyautogui 执行** | - pyautogui 命令<br>- 命令参数<br>- 执行结果<br>- 执行耗时 | - pyautogui 日志<br>- 命令执行记录 | `cross_system/actor_to_pyautogui/command_log.json` |

---

## 六、状态采集器实现

### 6.1 全量状态采集器架构

```python
class FullStateCollector:
    """全量状态采集器 - 覆盖三大系统 160+ 功能"""
    
    def __init__(self, task_id: str, output_dir: str):
        self.task_id = task_id
        self.output_dir = output_dir
        
        # 创建目录结构
        self.dir_structure = {
            # 执行系统
            'execution_logs': f"{output_dir}/execution_system/execution_logs",
            'screenshots': f"{output_dir}/execution_system/screenshots",
            'collaboration_logs': f"{output_dir}/execution_system/collaboration_logs",
            'capability_assessments': f"{output_dir}/execution_system/capability_assessments",
            'failure_tracking': f"{output_dir}/execution_system/failure_tracking",
            'perception_logs': f"{output_dir}/execution_system/perception_logs",
            'skills': f"{output_dir}/execution_system/skills",
            'world_state': f"{output_dir}/execution_system/world_state",
            
            # 学习系统
            'loops': f"{output_dir}/learning_system/loops",
            'distillation': f"{output_dir}/learning_system/distillation",
            'memory': f"{output_dir}/learning_system/memory",
            'rl': f"{output_dir}/learning_system/rl",
            'browser': f"{output_dir}/learning_system/browser",
            'validation': f"{output_dir}/learning_system/validation",
            'inquiry': f"{output_dir}/learning_system/inquiry",
            
            # 支撑系统
            'unified': f"{output_dir}/support_system/unified",
            'llm': f"{output_dir}/support_system/llm",
            'core': f"{output_dir}/support_system/core",
            'agent_app': f"{output_dir}/support_system/agent_app",
            
            # 跨系统协作
            'cross_system': f"{output_dir}/cross_system_collaboration",
            
            # 系统快照
            'snapshots': f"{output_dir}/system_snapshots",
        }
        
        # 创建所有目录
        for dir_path in self.dir_structure.values():
            os.makedirs(dir_path, exist_ok=True)
        
        # 采集的数据
        self.collected_data = defaultdict(list)
        
    def capture_execution_log(self, log: ExecutionLog, step_index: int, system: str):
        """采集 ExecutionLog，按系统分类"""
        log_dict = log.dict()
        log_dict["step_index"] = step_index
        log_dict["system"] = system
        log_dict["timestamp"] = datetime.now().isoformat()
        
        # 保存到对应系统的执行日志目录
        file_path = f"{self.dir_structure['execution_logs']}/{system}_step_{step_index:03d}.json"
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(log_dict, f, indent=2, ensure_ascii=False)
        
        self.collected_data['execution_logs'].append(log_dict)
        
    def capture_screenshot(self, timing: str, step_index: int, metadata: Dict, category: str = "general"):
        """截图并保存，按类别分类"""
        screenshot = pyautogui.screenshot()
        screenshot_id = f"step_{step_index:03d}_{timing}"
        
        # 保存截图
        screenshot_path = f"{self.dir_structure['screenshots']}/{category}_{screenshot_id}.png"
        screenshot.save(screenshot_path)
        
        # 保存元数据
        metadata["screenshot_id"] = screenshot_id
        metadata["screenshot_path"] = screenshot_path
        metadata["timing"] = timing
        metadata["step_index"] = step_index
        metadata["timestamp"] = datetime.now().isoformat()
        
        metadata_path = f"{self.dir_structure['screenshots']}/{category}_{screenshot_id}_metadata.json"
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        self.collected_data['screenshots'].append({
            "screenshot_id": screenshot_id,
            "path": screenshot_path,
            "metadata_path": metadata_path,
            "metadata": metadata,
        })
        
    def capture_collaboration_log(self, collab_log: Dict, step_index: int, systems_involved: List[str]):
        """采集三脑协作日志，记录涉及的系统"""
        collab_log["step_index"] = step_index
        collab_log["systems_involved"] = systems_involved
        collab_log["timestamp"] = datetime.now().isoformat()
        
        # 保存到协作日志目录
        file_path = f"{self.dir_structure['collaboration_logs']}/collab_step_{step_index:03d}.json"
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(collab_log, f, indent=2, ensure_ascii=False)
        
        self.collected_data['collaboration_logs'].append(collab_log)
        
    def capture_system_snapshot(self, snapshot: Dict, timing: str):
        """采集系统快照"""
        snapshot_id = f"snapshot_{timing}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        snapshot["snapshot_id"] = snapshot_id
        snapshot["timing"] = timing
        snapshot["timestamp"] = datetime.now().isoformat()
        
        # 保存到系统快照目录
        snapshot_path = f"{self.dir_structure['snapshots']}/{snapshot_id}.json"
        with open(snapshot_path, 'w', encoding='utf-8') as f:
            json.dump(snapshot, f, indent=2, ensure_ascii=False)
        
        self.collected_data['system_snapshots'].append(snapshot)
        
    def generate_summary_report(self):
        """生成汇总报告，按三大系统分类"""
        report = {
            "task_id": self.task_id,
            "summary": {
                "total_execution_logs": len(self.collected_data['execution_logs']),
                "total_screenshots": len(self.collected_data['screenshots']),
                "total_collaboration_logs": len(self.collected_data['collaboration_logs']),
                "total_system_snapshots": len(self.collected_data['system_snapshots']),
            },
            "by_system": {
                "execution_system": {
                    "execution_logs_count": len([log for log in self.collected_data['execution_logs'] if log.get('system') == 'execution']),
                    "screenshots_count": len([s for s in self.collected_data['screenshots'] if 'actor' in s['metadata'].get('category', '')]),
                },
                "learning_system": {
                    "loops_logs_count": len(self.collected_data.get('loops', [])),
                    "distillation_logs_count": len(self.collected_data.get('distillation', [])),
                    "memory_logs_count": len(self.collected_data.get('memory', [])),
                },
                "support_system": {
                    "unified_logs_count": len(self.collected_data.get('unified', [])),
                    "llm_logs_count": len(self.collected_data.get('llm', [])),
                    "core_logs_count": len(self.collected_data.get('core', [])),
                },
            },
            "collected_data_summary": {
                key: len(value) for key, value in self.collected_data.items()
            },
        }
        
        report_path = f"{self.output_dir}/summary_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        return report
```

---

## 七、实验执行流程

### 7.1 执行前准备

```python
# 1. 初始化采集器
collector = FullStateCollector(
    task_id=agent.current_task_id,
    output_dir=f"experiments/EXP_002/task_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
)

# 2. 采集执行前系统快照
pre_snapshot = capture_pre_execution_snapshot()
collector.capture_system_snapshot(pre_snapshot, "pre_execution")

# 3. 记录初始状态
initial_state = {
    "registered_skills": agent.skill_registry.skills,
    "memory_stats": agent.memory.get_statistics(),
    "event_bus_history": agent.event_bus.get_history(),
    "config_state": agent.config.to_dict(),
}
```

### 7.2 执行中采集

```python
# 4. 下达任务
await agent.submit_task(task_description)

# 5. 等待执行完成，同时采集全量状态
step_index = 0
while not agent.is_task_completed():
    await asyncio.sleep(0.5)
    
    # 检查新的 ExecutionLog
    new_logs = get_new_execution_logs(step_index)
    
    for log in new_logs:
        step_index += 1
        
        # 采集 ExecutionLog
        collector.capture_execution_log(log, step_index, system="execution")
        
        # 采集三脑协作日志
        collab_log = capture_collaboration_log_at_step(step_index)
        collector.capture_collaboration_log(collab_log, step_index, 
                                           systems_involved=["Actor", "Planner", "Archivist"])
        
        # 截图（执行后）
        screenshot_metadata = {
            "action": log.action.action_type if log.action else "none",
            "action_params": log.action.action_params if log.action else {},
            "mouse_position": pyautogui.position(),
            "window_title": get_active_window_title(),
            "category": "actor_execution",
        }
        collector.capture_screenshot(
            timing="after_action",
            step_index=step_index,
            metadata=screenshot_metadata,
            category="actor_execution"
        )
    
    # 检查 EventBus 事件
    new_events = get_new_events()
    for event in new_events:
        # 截图（状态变化）
        screenshot_metadata = {
            "event_type": event.type,
            "event_data": event.data,
            "category": "event_triggered",
        }
        collector.capture_screenshot(
            timing="state_change",
            step_index=step_index,
            metadata=screenshot_metadata,
            category="event_triggered"
        )
```

### 7.3 执行后采集

```python
# 6. 采集执行后系统快照
post_snapshot = capture_post_execution_snapshot()
collector.capture_system_snapshot(post_snapshot, "post_execution")

# 7. 生成汇总报告
report = collector.generate_summary_report()

# 8. 输出报告路径
print(f"实验完成！报告路径：{report_path}")
```

---

## 八、数据量预期

| 数据类型 | 单任务预期 | 存储占用 |
|---------|-----------|---------|
| ExecutionLog | 50-200 条 | 10-50 MB |
| 截图 | 100-500 张 | 500 MB - 2 GB |
| CollaborationLog | 50-200 条 | 10-50 MB |
| 系统快照 | 10-50 个 | 5-20 MB |
| LLM 调用日志 | 20-100 条 | 5-20 MB |
| EventBus 事件 | 100-500 条 | 20-100 MB |
| 记忆系统日志 | 50-200 条 | 10-50 MB |
| 蒸馏系统日志 | 10-50 条 | 5-20 MB |
| **总计** | | **1-5 GB** |

---

**实验规范制定完成，等待执行指令。**

> **制定者**: 架构团队
> **审核状态**: 待审核
> **最后更新**: 2026-04-16
