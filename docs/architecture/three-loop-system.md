# 三环进化系统详解

## 概述

本文档详细介绍 PROME 系统的三环进化机制，包括 Inner Loop（内环）、Middle Loop（中环）和 Outer Loop（外环）的工作原理、实现细节和交互关系。

## 1. 三环整体架构

### 1.1 环级职责划分

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          三环职责划分                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ────────── Inner Loop (内环) ──────────                                  │
│  │ 执行与感知 │ 感知 → 推理 → 决策 → 执行 → 反馈                          │
│                                                                             │
│      ──────────────── Middle Loop (中环) ────────────────────────────     │
│      │ 分析与假设 │ 差异分析 → 归因 → 经验提炼 → 假设生成                 │
│                                                                             │
│          ────────────────────── Outer Loop (外环) ────────────────────     │
│          │ 验证与进化 │ 沙盒验证 → 技能蒸馏 → 技能注册                     │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

**⚠️ 重要说明**：三环是逻辑流程顺序，不是时间分层。代码中没有"秒/分/天"的时间维度区分。
Inner Loop 负责执行动作和检测失败，Middle Loop 负责分析失败生成假设，Outer Loop 负责验证假设和注册技能。

### 1.2 环间交互关系

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          三环交互关系图                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│     Inner Loop                    Middle Loop                   Outer Loop   │
│  ┌───────────────┐            ┌───────────────┐           ┌────────────┐ │
│  │  执行任务     │───────────>│  分析失败     │───────────>│ 验证假设   │ │
│  │  收集反馈    │            │  提取经验     │           │ 生成技能   │ │
│  │              │<───────────│              │<───────────│            │ │
│  └───────────────┘            └───────────────┘           └────────────┘ │
│        │                            │                             │        │
│        │                            │                             │        │
│        ▼                            ▼                             ▼        │
│  ┌───────────────┐            ┌───────────────┐           ┌────────────┐ │
│  │ Context RAM   │            │  Vector DB    │           │  Sandbox   │ │
│  │  (短期记忆)   │            │  (经验存储)   │           │  (沙盒)    │ │
│  └───────────────┘            └───────────────┘           └────────────┘ │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Inner Loop（内环：执行层）

### 2.1 功能概述

Inner Loop 是系统的执行层，负责在真实或虚拟环境中完成具体任务，并收集反馈。

### 2.2 核心组件

| 组件 | 文件路径 | 功能描述 |
|------|----------|----------|
| ReAct Agent | `src/prome/loops/langchain_react_agent.py` | 基于 LangChain 的 ReAct 智能体 |
| Vector DB | `src/prome/memory/json_vector_db.py` | 本地 JSON 向量数据库 |
| Mock Actions | `src/prome/skills/primitives/mock_actions.py` | 模拟动作 API |
| Logger | `src/prome/core/logger.py` | 日志记录系统 |

### 2.3 工作流程

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          Inner Loop 工作流程                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌─────────────┐                                                          │
│   │  初始化状态  │◀──────────────────────────────────────────┐             │
│   └─────────────┘                                            │             │
│         │                                                   │             │
│         ▼                                                   │             │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    │             │
│   │  环境感知   │───>│  动态规划   │───>│  动作执行   │    │             │
│   │  Perception │    │   ReAct    │    │  Execution │    │             │
│   └─────────────┘    └─────────────┘    └─────────────┘    │             │
│         │                  │                  │             │             │
│         │                  │                  ▼             │             │
│         │                  │          ┌─────────────┐       │             │
│         │                  │          │  反馈收集   │       │             │
│         │                  │          │  Feedback  │       │             │
│         │                  │          └─────────────┘       │             │
│         │                  │                  │             │             │
│         │                  │                  ▼             │             │
│         │                  │          ┌─────────────┐       │             │
│         │                  │          │  日志记录   │       │             │
│         │                  │          │   Logging  │       │             │
│         │                  │          └─────────────┘       │             │
│         │                  │                  │             │             │
│         │                  │                  ▼             │             │
│         │                  │          ┌─────────────┐       │             │
│         │                  │          │  状态更新   │───────┘             │
│         │                  │          └─────────────┘                     │
│         │                  │                  │                           │
│         │                  │                  ▼                           │
│         │                  │          ┌─────────────┐                   │
│         └─────────────────│─────────>│  迭代判断   │                   │
│                            │          └─────────────┘                   │
│                            │                  │                           │
│                            │                  ▼                           │
│                            │          ┌─────────────┐                   │
│                            └──────────│  返回结果   │                   │
│                                       └─────────────┘                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.4 详细步骤说明

#### 步骤 1：环境感知 (Perception)

```python
def perceive(self, current_state: State) -> Dict[str, Any]:
    """
    感知当前环境状态
    
    1. 获取当前状态特征
    2. 从 Vector DB 检索相似经验
    3. 从 Context RAM 获取历史上下文
    """
    # 获取状态特征
    features = current_state.features
    
    # 检索相似经验
    similar_experiences = self.vector_db.retrieve_similar(
        current_state.raw_context,
        top_k=5
    )
    
    # 获取历史上下文
    context = self.context_ram.get_recent_logs(count=10)
    
    return {
        "features": features,
        "similar_experiences": similar_experiences,
        "context": context
    }
```

#### 步骤 2：动态规划 (ReAct)

```python
def react_plan(self, goal: str, context: Dict[str, Any]) -> Action:
    """
    ReAct 模式的动态规划
    
    1. 构建 ReAct Prompt
    2. 调用 LLM 获取思考和行动
    3. 解析返回的 JSON
    """
    # 构建 Prompt
    react_prompt = self._build_react_prompt(goal, context)
    
    # 调用 LLM
    llm_response = self.llm_client.generate(react_prompt)
    
    # 解析响应
    action = self._parse_react_response(llm_response)
    
    return action
```

#### 步骤 3：动作执行 (Execution)

```python
def execute(self, action: Action, current_state: State) -> ExecutionResult:
    """
    执行动作并收集反馈
    
    1. 动作前校验
    2. 调用技能 API
    3. 收集执行结果
    """
    # 动作前校验
    if not self._validate_action(action, current_state):
        return ExecutionResult(success=False, error="Action validation failed")
    
    # 执行动作
    result = self.skill_registry.execute(action)
    
    # 收集反馈
    feedback = self._collect_feedback(result, current_state)
    
    return feedback
```

#### 步骤 4：日志记录 (Logging)

```python
def log_execution(self, action: Action, result: ExecutionResult):
    """
    记录执行日志
    
    1. 创建结构化日志
    2. 存储到 Context RAM
    3. 索引到 Vector DB
    """
    # 创建日志
    log = ExecutionLog(
        action=action,
        expected_outcome=action.expected_outcome,
        actual_feedback=result.feedback,
        success=result.success,
        error_delta=result.error_delta if not result.success else None
    )
    
    # 存储到短期记忆
    self.context_ram.add_log(log)
    
    # 索引到向量数据库
    self.vector_db.index_log(log)
```

### 2.5 性能指标

| 指标 | 目标值 | 实际值 |
|------|--------|--------|
| 响应时间 | <1秒 | <1秒 |
| 单步执行延迟 | <100ms | <100ms |
| 日志记录延迟 | <10ms | <10ms |
| Vector DB 检索延迟 | <100ms | <100ms |

---

## 3. Middle Loop（中环：分钟级反思）

### 3.1 功能概述

Middle Loop 是系统的分析层，负责分析探索过程中的成败，更新知识库，产生新假设。它模拟了人类在行动后的反思和学习过程。

### 3.2 核心组件

| 组件 | 文件路径 | 功能描述 |
|------|----------|----------|
| Enhanced Middle Loop | `src/prome/loops/enhanced_middle_loop.py` | 增强版 Middle Loop |
| ChromaDB | `src/prome/memory/chroma_vector_db.py` | 生产级向量数据库 |
| Error Extractor | `src/prome/core/error_extractor.py` | 错误特征提取 |

### 3.3 工作流程

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          Middle Loop 工作流程                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                   │
│   │  获取失败日志 │───>│ 差异分析    │───>│ 多层级归因  │                   │
│   │             │    │             │    │             │                   │
│   └─────────────┘    └─────────────┘    └─────────────┘                   │
│         │                  │                  │                           │
│         │                  │                  ▼                           │
│         │                  │          ┌─────────────┐                   │
│         │                  │          │ 经验提炼    │                   │
│         │                  │          │ 图谱更新    │                   │
│         │                  │          └─────────────┘                   │
│         │                  │                  │                           │
│         │                  │                  ▼                           │
│         │                  │          ┌─────────────┐                   │
│         │                  │          │ 假设生成    │                   │
│         │                  │          │            │                   │
│         │                  │          └─────────────┘                   │
│         │                  │                  │                           │
│         ▼                  ▼                  ▼                           │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                   │
│   │ Vector DB   │    │ Knowledge   │    │  Hypothesis │                   │
│   │ 经验检索    │    │   Graph    │    │   Registry  │                   │
│   └─────────────┘    └─────────────┘    └─────────────┘                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.4 详细步骤说明

#### 步骤 1：预期差异分析

```python
def analyze_failure(self, error_log: ExecutionLog) -> Dict[str, Any]:
    """
    分析失败原因
    
    1. 提取错误特征
    2. 计算预期差异
    3. 检索相似错误
    """
    # 提取错误特征
    error_features = self.error_extractor.extract(error_log)
    
    # 计算差异
    delta = self._calculate_delta(
        error_log.expected_outcome,
        error_log.actual_feedback
    )
    
    # 检索相似错误
    similar_errors = self.chroma_db.retrieve_similar(
        error_log.error_delta,
        top_k=5
    )
    
    return {
        "error_features": error_features,
        "delta": delta,
        "similar_errors": similar_errors
    }
```

#### 步骤 2：多层级归因

```python
def multi_level_attribution(self, analysis_result: Dict) -> AttributionResult:
    """
    多层级错误归因
    
    1. 低级错误归因
    2. 经验盲区识别
    3. 知识瓶颈识别
    """
    # 低级错误
    if self._is_parameter_error(analysis_result):
        return AttributionResult(
            level="LOW",
            action="UPDATE_PARAMETERS"
        )
    
    # 经验盲区
    if self._is_experience_gap(analysis_result):
        similar_cases = self._search_similar_cases(analysis_result)
        return AttributionResult(
            level="MEDIUM",
            action="SEARCH_DATABASE",
            suggestions=similar_cases
        )
    
    # 知识瓶颈
    if self._is_knowledge_bottleneck(analysis_result):
        return AttributionResult(
            level="HIGH",
            action="EXTERNAL_SEARCH"
        )
```

#### 步骤 3：经验提炼与图谱更新

```python
def refine_and_update(self, attribution: AttributionResult):
    """
    提炼经验并更新知识库
    
    1. 将成功参数存入向量库
    2. 更新知识图谱
    3. 记录学习成果
    """
    # 存入向量库
    if attribution.success_parameters:
        self.chroma_db.add_experience(
            content=str(attribution.success_parameters),
            metadata={"type": "success_case"}
        )
    
    # 更新图谱
    if attribution.new_knowledge:
        self.knowledge_graph.add_node(
            entity_type="KNOWLEDGE",
            properties=attribution.new_knowledge
        )
```

#### 步骤 4：假设生成

```python
def generate_hypotheses(self, analysis: Dict) -> List[Hypothesis]:
    """
    生成改进假设
    
    1. 分析问题根因
    2. 生成可能的解决方案
    3. 评估假设优先级
    """
    # 生成假设
    hypotheses = self.llm_client.generate(
        prompt=f"基于以下分析生成改进假设: {analysis}"
    )
    
    # 评估优先级
    for hypothesis in hypotheses:
        hypothesis.priority = self._evaluate_priority(hypothesis)
    
    # 按优先级排序
    hypotheses.sort(key=lambda h: h.priority, reverse=True)
    
    return hypotheses
```

---

## 4. Outer Loop（外环：小时/天级跃迁）

### 4.1 功能概述

Outer Loop 是系统的进化层，负责验证创新想法，生成新技能，实现系统扩容。它模拟了人类的创新和进化过程。

### 4.2 核心组件

| 组件 | 文件路径 | 功能描述 |
|------|----------|----------|
| Outer Loop | `src/prome/loops/outer.py` | Outer Loop 实现 |
| Sandbox | `src/prome/sandbox/` | 沙盒模拟器 |
| Self-Writer | `src/prome/skills/self_writer.py` | 技能自我写入 |
| Evaluator | `src/prome/skills/evaluator.py` | 技能评估器 |
| RL Module | `src/prome/rl/` | 强化学习模块 |

### 4.3 工作流程

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          Outer Loop 工作流程                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                   │
│   │  接收假设   │───>│ 沙盒环境    │───>│ 强化学习    │                   │
│   │             │    │ 搭建        │    │ 高频试错    │                   │
│   └─────────────┘    └─────────────┘    └─────────────┘                   │
│         │                  │                  │                           │
│         │                  │                  ▼                           │
│         │                  │          ┌─────────────┐                   │
│         │                  │          │  反馈循环   │                   │
│         │                  │          │            │                   │
│         │                  │          └─────────────┘                   │
│         │                  │                  │                           │
│         │                  │                  ▼                           │
│         │                  │          ┌─────────────┐                   │
│         │                  │          │  技能生成   │                   │
│         │                  │          │  (Self-Writer)│                  │
│         │                  │          └─────────────┘                   │
│         │                  │                  │                           │
│         │                  │                  ▼                           │
│         │                  │          ┌─────────────┐                   │
│         │                  │          │  技能评估   │                   │
│         │                  │          │ (Evaluator) │                   │
│         │                  │          └─────────────┘                   │
│         │                  │                  │                           │
│         ▼                  ▼                  ▼                           │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐                   │
│   │ Hypothesis  │    │  Simulation │    │ Skill       │                   │
│   │  Registry   │    │  Environment│    │  Registry   │                   │
│   └─────────────┘    └─────────────┘    └─────────────┘                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 4.4 详细步骤说明

#### 步骤 1：沙盒环境搭建

```python
def setup_sandbox(self, hypothesis: Hypothesis) -> SimulationEnvironment:
    """
    为假设搭建沙盒测试环境
    
    1. 解析假设内容
    2. 生成测试代码
    3. 初始化模拟环境
    """
    # 生成测试代码
    test_code = self.self_writer.generate_test_code(hypothesis)
    
    # 创建环境
    env = SimulationEnvironment(
        task_type=self._map_to_task_type(hypothesis.target_skill)
    )
    
    # 注入测试代码
    env.load_test_scenario(test_code)
    
    return env
```

#### 步骤 2：强化学习与高频试错

```python
def rl_training(self, env: SimulationEnvironment, hypothesis: Hypothesis):
    """
    使用强化学习进行高频试错
    
    1. 初始化 RL 智能体
    2. 训练策略
    3. 收集最优策略
    """
    # 初始化智能体
    agent = RLAgent(
        environment=env,
        strategy=self._select_rl_strategy(hypothesis)
    )
    
    # 高频训练
    for episode in range(self.max_episodes):
        agent.train(episode)
    
    # 获取最优策略
    best_policy = agent.get_best_policy()
    
    return best_policy
```

#### 步骤 3：技能生成与注册

```python
def generate_skill(self, hypothesis: Hypothesis, best_policy) -> Skill:
    """
    生成新技能
    
    1. 从策略生成代码
    2. 进行安全检查
    3. 创建技能对象
    """
    # 生成代码
    skill_code = self.self_writer.generate_skill_code(
        hypothesis=hypothesis,
        policy=best_policy
    )
    
    # 安全检查
    safety_result = self._safety_check(skill_code)
    if not safety_result.passed:
        raise SkillGenerationError(f"Safety check failed: {safety_result.issues}")
    
    # 创建技能
    skill = Skill(
        name=hypothesis.target_skill,
        code=skill_code,
        schema=self._generate_schema(hypothesis)
    )
    
    return skill
```

#### 步骤 4：技能评估

```python
def evaluate_skill(self, skill: Skill) -> EvaluationResult:
    """
    评估新技能
    
    1. 多维度评估
    2. 等级判定
    3. 注册建议
    """
    # 执行评估
    evaluation = self.evaluator.evaluate(skill)
    
    # 判定等级
    grade = self._determine_grade(evaluation.score)
    
    # 注册建议
    should_register = evaluation.score >= self.registration_threshold
    
    return EvaluationResult(
        skill=skill,
        evaluation=evaluation,
        grade=grade,
        should_register=should_register
    )
```

---

## 5. 三环协作机制

### 5.1 编排器

```python
class ThreeLoopOrchestrator:
    """
    三环编排器
    
    协调 Inner/Middle/Outer Loop 的执行
    """
    
    def __init__(self):
        self.inner_loop = InnerLoop()
        self.middle_loop = EnhancedMiddleLoop()
        self.outer_loop = OuterLoop()
    
    def run(self, task: Task) -> OrchestratorResult:
        """
        执行完整的三环流程
        """
        # Inner Loop: 执行任务
        inner_result = self.inner_loop.execute(task)
        
        # 判断是否需要 Middle Loop
        if not inner_result.success:
            # Middle Loop: 分析失败
            middle_result = self.middle_loop.analyze_failure(inner_result.error_log)
            
            # 判断是否需要 Outer Loop
            if middle_result.requires_outer_loop:
                # Outer Loop: 验证假设
                outer_result = self.outer_loop.validate_hypotheses(
                    middle_result.hypotheses
                )
                
                # 更新技能库
                if outer_result.new_skills:
                    self._register_skills(outer_result.new_skills)
        
        return OrchestratorResult(
            task=task,
            inner_result=inner_result,
            middle_result=middle_result if not inner_result.success else None,
            outer_result=outer_result if middle_result.requires_outer_loop else None
        )
```

### 5.2 状态转换

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          三环状态转换图                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│      ┌─────────┐     任务完成      ┌─────────┐                             │
│      │  初始   │ ───────────────>│ Inner   │                             │
│      │  状态   │                 │  Loop   │                             │
│      └─────────┘                 └────┬────┘                             │
│                                        │                                   │
│                                        │ 执行成功                           │
│                                        ▼                                   │
│                                 ┌─────────────┐                           │
│                                 │   任务完成   │                           │
│                                 └─────────────┘                           │
│                                                                             │
│                                        │ 执行失败                           │
│                                        ▼                                   │
│                                 ┌─────────────┐                           │
│                                 │   Middle    │                           │
│                                 │   Loop      │                           │
│                                 └──────┬──────┘                           │
│                                        │                                   │
│                                        │ 需要验证假设                       │
│                                        ▼                                   │
│                                 ┌─────────────┐                           │
│                                 │   Outer     │                           │
│                                 │   Loop      │                           │
│                                 └──────┬──────┘                           │
│                                        │                                   │
│                              ┌─────────┴─────────┐                       │
│                              │                   │                        │
│                              ▼                   ▼                        │
│                        ┌─────────────┐    ┌─────────────┐               │
│                        │ 生成新技能   │    │  无法解决   │               │
│                        └──────┬──────┘    └──────┬──────┘               │
│                               │                   │                       │
│                               └─────────┬─────────┘                       │
│                                         │                                 │
│                                         ▼                                 │
│                                  ┌─────────────┐                         │
│                                  │  更新知识库  │                         │
│                                  │  重新执行   │                         │
│                                  └─────────────┘                         │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. 相关文档

- [架构概述](overview.md) - 系统整体架构
- [Inner Loop 模块](../modules/inner-loop.md) - Inner Loop 详细文档
- [Middle Loop 模块](../modules/middle-loop.md) - Middle Loop 详细文档
- [Outer Loop 模块](../modules/outer-loop.md) - Outer Loop 详细文档
- [记忆系统](../modules/memory-system.md) - 记忆模块说明
- [技能库](../modules/skill-library.md) - 技能管理说明
- [沙盒环境](../modules/sandbox.md) - 模拟器说明
