# PROME OAR架构修复执行方案

> 生成日期：2026-04-19
> 方案版本：v1.0
> 状态：待审批

---

## 一、方案概述

### 1.1 方案名称

**OAR统一数据流迁移计划**（Observation-Action-Reaction Unified Dataflow Migration Plan）

### 1.2 修复目标

| 目标维度 | 当前状态 | 修复后目标 | 量化指标 |
|---------|---------|-----------|---------|
| 数据流通 | 三脑与三环数据隔离 | 统一OAR数据流 | 数据互通率100% |
| 学习循环 | Middle/Outer Loop仅模拟环境触发 | 消费真实三脑数据 | 中环假设生成率+50% |
| 知识蒸馏 | L0→L3管线悬空无触发 | 自动触发并产出知识 | 新技能生成率+30% |
| 记忆分层 | 三层存储相同数据副本 | 分层存储不同类型知识 | 存储冗余度降低60% |
| 任务成功率 | 基线水平 | 技能库扩容后提升 | 任务成功率+20-30% |

### 1.3 核心结论

| 判定项 | 结论 |
|-------|------|
| 是否需要完全重做 | **否** |
| 缺陷性质 | 管道断裂+实现缺失，非概念错误 |
| 修复策略 | 渐进式OAR统一数据流迁移 |
| 预估工期 | 净75人日，含缓冲约98人日（约4.5个月） |
| 并行资源需求 | 2-3人并行可压缩至2-2.5个月日历时间 |
| 风险等级 | **中**（关键风险在P0数据定义和P5蒸馏管线） |

---

## 二、架构现状诊断

### 2.1 模块全景地图

| 层次 | 核心模块 | 代码位置 | 成熟度 |
|------|----------|----------|-------|
| L1 感知层 | PerceptionPipeline | `src/prome/perception/` | ✅ 可用 |
| L2 世界状态层 | WorldStateGraph / SQLiteStore | `src/prome/world_state/` | ✅ 可用 |
| L3 三脑层 | Archivist → Planner → Actor | `src/prome/brains/` | ⚠️ 部分可用 |
| L4 三环层 | Inner/Middle/Outer/Orchestrator | `src/prome/loops/` | ⚠️ 概念实现 |
| L5 记忆层 | ContextRAM / VectorDB / GraphDB | `src/prome/memory/` | ⚠️ 骨架实现 |
| L6 技能层 | Registry / SelfWriter / Evaluator | `src/prome/skills/` | ✅ 可用 |
| L7 沙盒RL层 | SimulationEnvironment / RL | `src/prome/sandbox/` + `src/prome/rl/` | ⚠️ 概念实现 |
| L8 LLM层 | LLMProvider / Cache / RateLimiter | `src/prome/llm/` | ✅ 可用 |
| L9 蒸馏层 | DistillationEngine (L0→L1→L2→L3) | `src/prome/distillation/` | ❌ 定义存在，未连通 |
| L10 元控层 | MetaController | `src/prome/meta/` | ✅ 可用 |

### 2.2 核心架构断裂点

| 断裂点 | 严重度 | 描述 | 影响范围 |
|--------|-------|------|---------|
| D1 | 🔴 高 | 三脑与三环数据格式不兼容 | 学习循环无法消费真实经验 |
| D2 | 🔴 高 | 蒸馏管线无触发源 | L0→L3知识提炼无法启动 |
| D3 | 🟡 中 | 三层记忆数据复制 | 存储冗余，无知识分层 |
| D4 | 🟡 中 | Inner Loop使用模拟环境 | 学习不反映真实世界经验 |
| D5 | 🟢 低 | 事件总线使用率低 | 模块耦合度高 |

### 2.3 两套架构的本体论矛盾

| 维度 | 三脑架构 | 三环架构 | 矛盾点 |
|------|---------|---------|-------|
| 世界模型 | 状态图遍历（state_id → ActionEdge → next_state） | 假设验证学习（失败 → 归因 → 假设 → 验证 → 技能） | 对"世界如何运作"的假设不同 |
| 时间尺度 | 帧级（10Hz） | 循环级（秒/分/小时） | 决策频率不匹配 |
| 数据格式 | ActionResult（success, message, state_id） | ExecutionLog（pre_state, expected, actual, error_delta） | 语义重叠但结构不同 |
| 学习目标 | 探索更多ActionEdge | 发现新因果规律并编码为技能 | 目标函数不同 |

---

## 三、OAR统一数据流方案

### 3.1 核心设计理念

将两套数据流统一为一套 **Observation → Action → Reaction → Knowledge** 管道：

```
┌─────────────────────────────────────────────────────────────────┐
│                    OAR统一数据流架构                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Perception ──→ Observation ──→ WorldStateGraph                 │
│                                      │                          │
│                                      ▼                          │
│                              Planner.select()                    │
│                                      │                          │
│                                      ▼                          │
│                                Action                            │
│                                      │                          │
│                                      ▼                          │
│                              Actor.execute()                     │
│                                      │                          │
│                                      ▼                          │
│                              Reaction                            │
│                            ┌───────┴───────┐                    │
│                            ▼               ▼                    │
│                      MemorySystem     MiddleLoop                 │
│                            │               │                    │
│                            ▼               ▼                    │
│                      Knowledge ←── OuterLoop                     │
│                            │                                    │
│                            ▼                                    │
│                      Distillation (L0→L1→L2→L3)                 │
│                            │                                    │
│                            ▼                                    │
│                      SkillRegistry                              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 OAR数据结构定义

```python
@dataclass
class Observation:
    """统一的感知数据"""
    state_id: str                          # 状态唯一标识
    timestamp: float                       # 时间戳
    elements: List[Element]                # UI元素列表
    raw_frame: Optional[np.ndarray]        # 原始帧（可选，用于调试）
    context: Dict[str, Any]                # 上下文信息（环境标签、任务目标等）
    explored_ratio: float = 0.0            # 探索比例


@dataclass
class UnifiedAction:
    """统一的动作数据"""
    action_id: str                         # 动作唯一标识
    skill_name: str                        # 技能名称
    parameters: Dict[str, Any]             # 动作参数
    from_state_id: str                     # 起始状态ID
    expected_outcome: Dict[str, Any]       # 预期结果（从ActionEdge历史统计推导）
    reasoning: Optional[str] = None        # 推理过程（LLM生成，可选）


@dataclass
class Reaction:
    """统一的反应数据（替代ActionResult和ExecutionLog）"""
    reaction_id: str                       # 反应唯一标识
    action_id: str                         # 关联的动作ID
    success: bool                          # 是否成功
    actual_observation: Observation        # 执行后的实际观测
    error_type: Optional[str] = None       # 错误类型（timeout/parameter_error等）
    error_message: Optional[str] = None    # 错误详情
    duration_ms: float = 0.0              # 执行耗时（毫秒）
    reward: float = 0.0                    # 奖励值
    knowledge_hints: List[str] = field(default_factory=list)  # 潜在知识线索


@dataclass
class Knowledge:
    """统一的知识数据"""
    knowledge_id: str                      # 知识唯一标识
    source_reaction_ids: List[str]         # 来源反应ID列表
    knowledge_type: Literal["experience", "causal", "skill"]  # 知识类型
    content: Dict[str, Any]                # 知识内容
    confidence: float = 0.0                # 置信度（0-1）
    applicable_states: List[str] = field(default_factory=list)  # 适用状态列表
    created_at: float = 0.0               # 创建时间
    version: str = "v1"                    # 知识版本
```

### 3.3 数据转换映射表

| 原数据格式 | 三脑路径 | 三环路径 | OAR统一格式 |
|-----------|---------|---------|------------|
| 感知数据 | FrameResult | State | Observation |
| 动作数据 | ActionEdge.action | Action.skill_name | UnifiedAction |
| 执行结果 | ActionResult | ExecutionLog | Reaction |
| 知识数据 | StateNode.explored_ratio | Hypothesis | Knowledge |

---

## 四、阶段执行计划

### 4.1 阶段规划总览

| 阶段 | 名称 | 工作内容 | 人日 | 依赖 | 验收标准 |
|------|------|---------|------|------|---------|
| P0-pre | 预研验证 | 用现有数据模拟OAR格式转换，验证语义兼容性 | 3 | 无 | 输出转换兼容报告 |
| P0 | 数据结构定义 | 定义OAR数据结构+接口契约 | 5 | P0-pre | 评审通过，代码合并 |
| P1 | 三脑输出适配 | Archivist输出Reaction格式，保留旧格式兼容 | 6 | P0 | 三脑可输出Reaction |
| P2 | 三环输入适配 | MiddleLoop消费Reaction格式 | 5 | P0 | MiddleLoop可处理Reaction |
| P3 | 事件总线骨架 | 定义OAR事件类型，注册核心订阅者 | 6 | P0 | 事件延迟<50ms |
| P4a | 短期记忆迁移 | ContextRAM存原始Reaction | 4 | P1+P3 | 可存储和检索Reaction |
| P4b | 知识分层 | VectorDB存经验，GraphDB存因果 | 8 | P4a | 三层存储不同类型知识 |
| P5a | 蒸馏L0→L1 | 实现L0→L1触发逻辑和LLM提炼 | 5 | P4b | 可产出房间知识 |
| P5b | 蒸馏L1→L2 | 实现L1→L2会话汇总 | 5 | P5a | 可产出会话知识 |
| P5c | 蒸馏L2→L3 | 实现L2→L3跨会话关联 | 8 | P5b | 可产出跨会话原则 |
| P6 | 真实数据导入 | 录制工具+转换工具开发 | 10 | P0 | 真实数据可导入InnerLoop |
| P7 | 集成测试 | 全链路测试+性能测试 | 12 | P5c+P6 | 全链路跑通 |
| P8 | 性能回归 | 性能对比测试 | 5 | P7 | 性能降级<20% |

### 4.2 关键路径分析

```
关键路径（★标记）：

★P0-pre(3) → ★P0(5) → ★P1(6) → ★P4a(4) → ★P4b(8) → ★P5a(5) → ★P5b(5) → ★P5c(8) → ★P7(12) → ★P8(5)
                            ↓
                            → P2(5) → P3(6) ──────────────────────→ P5a
                                    
              P6(10，独立进行)

关键路径长度：3+5+6+4+8+5+5+8+12+5 = 61人日
非关键路径：P2(5)+P3(6)=11人日（与P1+P4a并行）
           P6(10)（独立进行）

净工期：61 + 11×0.3 + 10×0.5 ≈ 75人日
含30%缓冲：75 × 1.3 ≈ 98人日（约4.5个月）

2-3人并行时日历时间：约2-2.5个月
```

### 4.3 并行可行性矩阵

| 阶段组合 | 是否可并行 | 并行条件 | 风险 |
|---------|-----------|---------|------|
| P1 + P2 | ✅ 是 | P0接口契约已定义且冻结 | 低（契约变更会导致返工） |
| P6 + 其他 | ✅ 是 | P0数据结构已定义 | 无 |
| P3 + P4a | ⚠️ 部分 | P0事件类型已定义 | 中（事件格式变更影响P4a） |
| P5a + P5b | ❌ 否 | P5b依赖P5a输出 | 无 |
| P4a + P4b | ❌ 否 | P4b依赖P4a存储结构 | 无 |

---

## 五、风险管理与缓解策略

### 5.1 风险矩阵

| 风险ID | 风险描述 | 概率 | 影响 | 风险等级 | 缓解策略 |
|--------|---------|------|------|---------|---------|
| R1 | P0数据结构定义延期（意见不统一） | 40% | 高 | 🔴 高 | P0-pre先行验证，减少争议 |
| R2 | Reaction的expected_outcome无法从ActionEdge推导 | 20% | 高 | 🟡 中 | P0-pre实验验证，准备备选方案 |
| R3 | 事件总线延迟>50ms | 30% | 中 | 🟡 中 | 保留直接调用fallback |
| R4 | L0→L1的LLM提炼质量低 | 35% | 中 | 🟡 中 | 准备多套Prompt，可切换模型 |
| R5 | 记忆分层重构导致数据丢失 | 15% | 高 | 🟡 中 | 数据迁移前完整备份 |
| R6 | 修复期间现有功能退化 | 25% | 高 | 🟡 中 | 每个阶段保留兼容层，可随时回滚 |

### 5.2 回滚策略

| 阶段 | 回滚触发条件 | 回滚动作 | 预计回滚时间 |
|------|------------|---------|------------|
| P0 | 数据结构评审未通过 | 使用现有数据格式继续 | 0人日 |
| P1 | Archivist输出不兼容 | 恢复旧输出格式 | 1人日 |
| P2 | MiddleLoop无法处理Reaction | 使用旧ExecutionLog格式 | 1人日 |
| P3 | 事件总线延迟超标 | 切换为直接调用 | 2人日 |
| P4a/b | 记忆分层数据不一致 | 恢复三层复制模式 | 2人日 |
| P5 | 蒸馏产出质量不达标 | 暂停蒸馏，人工提炼 | 0人日 |

---

## 六、国产硬件适配评估

### 6.1 组件适配状态

| 组件 | 当前依赖 | 国产化状态 | 替代方案 | 迁移成本 |
|------|---------|-----------|---------|---------|
| LLM推理 | OpenAI/智谱/火山 | ✅ 已适配 | 智谱GLM、通义千问 | 低 |
| Embedding | SentenceTransformers | ⚠️ 需替换 | BGE-m3（智源） | 中 |
| 向量数据库 | ChromaDB | ✅ 可用 | Milvus（国产开源） | 中 |
| 图数据库 | Neo4j | ❌ 商业 | NebulaGraph/UGE | 高 |
| YOLO检测 | Ultralytics | ✅ 可用 | RT-DETR（百度） | 低 |
| OCR | PaddleOCR | ✅ 百度出品 | 无需替换 | 无 |

### 6.2 算力匹配度

| 算力需求 | 国产卡能力 | 匹配度 |
|---------|-----------|-------|
| LLM文本推理（GLM-4级别） | 昇腾910B可跑70B | ✅ 充足 |
| LLM视觉推理（GLM-4V级别） | 昇腾910B可跑视觉模型 | ✅ 充足 |
| Embedding推理 | CPU可跑，NPU加速更好 | ✅ 充足 |
| YOLO推理（yolov8n） | 任何GPU/CPU均可 | ✅ 充足 |
| OCR推理（PaddleOCR） | CPU可跑 | ✅ 充足 |

---

## 七、算法可行性评估

| 功能需求 | 算法方案 | 可行性 | 依赖条件 |
|---------|---------|-------|---------|
| expected_outcome推导 | ActionEdge的avg_reward统计 | ✅ 高 | 需要足够历史数据 |
| 蒸馏触发条件 | 状态计数+会话回调 | ✅ 高 | 需要实现计数器 |
| L0→L1知识提炼 | LLM Prompt工程 | ✅ 高 | 需要Prompt调优 |
| L1→L2会话汇总 | 文本摘要算法 | ⚠️ 中 | 需要中文摘要模型 |
| L2→L3跨会话关联 | 规则匹配+LLM | ⚠️ 中 | 需要定义关联规则 |
| 知识分层存储 | NLP因果抽取 | ❌ 低 | 国产模型质量不足 |

**结论**：算法可以在蒸馏管线和知识分层中发挥作用，但**架构改造是前提**，算法优化是锦上添花。优先完成架构改造，再逐步引入算法优化。

---

## 八、验收标准总览

### 8.1 阶段性验收

| 阶段 | 验收方式 | 通过标准 |
|------|---------|---------|
| P0-pre | 代码审查+手动测试 | 模拟转换成功率>90% |
| P0 | 团队评审 | 所有模块负责人签字确认 |
| P1 | 单元测试 | Reaction输出覆盖率100% |
| P2 | 单元测试 | MiddleLoop处理Reaction成功率100% |
| P3 | 性能测试 | 事件发布-订阅延迟<50ms |
| P4a | 集成测试 | Reaction存储和检索正确 |
| P4b | 集成测试 | 三层存储内容差异化验证 |
| P5a | 端到端测试 | L0→L1产出至少1条房间知识 |
| P5b | 端到端测试 | L1→L2产出至少1条会话知识 |
| P5c | 端到端测试 | L2→L3产出至少1条跨会话原则 |
| P6 | 功能测试 | 真实数据导入后InnerLoop可运行 |
| P7 | 全链路测试 | 所有阶段串联跑通 |
| P8 | 性能对比测试 | 性能降级<20% |

### 8.2 最终验收

| 指标 | 基线 | 目标 | 验收方式 |
|------|------|------|---------|
| 任务成功率 | 基线值 | +20-30% | 标准测试集 |
| 中环假设生成率 | 0（无真实数据） | >5条/小时 | 日志统计 |
| 外环技能注册率 | 0（无真实数据） | >1条/天 | 技能库统计 |
| 记忆存储冗余度 | 3x（完全复制） | <1.2x | 存储分析 |
| 系统响应延迟 | 基线值 | <基线+20% | 性能测试 |

---

## 九、附录

### 9.1 DCALL探讨记录

- **第一轮DCALL**：PROME架构缺陷的可修复性深度剖析
- **第二轮DCALL**：OAR计划方案深度评估
- **最终裁决**：可调和可弥补，不需要完全重做

### 9.2 关键决策记录

| 决策ID | 决策内容 | 决策依据 | 决策日期 |
|--------|---------|---------|---------|
| D-001 | 采用OAR统一数据流方案 | 数据结构先行，并行度高 | 2026-04-19 |
| D-002 | 分阶段交付蒸馏管线（P5a/b/c） | 降低风险，独立验收 | 2026-04-19 |
| D-003 | 保留旧格式兼容层 | 支持随时回滚 | 2026-04-19 |
| D-004 | 性能降级阈值设为20% | 平衡功能与性能 | 2026-04-19 |

### 9.3 文档版本历史

| 版本 | 日期 | 变更内容 | 作者 |
|------|------|---------|------|
| v1.0 | 2026-04-19 | 初始版本，基于两轮DCALL探讨输出 | AI Assistant |
