# 能力指导系统实施方案

> **文档类型**: Implementation Plan（实施方案）  
> **生成时间**: 2026-04-16  
> **文档版本**: v1.0  
> **项目负责人**: 架构团队  
> **预计周期**: 6-8 周（分三阶段）

---

## 📋 目录

- [一、方案概述](#一方案概述)
- [二、第一阶段：规则增强](#二第一阶段规则增强)
- [三、第二阶段：数据驱动优化](#三第二阶段数据驱动优化)
- [四、第三阶段：元认知能力预留](#四第三阶段元认知能力预留)
- [五、风险评估与应对](#五风险评估与应对)
- [六、验收标准](#六验收标准)
- [七、附录：代码示例](#七附录代码示例)

---

## 一、方案概述

### 1.1 方案背景

根据架构讨论综合报告，决定采用**渐进式混合方案**实现能力指导系统：

```
渐进式路径：
规则增强 → 数据驱动优化 → (可选) 元认知能力
```

**核心理念**：
- ✅ 先用简单方案验证价值
- ✅ 用数据驱动决策
- ✅ 避免过度设计
- ✅ 保持架构简洁

### 1.2 实施原则

| 原则 | 说明 |
|------|------|
| **最小侵入性** | 不新建独立模块，增强现有 Planner 和 Outer Loop |
| **渐进式验证** | 先验证"指导能力"的价值，再决定是否深化 |
| **符合现有模式** | 与现有"事不过三"触发机制一致 |
| **开发成本可控** | 第一阶段仅需 2-3 天开发 |
| **可回滚** | 规则层独立，可随时调整或回退 |

### 1.3 涉及模块

```
涉及模块：
├── src/prome/brains/planner.py (增强)
├── src/prome/loops/outer.py (增强)
├── src/prome/distillation/l0_to_l1.py (增强)
├── src/prome/memory/ (新增能力评估数据)
└── src/prome/core/ (新增配置项)
```

### 1.4 时间规划

```
Week 1:    第一阶段（规则增强）
Week 2-4:  数据收集与监控
Week 5-6:  第二阶段（数据驱动优化）
Week 7-8:  测试与文档
Month 3+:  第三阶段（可选，视需求）
```

---

## 二、第一阶段：规则增强

### 2.1 目标

在现有 Planner 模块中增加**能力评估**与**学习触发**机制，实现：

1. ✅ 任务接收时评估能力边界
2. ✅ 失败 3 次自动触发学习规划
3. ✅ 置信度低于阈值时建议学习
4. ✅ 为 L1 蒸馏提供失败案例分析

### 2.2 详细设计

#### 2.2.1 能力评估器 (CapabilityAssessor)

**新增文件**: `src/prome/brains/capability_assessor.py`

**职责**:
- 评估任务所需技能与现有技能的匹配度
- 计算历史成功率
- 输出能力评分 (0-1)

**算法**:
```python
能力评分 = 0.4 * 技能匹配度 + 0.4 * 历史成功率 + 0.2 * 知识覆盖度
```

**实现步骤**:

1. **技能匹配度计算**
   ```python
   def calculate_skill_match(task_requirements, available_skills):
       """
       计算任务需求与可用技能的匹配度
       """
       matched_skills = []
       for req in task_requirements:
           best_match = fuzzy_match(req, available_skills)
           if best_match.score > 0.7:
               matched_skills.append(best_match)
       
       return len(matched_skills) / len(task_requirements)
   ```

2. **历史成功率计算**
   ```python
   def calculate_historical_success(task_type, memory):
       """
       从记忆系统检索同类任务的历史成功率
       """
       logs = memory.query_by_task_type(task_type, limit=50)
       success_count = sum(1 for log in logs if log.success)
       return success_count / len(logs) if logs else 0.5
   ```

3. **知识覆盖度计算**
   ```python
   def calculate_knowledge_coverage(task_requirements, knowledge_base):
       """
       评估知识库对相关概念的覆盖度
       """
       covered_concepts = []
       for req in task_requirements:
           if knowledge_base.has_concept(req):
               covered_concepts.append(req)
       
       return len(covered_concepts) / len(task_requirements)
   ```

#### 2.2.2 学习触发器 (LearningTrigger)

**修改文件**: `src/prome/brains/planner.py`

**新增方法**:
```python
class Planner:
    def __init__(self, ...):
        self.capability_assessor = CapabilityAssessor(memory, knowledge_base)
        self.learning_trigger = LearningTrigger()
        self.failure_tracker = FailureTracker()
    
    async def analyze_task(self, task: Task) -> PlanResult:
        """
        分析任务，评估是否需要先学习
        """
        # 1. 能力评估
        capability_score = await self.capability_assessor.assess(task)
        
        # 2. 检查是否应触发学习
        should_learn = await self.learning_trigger.should_trigger(
            task=task,
            capability_score=capability_score,
            failure_count=self.failure_tracker.get_count(task.id)
        )
        
        # 3. 决策
        if should_learn:
            return self._create_learning_plan(task, capability_score)
        else:
            return self._create_execution_plan(task)
```

**触发条件**:
```python
class LearningTrigger:
    """学习触发器 - 事不过三原则"""
    
    FAILURE_THRESHOLD = 3  # 失败 3 次触发
    CONFIDENCE_THRESHOLD = 0.6  # 置信度阈值 60%
    
    async def should_trigger(
        self,
        task: Task,
        capability_score: float,
        failure_count: int
    ) -> bool:
        """
        判断是否应触发学习
        """
        # 条件 1: 失败次数达到阈值
        if failure_count >= self.FAILURE_THRESHOLD:
            logger.info(f"任务 {task.id} 失败{failure_count}次，触发学习")
            return True
        
        # 条件 2: 置信度低于阈值
        if capability_score < self.CONFIDENCE_THRESHOLD:
            logger.info(f"任务 {task.id} 置信度{capability_score:.2f}低于阈值，建议学习")
            return True
        
        # 条件 3: 用户明确要求学习
        if task.metadata.get("force_learn", False):
            logger.info(f"任务 {task.id} 用户要求学习")
            return True
        
        return False
```

#### 2.2.3 失败追踪器 (FailureTracker)

**新增文件**: `src/prome/brains/failure_tracker.py`

**职责**:
- 追踪每个任务的失败次数
- 记录失败原因
- 提供失败统计分析

**实现**:
```python
class FailureTracker:
    def __init__(self, memory: UnifiedMemorySystem):
        self.memory = memory
        self.failure_counts: Dict[str, int] = {}
        self.failure_reasons: Dict[str, List[str]] = {}
    
    def record_failure(self, task_id: str, reason: str):
        """记录失败"""
        self.failure_counts[task_id] = self.failure_counts.get(task_id, 0) + 1
        if task_id not in self.failure_reasons:
            self.failure_reasons[task_id] = []
        self.failure_reasons[task_id].append(reason)
    
    def record_success(self, task_id: str):
        """记录成功，重置失败计数"""
        self.failure_counts[task_id] = 0
        if task_id in self.failure_reasons:
            del self.failure_reasons[task_id]
    
    def get_count(self, task_id: str) -> int:
        """获取失败次数"""
        return self.failure_counts.get(task_id, 0)
    
    def get_reasons(self, task_id: str) -> List[str]:
        """获取失败原因列表"""
        return self.failure_reasons.get(task_id, [])
```

#### 2.2.4 学习策略选择器 (LearningStrategySelector)

**修改文件**: `src/prome/loops/outer.py`

**新增方法**:
```python
class OuterLoop:
    def __init__(self, ...):
        self.strategy_selector = LearningStrategySelector()
    
    async def plan_learning(self, task: Task, capability_gap: dict) -> LearningPlan:
        """
        规划学习路径
        """
        # 选择学习策略
        strategy = await self.strategy_selector.select(task, capability_gap)
        
        # 生成学习计划
        learning_plan = await self._generate_learning_plan(strategy, task)
        
        return learning_plan
```

**策略规则**:
```python
class LearningStrategySelector:
    """学习策略选择器 - 基于规则"""
    
    STRATEGY_RULES = [
        {
            "condition": lambda task: task.type == "API_CALL",
            "strategy": "OFFICIAL_DOCS",
            "reason": "API 调用需要官方文档保证准确性"
        },
        {
            "condition": lambda task: task.type == "WORKFLOW",
            "strategy": "COMMUNITY_GUIDES",
            "reason": "业务流程需要社区实践经验"
        },
        {
            "condition": lambda task: task.type == "NEW_TECHNOLOGY",
            "strategy": "BROWSER_SEARCH",
            "reason": "新技术需要搜索最新信息"
        },
        {
            "condition": lambda task: task.type == "UI_INTERACTION",
            "strategy": "VISUAL_LEARNING",
            "reason": "UI 交互适合视觉学习"
        }
    ]
    
    async def select(self, task: Task, capability_gap: dict) -> str:
        """
        选择学习策略
        """
        for rule in self.STRATEGY_RULES:
            if rule["condition"](task):
                logger.info(f"选择策略：{rule['strategy']} - {rule['reason']}")
                return rule["strategy"]
        
        # 默认策略
        return "BROWSER_SEARCH"
```

### 2.3 与蒸馏系统集成

#### 2.3.1 L1 蒸馏增强

**修改文件**: `src/prome/distillation/l0_to_l1.py`

**新增功能**:
- 接收失败案例分析
- 提炼"应避免的错误模式"
- 生成"最佳实践建议"

**实现**:
```python
class L0ToL1Distiller:
    async def distill(self, execution_logs: List[ExecutionLog]) -> L1Knowledge:
        """
        从 L0 事实蒸馏 L1 经验
        """
        # 分离成功和失败日志
        success_logs = [log for log in execution_logs if log.success]
        failure_logs = [log for log in execution_logs if not log.success]
        
        # 提炼成功经验
        lessons_learned = await self._extract_lessons(success_logs)
        
        # 提炼失败教训（新增）
        if failure_logs:
            failure_patterns = await self._extract_failure_patterns(failure_logs)
            lessons_learned.avoid_patterns = failure_patterns
        
        # 生成最佳实践（新增）
        best_practices = await self._generate_best_practices(success_logs)
        lessons_learned.best_practices = best_practices
        
        return lessons_learned
    
    async def _extract_failure_patterns(self, failure_logs: List[ExecutionLog]) -> List[Pattern]:
        """
        从失败日志中提取应避免的模式
        """
        patterns = []
        for log in failure_logs:
            pattern = await self.llm.analyze_failure(log)
            patterns.append(pattern)
        
        return patterns
```

### 2.4 配置项

**修改文件**: `src/prome/core/unified_config.py`

**新增配置**:
```python
class CapabilityGuidanceConfig(BaseModel):
    """能力指导系统配置"""
    
    # 触发阈值
    failure_threshold: int = 3  # 失败 3 次触发学习
    confidence_threshold: float = 0.6  # 置信度阈值
    
    # 能力评估权重
    skill_match_weight: float = 0.4
    historical_success_weight: float = 0.4
    knowledge_coverage_weight: float = 0.2
    
    # 学习策略
    default_learning_strategy: str = "BROWSER_SEARCH"
    enable_strategy_optimization: bool = True  # 启用策略优化（第二阶段）
    
    # 日志与监控
    log_capability_assessments: bool = True
    log_learning_triggers: bool = True
```

### 2.5 测试计划

#### 2.5.1 单元测试

```python
class TestCapabilityAssessor:
    def test_skill_match_calculation(self):
        """测试技能匹配度计算"""
        assessor = CapabilityAssessor(memory, knowledge_base)
        score = assessor.calculate_skill_match(task_requirements, skills)
        assert 0.0 <= score <= 1.0
    
    def test_historical_success_calculation(self):
        """测试历史成功率计算"""
        assessor = CapabilityAssessor(memory, knowledge_base)
        score = assessor.calculate_historical_success("API_CALL")
        assert 0.0 <= score <= 1.0
    
    def test_combined_score(self):
        """测试综合评分计算"""
        assessor = CapabilityAssessor(memory, knowledge_base)
        score = await assessor.assess(task)
        assert 0.0 <= score <= 1.0

class TestLearningTrigger:
    def test_failure_threshold_trigger(self):
        """测试失败阈值触发"""
        trigger = LearningTrigger()
        should_trigger = trigger.should_trigger(
            task=mock_task,
            capability_score=0.8,
            failure_count=3
        )
        assert should_trigger is True
    
    def test_confidence_threshold_trigger(self):
        """测试置信度阈值触发"""
        trigger = LearningTrigger()
        should_trigger = trigger.should_trigger(
            task=mock_task,
            capability_score=0.5,
            failure_count=1
        )
        assert should_trigger is True
```

#### 2.5.2 集成测试

```python
class TestPlannerIntegration:
    async def test_task_analysis_with_learning_trigger(self):
        """测试任务分析集成学习触发"""
        planner = Planner(memory, knowledge_base)
        
        # 模拟低能力评分任务
        task = Task(description="Complex API integration")
        result = await planner.analyze_task(task)
        
        # 验证是否生成学习计划
        assert result.should_learn is True
        assert result.learning_plan is not None
    
    async def test_failure_tracking_integration(self):
        """测试失败追踪集成"""
        planner = Planner(memory, knowledge_base)
        
        # 模拟连续失败
        for i in range(3):
            planner.record_failure(task_id="test_1", reason="API error")
        
        # 第 4 次分析应触发学习
        task = Task(id="test_1", description="Retry task")
        result = await planner.analyze_task(task)
        
        assert result.should_learn is True
```

### 2.6 交付物

| 交付物 | 说明 | 状态 |
|--------|------|------|
| `capability_assessor.py` | 能力评估器 | 待开发 |
| `failure_tracker.py` | 失败追踪器 | 待开发 |
| `planner.py` (增强) | 增加学习触发逻辑 | 待开发 |
| `outer.py` (增强) | 增加学习策略选择 | 待开发 |
| `l0_to_l1.py` (增强) | 增加失败模式提取 | 待开发 |
| `unified_config.py` (增强) | 增加配置项 | 待开发 |
| 单元测试 | 覆盖率>80% | 待开发 |
| 集成测试 | 端到端验证 | 待开发 |

---

## 三、第二阶段：数据驱动优化

### 3.1 目标

基于第一阶段收集的数据，实现：

1. ✅ 学习策略效果追踪
2. ✅ 基于历史数据推荐最优策略
3. ✅ A/B 测试验证策略效果
4. ✅ 持续优化策略选择算法

### 3.2 详细设计

#### 3.2.1 策略效果追踪器 (StrategyEffectivenessTracker)

**新增文件**: `src/prome/analytics/strategy_tracker.py`

**职责**:
- 记录每次学习策略的选择
- 追踪学习效果（任务成功率提升）
- 统计各策略的历史表现

**数据结构**:
```python
class StrategyRecord(BaseModel):
    """策略记录"""
    task_type: str
    strategy: str
    timestamp: datetime
    learning_outcome: float  # 学习效果 (0-1)
    success_rate_before: float  # 学习前成功率
    success_rate_after: float  # 学习后成功率
    improvement: float  # 提升幅度

class StrategyStatistics(BaseModel):
    """策略统计"""
    strategy: str
    task_type: str
    total_uses: int
    avg_improvement: float
    success_rate: float  # 成功率
    confidence_interval: tuple  # 置信区间
```

**实现**:
```python
class StrategyEffectivenessTracker:
    def __init__(self, memory: UnifiedMemorySystem):
        self.memory = memory
        self.db = memory.get_database()
    
    async def record_strategy(
        self,
        task_type: str,
        strategy: str,
        learning_outcome: float
    ):
        """记录策略使用"""
        record = StrategyRecord(
            task_type=task_type,
            strategy=strategy,
            timestamp=datetime.now(),
            learning_outcome=learning_outcome
        )
        await self.db.insert("strategy_records", record.dict())
    
    async def get_best_strategy(self, task_type: str) -> str:
        """获取最优策略"""
        stats = await self._calculate_statistics(task_type)
        
        # 选择平均提升幅度最高的策略
        best_strategy = max(stats, key=lambda s: s.avg_improvement)
        return best_strategy.strategy
    
    async def _calculate_statistics(self, task_type: str) -> List[StrategyStatistics]:
        """计算各策略的统计数据"""
        records = await self.db.query(
            "SELECT * FROM strategy_records WHERE task_type = ?",
            (task_type,)
        )
        
        # 按策略分组统计
        stats = {}
        for record in records:
            strategy = record["strategy"]
            if strategy not in stats:
                stats[strategy] = {
                    "total_uses": 0,
                    "total_improvement": 0,
                    "successes": 0
                }
            
            stats[strategy]["total_uses"] += 1
            stats[strategy]["total_improvement"] += record["learning_outcome"]
            if record["learning_outcome"] > 0.7:
                stats[strategy]["successes"] += 1
        
        # 转换为统计对象
        result = []
        for strategy, data in stats.items():
            result.append(StrategyStatistics(
                strategy=strategy,
                task_type=task_type,
                total_uses=data["total_uses"],
                avg_improvement=data["total_improvement"] / data["total_uses"],
                success_rate=data["successes"] / data["total_uses"]
            ))
        
        return result
```

#### 3.2.2 策略推荐器 (StrategyRecommender)

**修改文件**: `src/prome/loops/outer.py`

**新增功能**:
- 基于历史数据推荐策略
- 支持 A/B 测试
- 支持探索 - 利用平衡

**实现**:
```python
class StrategyRecommender:
    def __init__(self, tracker: StrategyEffectivenessTracker):
        self.tracker = tracker
        self.exploration_rate = 0.1  # 10% 探索
    
    async def recommend(self, task_type: str) -> str:
        """
        推荐学习策略
        """
        # 探索 - 利用平衡
        if random.random() < self.exploration_rate:
            # 探索：随机选择策略
            strategy = random.choice(STRATEGY_POOL)
            logger.info(f"探索模式：选择随机策略 {strategy}")
        else:
            # 利用：选择历史最优策略
            strategy = await self.tracker.get_best_strategy(task_type)
            logger.info(f"利用模式：选择最优策略 {strategy}")
        
        return strategy
    
    async def record_outcome(
        self,
        task_type: str,
        strategy: str,
        outcome: float
    ):
        """记录学习结果"""
        await self.tracker.record_strategy(
            task_type=task_type,
            strategy=strategy,
            learning_outcome=outcome
        )
```

#### 3.2.3 A/B 测试框架

**新增文件**: `src/prome/analytics/ab_testing.py`

**职责**:
- 设计 A/B 测试实验
- 收集实验数据
- 统计显著性检验

**实现**:
```python
class ABTestFramework:
    def __init__(self):
        self.experiments = {}
    
    def create_experiment(
        self,
        name: str,
        variant_a: str,
        variant_b: str,
        metric: str
    ):
        """创建 A/B 测试实验"""
        self.experiments[name] = {
            "variant_a": variant_a,
            "variant_b": variant_b,
            "metric": metric,
            "results_a": [],
            "results_b": []
        }
    
    def record_result(self, experiment_name: str, variant: str, result: float):
        """记录实验结果"""
        if variant == "A":
            self.experiments[experiment_name]["results_a"].append(result)
        else:
            self.experiments[experiment_name]["results_b"].append(result)
    
    def analyze(self, experiment_name: str) -> dict:
        """分析实验结果"""
        exp = self.experiments[experiment_name]
        
        # 计算统计显著性
        t_stat, p_value = ttest_ind(exp["results_a"], exp["results_b"])
        
        return {
            "variant_a_mean": np.mean(exp["results_a"]),
            "variant_b_mean": np.mean(exp["results_b"]),
            "p_value": p_value,
            "significant": p_value < 0.05
        }
```

### 3.3 数据收集计划

#### 3.3.1 收集指标

| 指标 | 说明 | 收集频率 |
|------|------|---------|
| 策略选择 | 每次学习策略选择 | 实时 |
| 学习效果 | 学习后任务成功率提升 | 每次学习后 |
| 任务成功率 | 各任务类型成功率 | 实时 |
| 失败原因 | 失败原因分类统计 | 每次失败 |
| 置信度评分 | 能力评估置信度 | 每次评估 |

#### 3.3.2 数据存储

**数据库表设计**:
```sql
-- 策略记录表
CREATE TABLE strategy_records (
    id INTEGER PRIMARY KEY,
    task_type TEXT NOT NULL,
    strategy TEXT NOT NULL,
    timestamp DATETIME NOT NULL,
    learning_outcome REAL NOT NULL,
    success_rate_before REAL,
    success_rate_after REAL,
    improvement REAL
);

-- 能力评估记录表
CREATE TABLE capability_assessments (
    id INTEGER PRIMARY KEY,
    task_id TEXT NOT NULL,
    task_type TEXT,
    capability_score REAL NOT NULL,
    skill_match REAL,
    historical_success REAL,
    knowledge_coverage REAL,
    timestamp DATETIME NOT NULL,
    should_learn BOOLEAN
);

-- 失败追踪表
CREATE TABLE failure_tracking (
    id INTEGER PRIMARY KEY,
    task_id TEXT NOT NULL,
    failure_count INTEGER,
    failure_reason TEXT,
    triggered_learning BOOLEAN,
    timestamp DATETIME NOT NULL
);
```

### 3.4 优化算法

#### 3.4.1 策略优化算法

**使用 UCB 算法 (Upper Confidence Bound)**:
```python
class UCBStrategyOptimizer:
    def __init__(self):
        self.strategy_counts = defaultdict(int)  # 各策略使用次数
        self.strategy_rewards = defaultdict(float)  # 各策略累计奖励
        self.total_count = 0
    
    def select_strategy(self, task_type: str) -> str:
        """
        使用 UCB 算法选择策略
        """
        available_strategies = self._get_strategies_for_task(task_type)
        
        # 如果所有策略都未尝试过，随机选择
        if self.total_count < len(available_strategies):
            return random.choice(available_strategies)
        
        # UCB 选择
        ucb_values = {}
        for strategy in available_strategies:
            avg_reward = self.strategy_rewards[strategy] / self.strategy_counts[strategy]
            exploration_bonus = math.sqrt(
                2 * math.log(self.total_count) / self.strategy_counts[strategy]
            )
            ucb_values[strategy] = avg_reward + exploration_bonus
        
        # 选择 UCB 值最高的策略
        best_strategy = max(ucb_values, key=ucb_values.get)
        return best_strategy
    
    def update_reward(self, strategy: str, reward: float):
        """更新策略奖励"""
        self.strategy_counts[strategy] += 1
        self.strategy_rewards[strategy] += reward
        self.total_count += 1
```

### 3.5 交付物

| 交付物 | 说明 | 状态 |
|--------|------|------|
| `strategy_tracker.py` | 策略效果追踪器 | 待开发 |
| `strategy_recommender.py` | 策略推荐器 | 待开发 |
| `ab_testing.py` | A/B 测试框架 | 待开发 |
| 数据库迁移脚本 | 创建新表 | 待开发 |
| 数据收集管道 | 实时数据收集 | 待开发 |
| 数据分析报告 | 策略效果分析 | 待开发 |

---

## 四、第三阶段：元认知能力预留

### 4.1 目标

**可选阶段**，仅在以下条件满足时实施：

1. ✅ 第一、二阶段验证有效（任务成功率提升>20%）
2. ✅ 系统复杂度持续增长
3. ✅ 有明确的 ROI 预期

### 4.2 预留设计

#### 4.2.1 元认知接口定义

**新增文件**: `src/prome/cognition/meta_protocol.py`

**目的**: 定义元认知层接口，为未来扩展预留

```python
from abc import ABC, abstractmethod

class IMetaCognitiveLayer(ABC):
    """元认知层接口"""
    
    @abstractmethod
    async def self_assess(self) -> dict:
        """自我评估系统能力"""
        pass
    
    @abstractmethod
    async def identify_gaps(self, task: Task) -> list:
        """识别能力缺口"""
        pass
    
    @abstractmethod
    async def select_learning_strategy(self, gaps: list) -> str:
        """选择学习策略"""
        pass
    
    @abstractmethod
    async def supervise_quality(self, learning_outcome: dict) -> bool:
        """监督学习质量"""
        pass

class MetaCognitiveLayer(IMetaCognitiveLayer):
    """元认知层实现（预留）"""
    
    def __init__(self, planner, outer_loop, distillation):
        self.planner = planner
        self.outer_loop = outer_loop
        self.distillation = distillation
    
    async def self_assess(self) -> dict:
        """
        自我评估系统能力
        """
        # TODO: 实现自我评估逻辑
        raise NotImplementedError("元认知层暂未实现")
    
    async def identify_gaps(self, task: Task) -> list:
        """
        识别能力缺口
        """
        # TODO: 实现能力缺口识别逻辑
        raise NotImplementedError("元认知层暂未实现")
    
    async def select_learning_strategy(self, gaps: list) -> str:
        """
        选择学习策略
        """
        # TODO: 实现策略选择逻辑
        raise NotImplementedError("元认知层暂未实现")
    
    async def supervise_quality(self, learning_outcome: dict) -> bool:
        """
        监督学习质量
        """
        # TODO: 实现质量监督逻辑
        raise NotImplementedError("元认知层暂未实现")
```

#### 4.2.2 集成点预留

**修改文件**: `src/prome/core/unified_engine.py`

**预留集成点**:
```python
class UnifiedExecutionEngine:
    def __init__(self, ...):
        self.planner = Planner(...)
        self.outer_loop = OuterLoop(...)
        self.distillation = DistillationEngine(...)
        
        # 元认知层（预留）
        self.meta_cognitive_layer: Optional[IMetaCognitiveLayer] = None
    
    def enable_meta_cognition(self):
        """启用元认知层（可选）"""
        if self.meta_cognitive_layer is None:
            self.meta_cognitive_layer = MetaCognitiveLayer(
                planner=self.planner,
                outer_loop=self.outer_loop,
                distillation=self.distillation
            )
            logger.info("元认知层已启用")
    
    async def run(self, goal: str, **kwargs):
        """执行任务"""
        # 如果启用了元认知层，先进行自我评估
        if self.meta_cognitive_layer:
            assessment = await self.meta_cognitive_layer.self_assess()
            logger.info(f"系统能力评估：{assessment}")
        
        # 正常执行流程
        ...
```

### 4.3 实施条件评估

#### 4.3.1 评估指标

| 指标 | 阈值 | 说明 |
|------|------|------|
| 任务成功率提升 | >20% | 第一、二阶段效果验证 |
| 系统复杂度 | 模块数>50 | 架构复杂度达到需要元认知 |
| 数据积累 | 策略记录>1000 条 | 有足够数据支持决策 |
| ROI 预期 | >30% | 投入产出比合理 |

#### 4.3.2 评估流程

```python
async def evaluate_meta_cognition_necessity():
    """评估是否需要元认知层"""
    
    # 1. 检查第一阶段效果
    stage1_success = check_failure_trigger_effectiveness()
    
    # 2. 检查第二阶段效果
    stage2_success = check_data_driven_optimization_effectiveness()
    
    # 3. 检查系统复杂度
    complexity = calculate_system_complexity()
    
    # 4. 检查数据积累
    data_volume = get_strategy_record_count()
    
    # 5. 综合评估
    should_implement = (
        stage1_success > 0.2 and  # 成功率提升>20%
        stage2_success > 0.15 and  # 数据驱动优化有效
        complexity > 50 and  # 模块数>50
        data_volume > 1000  # 数据记录>1000 条
    )
    
    return {
        "should_implement": should_implement,
        "stage1_effectiveness": stage1_success,
        "stage2_effectiveness": stage2_success,
        "complexity": complexity,
        "data_volume": data_volume
    }
```

### 4.4 交付物（如实施）

| 交付物 | 说明 | 状态 |
|--------|------|------|
| `meta_protocol.py` | 元认知接口定义 | 预留 |
| `meta_cognitive_layer.py` | 元认知层实现 | 待评估 |
| 集成代码 | 统一引擎集成 | 预留 |
| 评估报告 | 实施必要性评估 | 待生成 |

---

## 五、风险评估与应对

### 5.1 技术风险

| 风险 | 概率 | 影响 | 应对措施 |
|------|------|------|---------|
| **能力评估不准确** | 中 | 高 | 1. 多指标综合评估<br>2. 持续优化权重<br>3. 人工校准机制 |
| **学习触发过于频繁** | 高 | 中 | 1. 设置触发冷却时间<br>2. 用户可配置阈值<br>3. 监控触发频率 |
| **数据收集性能开销** | 中 | 中 | 1. 异步数据收集<br>2. 批量写入数据库<br>3. 采样策略 |
| **策略推荐效果不佳** | 中 | 高 | 1. A/B 测试验证<br>2. 保留规则回退<br>3. 持续优化算法 |

### 5.2 架构风险

| 风险 | 概率 | 影响 | 应对措施 |
|------|------|------|---------|
| **模块耦合增加** | 高 | 中 | 1. 清晰接口定义<br>2. 依赖注入模式<br>3. 单元测试覆盖 |
| **过度设计** | 中 | 高 | 1. 渐进式实施<br>2. 每阶段评估 ROI<br>3. 保持简单优先 |
| **性能瓶颈** | 低 | 高 | 1. 性能基准测试<br>2. 缓存机制<br>3. 异步处理 |

### 5.3 实施风险

| 风险 | 概率 | 影响 | 应对措施 |
|------|------|------|---------|
| **开发周期延长** | 中 | 中 | 1. 分阶段实施<br>2. 每阶段可独立交付<br>3. 优先级管理 |
| **数据不足** | 高 | 中 | 1. 冷启动策略<br>2. 模拟数据生成<br>3. 逐步积累 |
| **用户接受度低** | 低 | 高 | 1. 用户可配置<br>2. 透明化决策<br>3. 效果可视化 |

### 5.4 风险缓解计划

#### 第一阶段风险缓解

```python
# 1. 设置触发冷却时间
class LearningTrigger:
    COOLDOWN_PERIOD = 300  # 5 分钟冷却
    
    def __init__(self):
        self.last_trigger_time = {}
    
    async def should_trigger(self, task, capability_score, failure_count):
        # 检查冷却时间
        if task.id in self.last_trigger_time:
            elapsed = time.time() - self.last_trigger_time[task.id]
            if elapsed < self.COOLDOWN_PERIOD:
                logger.info(f"任务 {task.id} 处于冷却期，不触发学习")
                return False
        
        # 正常触发逻辑
        ...
        
        # 记录触发时间
        if should_trigger:
            self.last_trigger_time[task.id] = time.time()
        
        return should_trigger
```

#### 第二阶段风险缓解

```python
# 1. 冷启动策略
class StrategyRecommender:
    COLD_START_THRESHOLD = 10  # 最少 10 条数据
    
    async def recommend(self, task_type: str) -> str:
        # 检查数据量
        record_count = await self.tracker.get_record_count(task_type)
        
        if record_count < self.COLD_START_THRESHOLD:
            # 数据不足，使用规则策略
            logger.info(f"数据不足 ({record_count}<{self.COLD_START_THRESHOLD})，使用规则策略")
            return self._rule_based_recommendation(task_type)
        
        # 数据充足，使用数据驱动策略
        return await self._data_driven_recommendation(task_type)
```

---

## 六、验收标准

### 6.1 第一阶段验收标准

#### 功能验收

| 验收项 | 标准 | 验证方法 |
|--------|------|---------|
| **能力评估** | 评分准确率>70% | 人工标注 100 个任务对比 |
| **失败追踪** | 追踪准确率 100% | 单元测试覆盖 |
| **学习触发** | 触发准确率>80% | 集成测试验证 |
| **策略选择** | 策略合理性>90% | 专家评审 |

#### 性能验收

| 指标 | 标准 | 测量方法 |
|------|------|---------|
| **评估延迟** | <100ms | 性能测试 |
| **触发决策延迟** | <50ms | 性能测试 |
| **内存占用** | <50MB | 资源监控 |

#### 质量验收

| 指标 | 标准 | 测量方法 |
|------|------|---------|
| **单元测试覆盖率** | >80% | 测试报告 |
| **集成测试通过率** | 100% | CI/CD 流水线 |
| **代码审查通过率** | 100% | GitHub PR 审查 |

### 6.2 第二阶段验收标准

#### 功能验收

| 验收项 | 标准 | 验证方法 |
|--------|------|---------|
| **数据收集** | 收集完整率>99% | 数据审计 |
| **策略推荐** | 推荐准确率>75% | A/B 测试 |
| **效果追踪** | 统计准确率 100% | 数据验证 |

#### 效果验收

| 指标 | 标准 | 测量方法 |
|------|------|---------|
| **任务成功率提升** | >15% | 对比实验 |
| **学习策略优化** | 平均提升>10% | 数据分析 |
| **用户满意度** | >80% | 用户调研 |

### 6.3 第三阶段验收标准（如实施）

#### 功能验收

| 验收项 | 标准 | 验证方法 |
|--------|------|---------|
| **自我评估** | 评估准确率>75% | 人工验证 |
| **缺口识别** | 识别准确率>80% | 专家评审 |
| **质量监督** | 监督有效性>70% | 效果对比 |

#### ROI 验收

| 指标 | 标准 | 测量方法 |
|------|------|---------|
| **投入产出比** | >30% | 成本效益分析 |
| **开发周期** | <4 周 | 项目管理 |
| **维护成本** | <10 小时/月 | 运维监控 |

---

## 七、附录：代码示例

### 7.1 完整使用示例

```python
from prome.core import UnifiedExecutionEngine, UnifiedMemorySystem
from prome.brains import Planner, CapabilityAssessor, LearningTrigger
from prome.loops import OuterLoop
from prome.distillation import DistillationEngine

# 1. 初始化系统
memory = UnifiedMemorySystem()
planner = Planner(
    memory=memory,
    capability_assessor=CapabilityAssessor(memory),
    learning_trigger=LearningTrigger()
)
outer_loop = OuterLoop(memory=memory)
distillation = DistillationEngine(memory=memory)

engine = UnifiedExecutionEngine(
    planner=planner,
    outer_loop=outer_loop,
    distillation=distillation,
    memory=memory
)

# 2. 执行任务（自动触发能力评估）
result = await engine.run(
    goal="Click the login button and submit form",
    max_iterations=20
)

# 3. 如果触发学习，查看学习报告
if result.learning_triggered:
    print(f"学习已触发：{result.learning_report}")
    print(f"学习策略：{result.learning_strategy}")
    print(f"预期提升：{result.expected_improvement}")

# 4. 查看能力评估报告
assessment = result.capability_assessment
print(f"能力评分：{assessment.score}")
print(f"技能匹配度：{assessment.skill_match}")
print(f"历史成功率：{assessment.historical_success}")
print(f"知识覆盖度：{assessment.knowledge_coverage}")
```

### 7.2 配置示例

```yaml
# config/capability_guidance.yaml

capability_guidance:
  # 触发阈值
  failure_threshold: 3
  confidence_threshold: 0.6
  
  # 能力评估权重
  weights:
    skill_match: 0.4
    historical_success: 0.4
    knowledge_coverage: 0.2
  
  # 学习策略
  strategies:
    default: "BROWSER_SEARCH"
    optimization_enabled: true
    exploration_rate: 0.1
  
  # 冷却时间
  cooldown:
    enabled: true
    period_seconds: 300
  
  # 日志与监控
  logging:
    log_assessments: true
    log_triggers: true
    log_strategies: true
  
  # 数据收集
  data_collection:
    enabled: true
    batch_size: 100
    flush_interval_seconds: 60
```

### 7.3 监控仪表板示例

```python
# 监控仪表板数据
dashboard_data = {
    "capability_assessments": {
        "total": 1250,
        "low_confidence": 180,  # 置信度<0.6
        "triggered_learning": 95
    },
    "learning_triggers": {
        "by_failure": 65,
        "by_confidence": 25,
        "by_user_request": 5
    },
    "strategy_effectiveness": {
        "OFFICIAL_DOCS": {"uses": 45, "avg_improvement": 0.35},
        "COMMUNITY_GUIDES": {"uses": 30, "avg_improvement": 0.28},
        "BROWSER_SEARCH": {"uses": 50, "avg_improvement": 0.22},
        "VISUAL_LEARNING": {"uses": 20, "avg_improvement": 0.40}
    },
    "task_success_rates": {
        "before_implementation": 0.65,
        "after_implementation": 0.78,
        "improvement": 0.13  # 13% 提升
    }
}
```

---

## 八、总结

### 8.1 方案优势

1. ✅ **渐进式实施**：降低风险，每阶段可独立验证
2. ✅ **最小侵入**：增强现有模块，无需重构
3. ✅ **数据驱动**：基于实际效果优化，避免主观决策
4. ✅ **可回滚**：每阶段独立，可随时调整
5. ✅ **可扩展**：预留元认知接口，支持未来扩展

### 8.2 关键成功因素

1. ✅ **第一阶段质量**：规则增强是基础，必须保证准确性
2. ✅ **数据收集完整性**：第二阶段优化依赖数据质量
3. ✅ **用户反馈**：持续收集用户反馈，调整策略
4. ✅ **性能监控**：密切监控系统性能，避免瓶颈

### 8.3 下一步行动

| 阶段 | 行动项 | 负责人 | 截止日期 |
|------|--------|--------|---------|
| **准备** | 环境搭建、依赖安装 | 开发团队 | Week 1 Day 1 |
| **第一阶段** | 能力评估器开发 | 开发团队 | Week 1 Day 3 |
| **第一阶段** | 学习触发器开发 | 开发团队 | Week 1 Day 5 |
| **第一阶段** | 单元测试与集成测试 | 测试团队 | Week 2 Day 2 |
| **数据收集** | 监控数据积累 | 运维团队 | Week 2-4 |
| **第二阶段** | 策略追踪器开发 | 开发团队 | Week 5 Day 3 |
| **第二阶段** | 策略推荐器开发 | 开发团队 | Week 6 Day 2 |
| **第二阶段** | A/B 测试与优化 | 数据团队 | Week 6 Day 5 |
| **验收** | 整体验收与文档 | 架构团队 | Week 8 |

---

**文档结束**

> 本方案由架构团队制定  
> 如有疑问或建议，请联系架构团队  
> **最后更新**: 2026-04-16
