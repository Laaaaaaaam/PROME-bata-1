# 哲学启示下的架构改进方案详细设计

> **文档类型**: Architecture Improvement Proposal（架构改进提案）  
> **生成时间**: 2026-04-16  
> **基于**: 哲学分析报告中的三个改进建议  
> **分析方法**: 详细设计 + 优缺点分析（着重缺点）

---

## 📋 目录

- [改进方案总览](#改进方案总览)
- [方案一：增强具身性](#方案一增强具身性)
- [方案二：增强情境感知](#方案二增强情境感知)
- [方案三：增强自我认知](#方案三增强自我认知)
- [方案对比与选择建议](#方案对比与选择建议)

---

## 改进方案总览

### 三个改进建议来源

| 建议 | 哲学依据 | 核心思想 |
|------|----------|----------|
| **增强具身性** | 现象学 | 系统通过"身体"（Actor）与世界交互，能力评估应考虑身体限制 |
| **增强情境感知** | 佛家缘起 | 能力是因缘和合的，能力评估应考虑环境情境 |
| **增强自我认知** | 认识论 | 系统应认识自己的局限，实现"知道自己不知道" |

### 改进方案优先级评估

| 方案 | 实施难度 | 预期收益 | 风险等级 | 推荐优先级 |
|------|----------|----------|----------|------------|
| 增强具身性 | 中 | 中 | 低 | **P1（推荐优先）** |
| 增强情境感知 | 高 | 高 | 中 | P2 |
| 增强自我认知 | 很高 | 很高 | 高 | P3 |

---

## 方案一：增强具身性

### 1.1 哲学依据

**现象学核心观点**：
- 梅洛-庞蒂：身体是认识的主体，是"在世存在"的方式
- 系统通过"身体"（Actor）与世界交互
- "能力"本质上是"身体能力"

**问题诊断**：
当前系统能力评估只考虑"技能匹配"和"历史成功"，忽略了：
- 执行器的物理限制（鼠标移动精度、键盘输入速度）
- 执行器的当前状态（是否"疲劳"、是否有延迟）
- 执行器与环境的关系（屏幕分辨率、窗口位置）

### 1.2 详细架构设计

#### 1.2.1 新增模块：BodyStateMonitor（身体状态监控器）

**文件路径**: `src/prome/brains/body_state_monitor.py`

**职责**:
- 监控执行器的物理状态
- 计算执行器的"疲劳度"
- 预测执行器的可靠性

**数据结构**:
```python
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum

class BodyState(Enum):
    """身体状态枚举"""
    OPTIMAL = "optimal"      # 最佳状态
    NORMAL = "normal"        # 正常状态
    FATIGUED = "fatigued"    # 疲劳状态
    DEGRADED = "degraded"    # 降级状态
    CRITICAL = "critical"    # 临界状态

@dataclass
class ExecutionMetrics:
    """执行指标"""
    timestamp: datetime
    action_type: str              # click, type, scroll, etc.
    execution_time_ms: float      # 执行时间（毫秒）
    success: bool                 # 是否成功
    error_type: Optional[str]     # 错误类型
    retry_count: int              # 重试次数
    precision_score: float        # 精度评分（0-1）

@dataclass
class BodyStateSnapshot:
    """身体状态快照"""
    timestamp: datetime
    state: BodyState
    fatigue_score: float          # 疲劳度（0-1，越高越疲劳）
    reliability_score: float      # 可靠性（0-1，越高越可靠）
    avg_execution_time_ms: float  # 平均执行时间
    error_rate: float             # 错误率
    precision_degradation: float  # 精度下降程度
    
    # 物理限制
    max_click_precision: float    # 最大点击精度（像素）
    max_typing_speed: float       # 最大输入速度（字符/秒）
    max_scroll_speed: float       # 最大滚动速度（像素/秒）
    
    # 环境因素
    screen_resolution: tuple      # 屏幕分辨率
    active_window: Optional[str]  # 活动窗口
    system_load: float            # 系统负载（0-1）
```

**核心算法**:
```python
class BodyStateMonitor:
    """身体状态监控器"""
    
    def __init__(self, config: BodyStateConfig):
        self.config = config
        self.execution_history: List[ExecutionMetrics] = []
        self.state_history: List[BodyStateSnapshot] = []
        self.current_state: BodyState = BodyState.OPTIMAL
        
        # 疲劳度计算参数
        self.fatigue_window = config.fatigue_window  # 疲劳度计算窗口（最近N次执行）
        self.fatigue_threshold = config.fatigue_threshold  # 疲劳阈值
        
    def record_execution(self, metrics: ExecutionMetrics):
        """记录执行指标"""
        self.execution_history.append(metrics)
        
        # 保持历史记录在合理范围
        if len(self.execution_history) > 1000:
            self.execution_history = self.execution_history[-1000:]
        
        # 更新身体状态
        self._update_body_state()
    
    def _update_body_state(self):
        """更新身体状态"""
        if len(self.execution_history) < 10:
            return
        
        # 计算疲劳度
        fatigue_score = self._calculate_fatigue()
        
        # 计算可靠性
        reliability_score = self._calculate_reliability()
        
        # 计算错误率
        error_rate = self._calculate_error_rate()
        
        # 计算精度下降
        precision_degradation = self._calculate_precision_degradation()
        
        # 确定身体状态
        if fatigue_score < 0.2 and error_rate < 0.05:
            self.current_state = BodyState.OPTIMAL
        elif fatigue_score < 0.4 and error_rate < 0.1:
            self.current_state = BodyState.NORMAL
        elif fatigue_score < 0.6 and error_rate < 0.2:
            self.current_state = BodyState.FATIGUED
        elif fatigue_score < 0.8 and error_rate < 0.3:
            self.current_state = BodyState.DEGRADED
        else:
            self.current_state = BodyState.CRITICAL
        
        # 记录状态快照
        snapshot = BodyStateSnapshot(
            timestamp=datetime.now(),
            state=self.current_state,
            fatigue_score=fatigue_score,
            reliability_score=reliability_score,
            avg_execution_time_ms=self._calculate_avg_execution_time(),
            error_rate=error_rate,
            precision_degradation=precision_degradation,
            max_click_precision=self._get_max_click_precision(),
            max_typing_speed=self._get_max_typing_speed(),
            max_scroll_speed=self._get_max_scroll_speed(),
            screen_resolution=self._get_screen_resolution(),
            active_window=self._get_active_window(),
            system_load=self._get_system_load()
        )
        
        self.state_history.append(snapshot)
    
    def _calculate_fatigue(self) -> float:
        """
        计算疲劳度
        
        算法：
        1. 取最近N次执行
        2. 计算执行时间增长趋势
        3. 计算错误率增长趋势
        4. 计算精度下降趋势
        5. 综合得出疲劳度
        """
        recent_executions = self.execution_history[-self.fatigue_window:]
        
        if len(recent_executions) < 5:
            return 0.0
        
        # 执行时间增长趋势
        times = [e.execution_time_ms for e in recent_executions]
        time_trend = self._calculate_trend(times)
        
        # 错误率
        errors = [0 if e.success else 1 for e in recent_executions]
        error_rate = sum(errors) / len(errors)
        
        # 精度下降
        precisions = [e.precision_score for e in recent_executions]
        precision_trend = -self._calculate_trend(precisions)  # 负号因为精度下降是负趋势
        
        # 综合疲劳度
        fatigue = (
            0.4 * max(0, time_trend) +      # 执行时间增长
            0.3 * error_rate +               # 错误率
            0.3 * max(0, precision_trend)    # 精度下降
        )
        
        return min(1.0, fatigue)
    
    def _calculate_trend(self, values: List[float]) -> float:
        """计算趋势（线性回归斜率）"""
        if len(values) < 2:
            return 0.0
        
        n = len(values)
        x = list(range(n))
        y = values
        
        # 简单线性回归
        x_mean = sum(x) / n
        y_mean = sum(y) / n
        
        numerator = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))
        
        if denominator == 0:
            return 0.0
        
        slope = numerator / denominator
        return slope
    
    def _calculate_reliability(self) -> float:
        """计算可靠性"""
        recent_executions = self.execution_history[-self.fatigue_window:]
        
        if not recent_executions:
            return 1.0
        
        # 成功率
        success_rate = sum(1 for e in recent_executions if e.success) / len(recent_executions)
        
        # 精度平均值
        avg_precision = sum(e.precision_score for e in recent_executions) / len(recent_executions)
        
        # 综合可靠性
        reliability = 0.6 * success_rate + 0.4 * avg_precision
        
        return reliability
    
    def _calculate_error_rate(self) -> float:
        """计算错误率"""
        recent_executions = self.execution_history[-self.fatigue_window:]
        
        if not recent_executions:
            return 0.0
        
        errors = sum(1 for e in recent_executions if not e.success)
        return errors / len(recent_executions)
    
    def _calculate_precision_degradation(self) -> float:
        """计算精度下降程度"""
        if len(self.execution_history) < 20:
            return 0.0
        
        # 比较最近10次和之前10次的精度
        recent = self.execution_history[-10:]
        previous = self.execution_history[-20:-10]
        
        recent_precision = sum(e.precision_score for e in recent) / len(recent)
        previous_precision = sum(e.precision_score for e in previous) / len(previous)
        
        degradation = max(0, previous_precision - recent_precision)
        return degradation
    
    def get_body_state(self) -> BodyStateSnapshot:
        """获取当前身体状态"""
        if self.state_history:
            return self.state_history[-1]
        
        # 返回默认状态
        return BodyStateSnapshot(
            timestamp=datetime.now(),
            state=BodyState.OPTIMAL,
            fatigue_score=0.0,
            reliability_score=1.0,
            avg_execution_time_ms=0.0,
            error_rate=0.0,
            precision_degradation=0.0,
            max_click_precision=1.0,
            max_typing_speed=100.0,
            max_scroll_speed=1000.0,
            screen_resolution=(1920, 1080),
            active_window=None,
            system_load=0.0
        )
    
    def predict_execution_success(self, action_type: str) -> float:
        """
        预测执行成功率
        
        基于当前身体状态预测特定动作的成功率
        """
        state = self.get_body_state()
        
        # 基础成功率（基于历史数据）
        base_success_rate = self._get_base_success_rate(action_type)
        
        # 根据身体状态调整
        if state.state == BodyState.OPTIMAL:
            adjustment = 1.0
        elif state.state == BodyState.NORMAL:
            adjustment = 0.95
        elif state.state == BodyState.FATIGUED:
            adjustment = 0.85
        elif state.state == BodyState.DEGRADED:
            adjustment = 0.7
        else:  # CRITICAL
            adjustment = 0.5
        
        # 根据疲劳度进一步调整
        fatigue_adjustment = 1.0 - (state.fatigue_score * 0.3)
        
        # 根据系统负载调整
        load_adjustment = 1.0 - (state.system_load * 0.2)
        
        # 综合预测
        predicted_success = (
            base_success_rate * 
            adjustment * 
            fatigue_adjustment * 
            load_adjustment
        )
        
        return max(0.0, min(1.0, predicted_success))
    
    def should_rest(self) -> bool:
        """判断是否需要休息"""
        state = self.get_body_state()
        
        # 疲劳度超过阈值
        if state.fatigue_score > self.fatigue_threshold:
            return True
        
        # 错误率过高
        if state.error_rate > 0.3:
            return True
        
        # 精度严重下降
        if state.precision_degradation > 0.3:
            return True
        
        return False
    
    def get_recommended_cooldown(self) -> int:
        """获取推荐的冷却时间（秒）"""
        state = self.get_body_state()
        
        if state.state == BodyState.OPTIMAL:
            return 0
        elif state.state == BodyState.NORMAL:
            return 1
        elif state.state == BodyState.FATIGUED:
            return 5
        elif state.state == BodyState.DEGRADED:
            return 15
        else:  # CRITICAL
            return 30
```

#### 1.2.2 修改模块：CapabilityAssessor（能力评估器增强）

**文件路径**: `src/prome/brains/capability_assessor.py`

**新增方法**:
```python
class CapabilityAssessor:
    def __init__(
        self,
        memory: UnifiedMemorySystem,
        knowledge_base: KnowledgeBase,
        body_monitor: BodyStateMonitor  # 新增
    ):
        self.memory = memory
        self.knowledge_base = knowledge_base
        self.body_monitor = body_monitor
    
    async def assess(self, task: Task) -> CapabilityAssessment:
        """
        能力评估（增强版）
        
        新增：考虑身体状态
        """
        # 原有评估
        skill_match = await self._calculate_skill_match(task)
        historical_success = await self._calculate_historical_success(task)
        knowledge_coverage = await self._calculate_knowledge_coverage(task)
        
        # 新增：身体能力评估
        body_capability = await self._assess_body_capability(task)
        
        # 综合评分（调整权重）
        score = (
            0.3 * skill_match +
            0.3 * historical_success +
            0.15 * knowledge_coverage +
            0.25 * body_capability  # 新增权重
        )
        
        return CapabilityAssessment(
            score=score,
            skill_match=skill_match,
            historical_success=historical_success,
            knowledge_coverage=knowledge_coverage,
            body_capability=body_capability,  # 新增
            body_state=self.body_monitor.get_body_state()  # 新增
        )
    
    async def _assess_body_capability(self, task: Task) -> float:
        """
        评估身体能力
        
        分析任务所需的动作类型，评估执行器是否有能力完成
        """
        # 获取任务所需的动作类型
        required_actions = self._extract_required_actions(task)
        
        if not required_actions:
            return 1.0  # 不需要物理动作
        
        # 获取当前身体状态
        body_state = self.body_monitor.get_body_state()
        
        # 评估每个动作的可行性
        action_scores = []
        for action_type in required_actions:
            predicted_success = self.body_monitor.predict_execution_success(action_type)
            action_scores.append(predicted_success)
        
        # 取最低分作为身体能力评分
        body_capability = min(action_scores) if action_scores else 1.0
        
        return body_capability
    
    def _extract_required_actions(self, task: Task) -> List[str]:
        """提取任务所需的动作类型"""
        # 简单实现：基于任务描述关键词
        actions = []
        
        desc_lower = task.description.lower()
        
        if "click" in desc_lower or "点击" in desc_lower:
            actions.append("click")
        if "type" in desc_lower or "输入" in desc_lower:
            actions.append("type")
        if "scroll" in desc_lower or "滚动" in desc_lower:
            actions.append("scroll")
        if "drag" in desc_lower or "拖拽" in desc_lower:
            actions.append("drag")
        
        return actions
```

#### 1.2.3 新增配置：BodyStateConfig

**文件路径**: `src/prome/core/unified_config.py`

```python
class BodyStateConfig(BaseModel):
    """身体状态监控配置"""
    
    # 疲劳度计算
    fatigue_window: int = 50  # 疲劳度计算窗口（最近N次执行）
    fatigue_threshold: float = 0.7  # 疲劳阈值（超过则建议休息）
    
    # 状态阈值
    optimal_error_rate: float = 0.05  # 最佳状态错误率阈值
    normal_error_rate: float = 0.1    # 正常状态错误率阈值
    fatigued_error_rate: float = 0.2  # 疲劳状态错误率阈值
    degraded_error_rate: float = 0.3  # 降级状态错误率阈值
    
    # 冷却时间
    enable_auto_cooldown: bool = True  # 启用自动冷却
    max_cooldown_seconds: int = 60     # 最大冷却时间
    
    # 监控开关
    enable_body_monitoring: bool = True  # 启用身体监控
    log_body_state_changes: bool = True  # 记录状态变化
```

### 1.3 集成方案

#### 1.3.1 与 Planner 集成

```python
class Planner:
    def __init__(
        self,
        memory: UnifiedMemorySystem,
        capability_assessor: CapabilityAssessor,
        learning_trigger: LearningTrigger,
        body_monitor: BodyStateMonitor  # 新增
    ):
        self.memory = memory
        self.capability_assessor = capability_assessor
        self.learning_trigger = learning_trigger
        self.body_monitor = body_monitor
    
    async def analyze_task(self, task: Task) -> PlanResult:
        """
        分析任务（增强版）
        
        新增：考虑身体状态
        """
        # 检查是否需要休息
        if self.body_monitor.should_rest():
            cooldown = self.body_monitor.get_recommended_cooldown()
            logger.warning(f"执行器疲劳，建议休息 {cooldown} 秒")
            
            # 可以选择：
            # 1. 强制休息
            # 2. 降低预期
            # 3. 触发学习（让系统学习如何在疲劳状态下工作）
        
        # 原有能力评估
        assessment = await self.capability_assessor.assess(task)
        
        # 决策逻辑
        ...
```

#### 1.3.2 与 Actor 集成

```python
class Actor:
    def __init__(
        self,
        mouse_adapter: MouseAdapter,
        body_monitor: BodyStateMonitor  # 新增
    ):
        self.mouse = mouse_adapter
        self.body_monitor = body_monitor
    
    async def execute(self, action: Action) -> ExecutionResult:
        """
        执行动作（增强版）
        
        新增：记录执行指标
        """
        start_time = time.time()
        
        try:
            # 执行动作
            result = await self._do_execute(action)
            
            # 记录执行指标
            metrics = ExecutionMetrics(
                timestamp=datetime.now(),
                action_type=action.type,
                execution_time_ms=(time.time() - start_time) * 1000,
                success=result.success,
                error_type=result.error_type if not result.success else None,
                retry_count=result.retry_count,
                precision_score=self._calculate_precision(action, result)
            )
            
            self.body_monitor.record_execution(metrics)
            
            return result
            
        except Exception as e:
            # 记录失败
            metrics = ExecutionMetrics(
                timestamp=datetime.now(),
                action_type=action.type,
                execution_time_ms=(time.time() - start_time) * 1000,
                success=False,
                error_type=type(e).__name__,
                retry_count=0,
                precision_score=0.0
            )
            
            self.body_monitor.record_execution(metrics)
            
            raise
```

### 1.4 优点（简述）

| 优点 | 说明 |
|------|------|
| **更准确的能力评估** | 考虑执行器物理限制，评估更贴近实际 |
| **预防性维护** | 通过疲劳度监控，提前发现问题 |
| **自适应调整** | 根据身体状态自动调整策略 |
| **延长系统寿命** | 避免过度使用导致性能下降 |
| **符合现象学原理** | 承认系统的"具身性" |

### 1.5 缺点（着重分析）

#### 缺点 1：增加系统复杂度 ⚠️⚠️⚠️

**问题描述**：
- 新增 `BodyStateMonitor` 模块，增加代码量约 500+ 行
- 修改 `CapabilityAssessor`、`Planner`、`Actor` 等多个模块
- 引入新的数据结构 `ExecutionMetrics`、`BodyStateSnapshot`

**影响**：
- 维护成本增加
- 测试复杂度增加
- 新成员学习曲线变陡

**量化评估**：
```
代码复杂度增加：约 15-20%
测试用例增加：约 30-40 个
维护成本增加：约 10-15%
```

#### 缺点 2：性能开销 ⚠️⚠️⚠️

**问题描述**：
- 每次执行都需要记录指标并更新状态
- 疲劳度计算需要遍历历史记录
- 趋势计算使用线性回归，时间复杂度 O(n)

**性能测试预估**：
```
单次执行额外开销：
- 记录指标：约 0.1-0.5ms
- 更新状态：约 1-5ms（取决于历史记录长度）
- 疲劳度计算：约 2-10ms

总体影响：
- 执行延迟增加：约 5-15ms（约 5-10%）
- 内存占用增加：约 1-5MB（历史记录存储）
```

**缓解措施**：
- 异步更新状态
- 定期清理历史记录
- 缓存计算结果

#### 缺点 3：疲劳度算法可靠性存疑 ⚠️⚠️⚠️⚠️

**问题描述**：
- "疲劳度"是一个隐喻，软件系统真的会"疲劳"吗？
- 算法基于假设：执行时间增长、错误率增加、精度下降 = 疲劳
- 但这些指标可能由其他因素导致（网络延迟、目标变化、环境变化）

**潜在误判**：
```
场景 1：网络延迟导致执行时间增长
- 算法判断：疲劳度增加
- 实际原因：网络问题
- 结果：误判，系统错误地"休息"

场景 2：目标元素位置变化导致点击失败
- 算法判断：精度下降，疲劳
- 实际原因：目标移动
- 结果：误判，应该学习新策略而非休息

场景 3：系统负载高导致响应慢
- 算法判断：疲劳
- 实际原因：系统资源不足
- 结果：误判，应该等待资源而非休息
```

**根本问题**：
软件系统的"疲劳"与生物系统的疲劳本质不同。生物疲劳是生理性的，软件"疲劳"是性能下降的隐喻。用生物疲劳模型来建模软件性能下降，可能存在根本性的概念错位。

#### 缺点 4：阈值设定困难 ⚠️⚠️⚠️

**问题描述**：
- 多个阈值需要设定：疲劳阈值、错误率阈值、精度下降阈值等
- 阈值设定依赖经验，缺乏理论依据
- 不同环境、不同任务可能需要不同阈值

**阈值调优成本**：
```
需要调优的阈值：
- fatigue_threshold: 0.7（疲劳阈值）
- optimal_error_rate: 0.05（最佳状态错误率）
- normal_error_rate: 0.1（正常状态错误率）
- fatigued_error_rate: 0.2（疲劳状态错误率）
- degraded_error_rate: 0.3（降级状态错误率）

调优方法：
1. 经验设定初始值
2. 收集实际数据
3. 统计分析调整
4. A/B 测试验证

预估调优周期：4-8 周
```

#### 缺点 5：与现有架构的耦合 ⚠️⚠️

**问题描述**：
- `BodyStateMonitor` 需要与 `Actor`、`Planner`、`CapabilityAssessor` 紧密耦合
- 修改影响面广
- 可能破坏现有模块的独立性

**耦合关系图**：
```
BodyStateMonitor
    ↓
    ├── Actor（记录执行指标）
    ├── Planner（查询身体状态）
    ├── CapabilityAssessor（能力评估）
    └── UnifiedConfig（配置管理）
```

**风险**：
- 如果 `BodyStateMonitor` 出现 bug，可能影响整个执行链
- 难以独立测试和调试

#### 缺点 6：过度工程化风险 ⚠️⚠️⚠️⚠️

**问题描述**：
- 当前系统是否真的需要"身体状态监控"？
- 这是一个"锦上添花"的功能，还是"雪中送炭"的功能？
- 投入产出比是否合理？

**ROI 分析**：
```
投入：
- 开发时间：约 5-7 天
- 测试时间：约 3-5 天
- 调优时间：约 4-8 周
- 维护成本：持续

收益：
- 能力评估准确率提升：约 5-10%（预估）
- 执行成功率提升：约 3-5%（预估）
- 系统稳定性提升：难以量化

结论：
如果系统本身执行成功率已经很高（>90%），边际收益可能很小。
如果系统经常出现性能下降问题，收益可能较大。
```

**哲学反思**：
这个改进方案本身是否违背了"无为原则"？我们是否在过度干预系统的自然运行？

### 1.6 实施建议

#### 建议 1：分阶段实施

```
Phase 1: 仅实现执行指标记录
- 在 Actor 中记录 ExecutionMetrics
- 不做复杂的状态计算
- 收集数据，分析是否真的存在"疲劳"现象

Phase 2: 实现简单的状态监控
- 计算错误率、平均执行时间
- 不做复杂的疲劳度计算
- 验证简单指标是否足够

Phase 3: 完整实现（如果 Phase 1-2 验证有效）
- 实现完整的疲劳度算法
- 与能力评估集成
- 完整测试和调优
```

#### 建议 2：设置开关

```python
class BodyStateConfig(BaseModel):
    enable_body_monitoring: bool = False  # 默认关闭
    
    # 可以通过配置动态开启
```

#### 建议 3：先验证假设

在实施前，先验证"软件系统是否真的存在疲劳现象"：
1. 收集现有系统的执行指标
2. 分析是否存在执行时间增长、错误率增加的趋势
3. 如果不存在，可能不需要这个功能

---

## 方案二：增强情境感知

### 2.1 哲学依据

**佛家缘起核心观点**：
- "此有故彼有，此无故彼无"
- 能力不是独立存在的，是因缘和合而生
- 能力 = 任务 + 环境 + 技能 + 知识 + ...（多种因素共同作用）

**问题诊断**：
当前系统能力评估忽略了情境因素：
- 环境因素：屏幕分辨率、窗口位置、系统主题
- 时间因素：时间段、工作日/周末
- 用户因素：用户习惯、用户偏好
- 应用因素：目标应用类型、应用状态

### 2.2 详细架构设计

#### 2.2.1 新增模块：ContextVectorEngine（情境向量引擎）

**文件路径**: `src/prome/context/context_vector_engine.py`

**职责**:
- 收集情境信息
- 生成情境向量
- 计算情境相似度
- 匹配历史情境

**数据结构**:
```python
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from enum import Enum
import numpy as np

class ContextDimension(Enum):
    """情境维度"""
    ENVIRONMENT = "environment"    # 环境维度
    TEMPORAL = "temporal"          # 时间维度
    USER = "user"                  # 用户维度
    APPLICATION = "application"    # 应用维度
    TASK = "task"                  # 任务维度

@dataclass
class EnvironmentContext:
    """环境情境"""
    screen_resolution: tuple       # 屏幕分辨率 (width, height)
    screen_dpi: int                # 屏幕DPI
    os_type: str                   # 操作系统类型
    os_version: str                # 操作系统版本
    system_theme: str              # 系统主题 (light/dark)
    system_language: str           # 系统语言
    timezone: str                  # 时区
    network_status: str            # 网络状态 (online/offline/slow)
    system_load: float             # 系统负载 (0-1)
    available_memory_mb: int       # 可用内存
    cpu_usage: float               # CPU使用率

@dataclass
class TemporalContext:
    """时间情境"""
    timestamp: datetime            # 时间戳
    hour_of_day: int               # 一天中的小时 (0-23)
    day_of_week: int               # 一周中的天 (0-6)
    day_of_month: int              # 一月中的天 (1-31)
    month: int                     # 月份 (1-12)
    is_weekend: bool               # 是否周末
    is_working_hour: bool          # 是否工作时间
    time_period: str               # 时间段 (morning/afternoon/evening/night)

@dataclass
class UserContext:
    """用户情境"""
    user_id: str                   # 用户ID
    user_experience_level: str     # 用户经验水平 (beginner/intermediate/expert)
    user_preferences: Dict[str, Any]  # 用户偏好
    recent_tasks: List[str]        # 最近任务
    typical_work_hours: tuple      # 典型工作时间
    interaction_patterns: Dict[str, float]  # 交互模式

@dataclass
class ApplicationContext:
    """应用情境"""
    target_app: str                # 目标应用
    app_version: str               # 应用版本
    app_state: str                 # 应用状态 (active/background/minimized)
    window_title: str              # 窗口标题
    window_position: tuple         # 窗口位置 (x, y)
    window_size: tuple             # 窗口大小 (width, height)
    app_language: str              # 应用语言
    app_theme: str                 # 应用主题
    ui_framework: str              # UI框架 (win32/qt/gtk/web)

@dataclass
class TaskContext:
    """任务情境"""
    task_type: str                 # 任务类型
    task_complexity: float         # 任务复杂度 (0-1)
    task_urgency: str              # 任务紧急程度 (low/medium/high/critical)
    required_skills: List[str]     # 所需技能
    expected_duration: float       # 预期持续时间（秒）
    dependencies: List[str]        # 依赖任务

@dataclass
class ContextVector:
    """情境向量"""
    environment: EnvironmentContext
    temporal: TemporalContext
    user: UserContext
    application: ApplicationContext
    task: TaskContext
    
    # 向量化表示
    vector: np.ndarray             # 情境向量（用于相似度计算）
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "environment": self.environment.__dict__,
            "temporal": self.temporal.__dict__,
            "user": self.user.__dict__,
            "application": self.application.__dict__,
            "task": self.task.__dict__
        }
```

**核心算法**:
```python
class ContextVectorEngine:
    """情境向量引擎"""
    
    def __init__(self, config: ContextConfig):
        self.config = config
        self.context_history: List[ContextVector] = []
        self.vector_dimension = config.vector_dimension  # 向量维度
        
        # 向量化器
        self.environment_encoder = EnvironmentEncoder()
        self.temporal_encoder = TemporalEncoder()
        self.user_encoder = UserEncoder()
        self.application_encoder = ApplicationEncoder()
        self.task_encoder = TaskEncoder()
    
    async def capture_context(self, task: Task) -> ContextVector:
        """
        捕获当前情境
        """
        # 收集各维度情境
        environment = await self._capture_environment()
        temporal = await self._capture_temporal()
        user = await self._capture_user()
        application = await self._capture_application(task)
        task_context = await self._capture_task_context(task)
        
        # 生成情境向量
        vector = await self._vectorize(
            environment, temporal, user, application, task_context
        )
        
        context = ContextVector(
            environment=environment,
            temporal=temporal,
            user=user,
            application=application,
            task=task_context,
            vector=vector
        )
        
        # 保存到历史
        self.context_history.append(context)
        if len(self.context_history) > 10000:
            self.context_history = self.context_history[-10000:]
        
        return context
    
    async def _capture_environment(self) -> EnvironmentContext:
        """捕获环境情境"""
        import platform
        import psutil
        
        return EnvironmentContext(
            screen_resolution=self._get_screen_resolution(),
            screen_dpi=self._get_screen_dpi(),
            os_type=platform.system(),
            os_version=platform.version(),
            system_theme=self._get_system_theme(),
            system_language=self._get_system_language(),
            timezone=self._get_timezone(),
            network_status=self._get_network_status(),
            system_load=psutil.cpu_percent() / 100,
            available_memory_mb=psutil.virtual_memory().available // (1024 * 1024),
            cpu_usage=psutil.cpu_percent()
        )
    
    async def _capture_temporal(self) -> TemporalContext:
        """捕获时间情境"""
        now = datetime.now()
        
        hour = now.hour
        day_of_week = now.weekday()
        
        return TemporalContext(
            timestamp=now,
            hour_of_day=hour,
            day_of_week=day_of_week,
            day_of_month=now.day,
            month=now.month,
            is_weekend=day_of_week >= 5,
            is_working_hour=9 <= hour < 18,
            time_period=self._get_time_period(hour)
        )
    
    async def _capture_user(self) -> UserContext:
        """捕获用户情境"""
        # 从用户配置或历史行为中推断
        return UserContext(
            user_id=self.config.user_id,
            user_experience_level=self._infer_experience_level(),
            user_preferences=self._get_user_preferences(),
            recent_tasks=self._get_recent_tasks(),
            typical_work_hours=self._get_typical_work_hours(),
            interaction_patterns=self._get_interaction_patterns()
        )
    
    async def _capture_application(self, task: Task) -> ApplicationContext:
        """捕获应用情境"""
        # 从任务描述或屏幕分析中推断
        return ApplicationContext(
            target_app=self._infer_target_app(task),
            app_version=self._get_app_version(),
            app_state=self._get_app_state(),
            window_title=self._get_window_title(),
            window_position=self._get_window_position(),
            window_size=self._get_window_size(),
            app_language=self._get_app_language(),
            app_theme=self._get_app_theme(),
            ui_framework=self._infer_ui_framework()
        )
    
    async def _capture_task_context(self, task: Task) -> TaskContext:
        """捕获任务情境"""
        return TaskContext(
            task_type=self._classify_task_type(task),
            task_complexity=self._estimate_complexity(task),
            task_urgency=self._estimate_urgency(task),
            required_skills=self._extract_required_skills(task),
            expected_duration=self._estimate_duration(task),
            dependencies=self._extract_dependencies(task)
        )
    
    async def _vectorize(
        self,
        environment: EnvironmentContext,
        temporal: TemporalContext,
        user: UserContext,
        application: ApplicationContext,
        task: TaskContext
    ) -> np.ndarray:
        """
        将情境转换为向量
        
        使用编码器将各维度情境编码为向量，然后拼接
        """
        # 编码各维度
        env_vec = self.environment_encoder.encode(environment)
        temp_vec = self.temporal_encoder.encode(temporal)
        user_vec = self.user_encoder.encode(user)
        app_vec = self.application_encoder.encode(application)
        task_vec = self.task_encoder.encode(task)
        
        # 拼接
        vector = np.concatenate([env_vec, temp_vec, user_vec, app_vec, task_vec])
        
        # 归一化
        vector = vector / np.linalg.norm(vector)
        
        return vector
    
    def calculate_similarity(self, vec1: ContextVector, vec2: ContextVector) -> float:
        """计算情境相似度（余弦相似度）"""
        similarity = np.dot(vec1.vector, vec2.vector)
        return float(similarity)
    
    def find_similar_contexts(
        self,
        current: ContextVector,
        top_k: int = 10
    ) -> List[tuple]:
        """
        查找相似的历史情境
        
        返回：[(context, similarity), ...]
        """
        similarities = []
        
        for historical in self.context_history:
            sim = self.calculate_similarity(current, historical)
            similarities.append((historical, sim))
        
        # 排序
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:top_k]
    
    def get_context_aware_capability_score(
        self,
        task: Task,
        base_score: float
    ) -> float:
        """
        获取情境感知的能力评分
        
        基于历史相似情境的成功率调整基础评分
        """
        # 捕获当前情境
        current_context = await self.capture_context(task)
        
        # 查找相似情境
        similar_contexts = self.find_similar_contexts(current_context, top_k=20)
        
        if not similar_contexts:
            return base_score
        
        # 计算加权平均成功率
        total_weight = 0
        weighted_success = 0
        
        for context, similarity in similar_contexts:
            # 获取该情境下的历史成功率
            success_rate = self._get_historical_success_rate(context)
            
            # 相似度作为权重
            weight = similarity
            weighted_success += success_rate * weight
            total_weight += weight
        
        if total_weight == 0:
            return base_score
        
        context_aware_rate = weighted_success / total_weight
        
        # 融合基础评分和情境评分
        final_score = 0.6 * base_score + 0.4 * context_aware_rate
        
        return final_score
```

#### 2.2.2 编码器实现

**文件路径**: `src/prome/context/encoders.py`

```python
class EnvironmentEncoder:
    """环境情境编码器"""
    
    def __init__(self, dimension: int = 32):
        self.dimension = dimension
    
    def encode(self, context: EnvironmentContext) -> np.ndarray:
        """
        编码环境情境
        
        特征：
        - 屏幕分辨率（归一化）
        - DPI（归一化）
        - 系统负载
        - 可用内存（归一化）
        - CPU使用率
        - 网络状态（one-hot）
        - 系统主题（one-hot）
        """
        features = []
        
        # 屏幕分辨率（归一化到 0-1）
        max_resolution = 3840  # 4K
        resolution_norm = (context.screen_resolution[0] * context.screen_resolution[1]) / (max_resolution * max_resolution)
        features.append(resolution_norm)
        
        # DPI（归一化）
        max_dpi = 300
        dpi_norm = context.screen_dpi / max_dpi
        features.append(dpi_norm)
        
        # 系统负载
        features.append(context.system_load)
        
        # 可用内存（归一化）
        max_memory = 16384  # 16GB
        memory_norm = context.available_memory_mb / max_memory
        features.append(memory_norm)
        
        # CPU使用率
        features.append(context.cpu_usage)
        
        # 网络状态（one-hot）
        network_onehot = [0, 0, 0]
        if context.network_status == "online":
            network_onehot[0] = 1
        elif context.network_status == "offline":
            network_onehot[1] = 1
        else:  # slow
            network_onehot[2] = 1
        features.extend(network_onehot)
        
        # 系统主题（one-hot）
        theme_onehot = [1, 0] if context.system_theme == "light" else [0, 1]
        features.extend(theme_onehot)
        
        # 填充到目标维度
        while len(features) < self.dimension:
            features.append(0)
        
        return np.array(features[:self.dimension], dtype=np.float32)


class TemporalEncoder:
    """时间情境编码器"""
    
    def __init__(self, dimension: int = 16):
        self.dimension = dimension
    
    def encode(self, context: TemporalContext) -> np.ndarray:
        """
        编码时间情境
        
        特征：
        - 小时（周期性编码：sin/cos）
        - 星期（周期性编码：sin/cos）
        - 是否周末
        - 是否工作时间
        - 时间段（one-hot）
        """
        features = []
        
        # 小时（周期性编码）
        hour_sin = np.sin(2 * np.pi * context.hour_of_day / 24)
        hour_cos = np.cos(2 * np.pi * context.hour_of_day / 24)
        features.extend([hour_sin, hour_cos])
        
        # 星期（周期性编码）
        day_sin = np.sin(2 * np.pi * context.day_of_week / 7)
        day_cos = np.cos(2 * np.pi * context.day_of_week / 7)
        features.extend([day_sin, day_cos])
        
        # 是否周末
        features.append(1 if context.is_weekend else 0)
        
        # 是否工作时间
        features.append(1 if context.is_working_hour else 0)
        
        # 时间段（one-hot）
        period_map = {"morning": 0, "afternoon": 1, "evening": 2, "night": 3}
        period_onehot = [0, 0, 0, 0]
        period_onehot[period_map.get(context.time_period, 0)] = 1
        features.extend(period_onehot)
        
        # 填充
        while len(features) < self.dimension:
            features.append(0)
        
        return np.array(features[:self.dimension], dtype=np.float32)


class UserEncoder:
    """用户情境编码器"""
    
    def __init__(self, dimension: int = 16):
        self.dimension = dimension
    
    def encode(self, context: UserContext) -> np.ndarray:
        """
        编码用户情境
        
        特征：
        - 经验水平（one-hot）
        - 用户偏好（嵌入）
        - 交互模式（统计特征）
        """
        features = []
        
        # 经验水平（one-hot）
        level_map = {"beginner": 0, "intermediate": 1, "expert": 2}
        level_onehot = [0, 0, 0]
        level_onehot[level_map.get(context.user_experience_level, 1)] = 1
        features.extend(level_onehot)
        
        # 用户偏好（简化：取前几个关键偏好）
        # 实际实现中可以使用嵌入模型
        preferences = context.user_preferences
        if "preferred_speed" in preferences:
            features.append(preferences["preferred_speed"])
        else:
            features.append(0.5)
        
        # 交互模式（取几个关键指标）
        patterns = context.interaction_patterns
        features.append(patterns.get("click_frequency", 0.5))
        features.append(patterns.get("typing_speed", 0.5))
        
        # 填充
        while len(features) < self.dimension:
            features.append(0)
        
        return np.array(features[:self.dimension], dtype=np.float32)


class ApplicationEncoder:
    """应用情境编码器"""
    
    def __init__(self, dimension: int = 32):
        self.dimension = dimension
        self.app_embedding = {}  # 应用名称到嵌入的映射
    
    def encode(self, context: ApplicationContext) -> np.ndarray:
        """
        编码应用情境
        
        特征：
        - 应用类型（嵌入）
        - 窗口位置（归一化）
        - 窗口大小（归一化）
        - UI框架（one-hot）
        - 应用状态（one-hot）
        """
        features = []
        
        # 应用嵌入（简化：使用 one-hot 或预训练嵌入）
        app_embedding = self._get_app_embedding(context.target_app)
        features.extend(app_embedding[:8])  # 取前8维
        
        # 窗口位置（归一化）
        max_pos = 3840
        pos_x_norm = context.window_position[0] / max_pos
        pos_y_norm = context.window_position[1] / max_pos
        features.extend([pos_x_norm, pos_y_norm])
        
        # 窗口大小（归一化）
        max_size = 3840
        size_w_norm = context.window_size[0] / max_size
        size_h_norm = context.window_size[1] / max_size
        features.extend([size_w_norm, size_h_norm])
        
        # UI框架（one-hot）
        framework_map = {"win32": 0, "qt": 1, "gtk": 2, "web": 3, "unknown": 4}
        framework_onehot = [0, 0, 0, 0, 0]
        framework_onehot[framework_map.get(context.ui_framework, 4)] = 1
        features.extend(framework_onehot)
        
        # 应用状态（one-hot）
        state_map = {"active": 0, "background": 1, "minimized": 2}
        state_onehot = [0, 0, 0]
        state_onehot[state_map.get(context.app_state, 0)] = 1
        features.extend(state_onehot)
        
        # 填充
        while len(features) < self.dimension:
            features.append(0)
        
        return np.array(features[:self.dimension], dtype=np.float32)
    
    def _get_app_embedding(self, app_name: str) -> np.ndarray:
        """获取应用嵌入"""
        if app_name in self.app_embedding:
            return self.app_embedding[app_name]
        
        # 简化实现：使用哈希生成伪嵌入
        # 实际实现中可以使用预训练的嵌入模型
        hash_val = hash(app_name)
        np.random.seed(hash_val % (2**32))
        embedding = np.random.randn(16).astype(np.float32)
        embedding = embedding / np.linalg.norm(embedding)
        
        self.app_embedding[app_name] = embedding
        return embedding


class TaskEncoder:
    """任务情境编码器"""
    
    def __init__(self, dimension: int = 16):
        self.dimension = dimension
    
    def encode(self, context: TaskContext) -> np.ndarray:
        """
        编码任务情境
        
        特征：
        - 任务类型（嵌入）
        - 任务复杂度
        - 任务紧急程度（one-hot）
        - 预期持续时间（归一化）
        """
        features = []
        
        # 任务类型嵌入
        type_embedding = self._get_task_type_embedding(context.task_type)
        features.extend(type_embedding[:4])
        
        # 任务复杂度
        features.append(context.task_complexity)
        
        # 任务紧急程度（one-hot）
        urgency_map = {"low": 0, "medium": 1, "high": 2, "critical": 3}
        urgency_onehot = [0, 0, 0, 0]
        urgency_onehot[urgency_map.get(context.task_urgency, 1)] = 1
        features.extend(urgency_onehot)
        
        # 预期持续时间（归一化）
        max_duration = 3600  # 1小时
        duration_norm = min(context.expected_duration / max_duration, 1.0)
        features.append(duration_norm)
        
        # 填充
        while len(features) < self.dimension:
            features.append(0)
        
        return np.array(features[:self.dimension], dtype=np.float32)
    
    def _get_task_type_embedding(self, task_type: str) -> np.ndarray:
        """获取任务类型嵌入"""
        # 简化实现
        type_map = {
            "click": [1, 0, 0, 0],
            "type": [0, 1, 0, 0],
            "scroll": [0, 0, 1, 0],
            "navigate": [0, 0, 0, 1]
        }
        return type_map.get(task_type, [0.5, 0.5, 0.5, 0.5])
```

### 2.3 优点（简述）

| 优点 | 说明 |
|------|------|
| **更准确的能力评估** | 考虑情境因素，评估更全面 |
| **情境感知决策** | 基于相似情境做决策 |
| **个性化适应** | 根据用户情境调整策略 |
| **时间感知** | 考虑时间因素对任务的影响 |
| **符合缘起原理** | 承认能力的因缘和合性 |

### 2.4 缺点（着重分析）

#### 缺点 1：维度灾难 ⚠️⚠️⚠️⚠️⚠️

**问题描述**：
- 情境向量维度高：环境(32) + 时间(16) + 用户(16) + 应用(32) + 任务(16) = 112 维
- 高维向量导致相似度计算不可靠（维度诅咒）
- 需要大量历史数据才能有效学习

**数学分析**：
```
余弦相似度在高维空间的问题：
- 当维度 d → ∞ 时，随机向量的余弦相似度趋近于 0
- 高维空间中，"相似"和"不相似"的区分度降低
- 需要指数级的数据量才能有效覆盖空间

数据需求估算：
- 假设每个维度取 2 个值（二值化）
- 总状态空间：2^112 ≈ 5×10^33
- 实际可收集数据：< 10^6
- 覆盖率：< 10^-27（几乎为 0）
```

**缓解措施**：
- 降维（PCA、t-SNE、UMAP）
- 特征选择
- 分层情境匹配

#### 缺点 2：情境信息获取困难 ⚠️⚠️⚠️⚠️

**问题描述**：
- 很多情境信息难以获取或不可靠
- 用户偏好、用户经验水平需要推断
- 应用类型、UI框架需要识别

**具体困难**：
```
环境情境：
- 屏幕分辨率：容易获取 ✅
- 系统主题：可能需要特殊权限 ⚠️
- 网络状态：需要持续监控 ⚠️

用户情境：
- 用户ID：需要用户登录 ⚠️
- 用户经验水平：需要推断 ⚠️⚠️
- 用户偏好：需要长期收集 ⚠️⚠️⚠️

应用情境：
- 目标应用：需要窗口分析 ⚠️⚠️
- UI框架：难以准确识别 ⚠️⚠️⚠️
- 应用版本：需要特殊方法获取 ⚠️⚠️

任务情境：
- 任务复杂度：需要估算 ⚠️
- 任务紧急程度：需要用户输入 ⚠️
- 依赖关系：需要分析 ⚠️⚠️
```

#### 缺点 3：情境相似度定义模糊 ⚠️⚠️⚠️⚠️

**问题描述**：
- 什么是"相似情境"？
- 不同维度的重要性不同
- 某些维度可能无关

**例子**：
```
情境 A：
- 屏幕：1920x1080
- 时间：上午 10 点
- 用户：新手
- 应用：Chrome
- 任务：点击按钮

情境 B：
- 屏幕：2560x1440
- 时间：上午 10 点
- 用户：新手
- 应用：Chrome
- 任务：点击按钮

问题：这两个情境相似吗？
- 屏幕分辨率不同 → 向量距离较远
- 但对"点击按钮"任务，屏幕分辨率可能无关
- 如何定义"任务相关的相似度"？
```

**根本问题**：
情境相似度应该是**任务相关的**，而非通用的。但这需要知道哪些情境因素对哪些任务重要，这本身就是一个学习问题。

#### 缺点 4：冷启动问题 ⚠️⚠️⚠️⚠️

**问题描述**：
- 新系统没有历史情境数据
- 新用户没有用户画像
- 新应用没有应用嵌入

**影响**：
```
冷启动期间：
- 无法找到相似情境
- 情境感知能力无法发挥作用
- 可能比不考虑情境更差

解决方案：
1. 使用默认情境向量
2. 使用迁移学习
3. 主动收集数据

但这些都增加了复杂度
```

#### 缺点 5：计算开销大 ⚠️⚠️⚠️

**问题描述**：
- 情境捕获需要多个系统调用
- 向量化需要编码计算
- 相似度计算需要遍历历史

**性能估算**：
```
单次情境捕获：
- 环境捕获：约 10-50ms（系统调用）
- 时间捕获：约 1ms
- 用户捕获：约 5-20ms（查询历史）
- 应用捕获：约 10-50ms（窗口分析）
- 任务捕获：约 5-20ms（分析）

总计：约 30-140ms

相似度计算：
- 假设历史记录 10000 条
- 每次计算：10000 次向量点积
- 时间：约 50-200ms

总体影响：
- 每次任务评估增加约 100-300ms
- 对实时性要求高的场景不友好
```

#### 缺点 6：情境漂移问题 ⚠️⚠️⚠️

**问题描述**：
- 情境是动态变化的
- 用户偏好会改变
- 应用会更新
- 系统环境会变化

**影响**：
```
情境漂移导致：
- 历史情境数据失效
- 相似度匹配不准确
- 需要持续更新情境模型

解决方案：
1. 设置历史数据过期时间
2. 加权衰减（近期数据权重更高）
3. 持续学习

但这些又增加了复杂度
```

#### 缺点 7：过度工程化风险（再次出现）⚠️⚠️⚠️⚠️⚠️

**问题描述**：
- 情境感知真的是必需的吗？
- 当前系统的主要瓶颈是情境感知不足吗？
- 投入产出比是否合理？

**ROI 分析**：
```
投入：
- 开发时间：约 10-15 天
- 测试时间：约 5-10 天
- 数据收集时间：约 4-8 周
- 调优时间：约 8-12 周
- 维护成本：持续

收益：
- 能力评估准确率提升：约 5-15%（预估，不确定）
- 任务成功率提升：约 3-8%（预估，不确定）
- 用户体验提升：难以量化

风险：
- 可能发现情境因素影响不大
- 可能发现数据不足以支撑
- 可能发现性能开销不可接受
```

**哲学反思**：
这个改进方案是否违背了"缘起"的本意？"缘起"强调因缘和合，但也强调"空性"——不要执着于任何固定的模式。我们是否在过度执着于"情境"这个概念？

### 2.5 实施建议

#### 建议 1：简化情境维度

```
Phase 1: 仅考虑关键情境
- 时间情境（时间段、是否工作时间）
- 应用情境（目标应用类型）
- 任务情境（任务类型、复杂度）

忽略：
- 用户情境（太复杂）
- 详细环境情境（影响小）
```

#### 建议 2：使用分层匹配

```
分层匹配策略：
1. 先按任务类型分组
2. 在同组内按应用类型筛选
3. 在筛选结果中计算向量相似度

减少计算量，提高准确性
```

#### 建议 3：先验证假设

```
在实施前，先验证：
1. 情境因素是否真的影响任务成功率？
2. 不同情境下的成功率差异有多大？
3. 相似情境的成功率是否相似？

如果差异不大，可能不需要情境感知
```

---

## 方案三：增强自我认知

### 3.1 哲学依据

**认识论核心观点**：
- 苏格拉底："我知道我一无所知"
- 康德：认识有其界限
- 系统应认识自己的局限

**问题诊断**：
当前系统缺乏"知道自己不知道"的能力：
- 无法识别能力边界
- 无法量化不确定性
- 盲目自信或过度谨慎

### 3.2 详细架构设计

#### 3.2.1 新增模块：UncertaintyQuantifier（不确定性量化器）

**文件路径**: `src/prome/cognition/uncertainty_quantifier.py`

**职责**:
- 量化能力评估的不确定性
- 识别能力边界
- 提供"知道自己不知道"的能力

**数据结构**:
```python
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from enum import Enum
import numpy as np

class UncertaintyType(Enum):
    """不确定性类型"""
    ALEATORY = "aleatory"      # 偶然不确定性（数据噪声）
    EPISTEMIC = "epistemic"    # 认知不确定性（知识不足）
    MODEL = "model"            # 模型不确定性
    DATA = "data"              # 数据不确定性

@dataclass
class UncertaintyEstimate:
    """不确定性估计"""
    total_uncertainty: float           # 总不确定性 (0-1)
    aleatory_uncertainty: float        # 偶然不确定性
    epistemic_uncertainty: float       # 认知不确定性
    model_uncertainty: float           # 模型不确定性
    data_uncertainty: float            # 数据不确定性
    
    confidence_interval: Tuple[float, float]  # 置信区间
    prediction_variance: float         # 预测方差
    
    # 不确定性来源
    uncertainty_sources: List[str]     # 不确定性来源列表
    
    # 建议
    recommendation: str                # 建议（学习/执行/询问用户）

@dataclass
class CapabilityBoundary:
    """能力边界"""
    boundary_type: str                 # 边界类型
    description: str                   # 边界描述
    confidence: float                  # 边界置信度
    examples: List[str]                # 边界示例
    
    # 边界内的能力
    inside_capabilities: List[str]
    
    # 边界外的能力
    outside_capabilities: List[str]

@dataclass
class SelfKnowledge:
    """自我知识"""
    known_capabilities: List[str]      # 已知能力
    unknown_capabilities: List[str]    # 未知能力
    uncertain_capabilities: List[str]  # 不确定能力
    
    capability_boundaries: List[CapabilityBoundary]  # 能力边界
    
    confidence_distribution: Dict[str, float]  # 各能力的置信度
    
    # 元认知状态
    metacognitive_state: str           # confident/exploratory/cautious/uncertain
```

**核心算法**:
```python
class UncertaintyQuantifier:
    """不确定性量化器"""
    
    def __init__(self, config: UncertaintyConfig):
        self.config = config
        self.capability_history: Dict[str, List[float]] = {}  # 能力历史记录
        self.prediction_errors: List[float] = []  # 预测误差历史
    
    def quantify_uncertainty(
        self,
        capability_assessment: CapabilityAssessment
    ) -> UncertaintyEstimate:
        """
        量化不确定性
        
        使用多种方法估计不确定性
        """
        # 1. 数据不确定性（基于历史数据量）
        data_uncertainty = self._estimate_data_uncertainty(
            capability_assessment
        )
        
        # 2. 模型不确定性（基于模型置信度）
        model_uncertainty = self._estimate_model_uncertainty(
            capability_assessment
        )
        
        # 3. 偶然不确定性（基于数据噪声）
        aleatory_uncertainty = self._estimate_aleatory_uncertainty(
            capability_assessment
        )
        
        # 4. 认知不确定性（基于知识覆盖度）
        epistemic_uncertainty = self._estimate_epistemic_uncertainty(
            capability_assessment
        )
        
        # 总不确定性
        total_uncertainty = self._combine_uncertainties(
            data_uncertainty,
            model_uncertainty,
            aleatory_uncertainty,
            epistemic_uncertainty
        )
        
        # 置信区间
        confidence_interval = self._calculate_confidence_interval(
            capability_assessment.score,
            total_uncertainty
        )
        
        # 不确定性来源
        sources = self._identify_uncertainty_sources(
            data_uncertainty,
            model_uncertainty,
            aleatory_uncertainty,
            epistemic_uncertainty
        )
        
        # 建议
        recommendation = self._generate_recommendation(total_uncertainty)
        
        return UncertaintyEstimate(
            total_uncertainty=total_uncertainty,
            aleatory_uncertainty=aleatory_uncertainty,
            epistemic_uncertainty=epistemic_uncertainty,
            model_uncertainty=model_uncertainty,
            data_uncertainty=data_uncertainty,
            confidence_interval=confidence_interval,
            prediction_variance=total_uncertainty ** 2,
            uncertainty_sources=sources,
            recommendation=recommendation
        )
    
    def _estimate_data_uncertainty(
        self,
        assessment: CapabilityAssessment
    ) -> float:
        """
        估计数据不确定性
        
        基于历史数据量估计不确定性
        数据越多，不确定性越低
        """
        # 获取相关任务的历史数据量
        task_type = assessment.task_type
        historical_count = len(self.capability_history.get(task_type, []))
        
        # 使用对数衰减
        # 数据量 0 → 不确定性 1.0
        # 数据量 100 → 不确定性 0.5
        # 数据量 1000 → 不确定性 0.3
        if historical_count == 0:
            return 1.0
        
        uncertainty = 1.0 / (1.0 + np.log(historical_count + 1))
        
        return min(1.0, uncertainty)
    
    def _estimate_model_uncertainty(
        self,
        assessment: CapabilityAssessment
    ) -> float:
        """
        估计模型不确定性
        
        基于模型预测的一致性估计不确定性
        """
        # 使用历史预测误差估计
        if not self.prediction_errors:
            return 0.5  # 没有历史数据，默认中等不确定性
        
        # 计算预测误差的方差
        error_variance = np.var(self.prediction_errors)
        
        # 归一化到 0-1
        model_uncertainty = min(1.0, error_variance * 2)
        
        return model_uncertainty
    
    def _estimate_aleatory_uncertainty(
        self,
        assessment: CapabilityAssessment
    ) -> float:
        """
        估计偶然不确定性
        
        基于历史成功率的波动估计
        """
        task_type = assessment.task_type
        history = self.capability_history.get(task_type, [])
        
        if len(history) < 5:
            return 0.5  # 数据不足，默认中等不确定性
        
        # 计算历史成功率的方差
        variance = np.var(history)
        
        # 归一化
        aleatory_uncertainty = min(1.0, variance * 4)
        
        return aleatory_uncertainty
    
    def _estimate_epistemic_uncertainty(
        self,
        assessment: CapabilityAssessment
    ) -> float:
        """
        估计认知不确定性
        
        基于知识覆盖度估计
        """
        # 知识覆盖度低 → 认知不确定性高
        knowledge_coverage = assessment.knowledge_coverage
        
        epistemic_uncertainty = 1.0 - knowledge_coverage
        
        return epistemic_uncertainty
    
    def _combine_uncertainties(
        self,
        data: float,
        model: float,
        aleatory: float,
        epistemic: float
    ) -> float:
        """
        综合不确定性
        
        使用加权平均
        """
        weights = self.config.uncertainty_weights
        
        total = (
            weights["data"] * data +
            weights["model"] * model +
            weights["aleatory"] * aleatory +
            weights["epistemic"] * epistemic
        )
        
        return min(1.0, total)
    
    def _calculate_confidence_interval(
        self,
        estimate: float,
        uncertainty: float
    ) -> Tuple[float, float]:
        """
        计算置信区间
        
        假设正态分布，使用 95% 置信区间
        """
        # 标准差 = 不确定性
        std = uncertainty
        
        # 95% 置信区间 = estimate ± 1.96 * std
        lower = max(0.0, estimate - 1.96 * std)
        upper = min(1.0, estimate + 1.96 * std)
        
        return (lower, upper)
    
    def _identify_uncertainty_sources(
        self,
        data: float,
        model: float,
        aleatory: float,
        epistemic: float
    ) -> List[str]:
        """识别主要不确定性来源"""
        sources = []
        
        threshold = self.config.source_threshold
        
        if data > threshold:
            sources.append(f"数据不足（不确定性：{data:.2f}）")
        if model > threshold:
            sources.append(f"模型不确定性（不确定性：{model:.2f}）")
        if aleatory > threshold:
            sources.append(f"任务固有难度（不确定性：{aleatory:.2f}）")
        if epistemic > threshold:
            sources.append(f"知识覆盖不足（不确定性：{epistemic:.2f}）")
        
        return sources
    
    def _generate_recommendation(self, uncertainty: float) -> str:
        """生成建议"""
        if uncertainty < 0.2:
            return "直接执行"
        elif uncertainty < 0.4:
            return "谨慎执行，准备回退方案"
        elif uncertainty < 0.6:
            return "建议先学习相关知识"
        elif uncertainty < 0.8:
            return "强烈建议学习或询问用户"
        else:
            return "能力边界外，必须学习或询问用户"
    
    def record_outcome(
        self,
        task_type: str,
        predicted_score: float,
        actual_success: bool
    ):
        """记录实际结果，用于校准不确定性估计"""
        # 记录历史
        if task_type not in self.capability_history:
            self.capability_history[task_type] = []
        
        self.capability_history[task_type].append(1.0 if actual_success else 0.0)
        
        # 记录预测误差
        actual_score = 1.0 if actual_success else 0.0
        error = abs(predicted_score - actual_score)
        self.prediction_errors.append(error)
        
        # 保持历史在合理范围
        if len(self.prediction_errors) > 1000:
            self.prediction_errors = self.prediction_errors[-1000:]
    
    def identify_capability_boundary(
        self,
        task_type: str
    ) -> Optional[CapabilityBoundary]:
        """
        识别能力边界
        
        分析历史数据，找出系统能力的边界
        """
        history = self.capability_history.get(task_type, [])
        
        if len(history) < 10:
            return None
        
        # 计算成功率
        success_rate = np.mean(history)
        
        # 计算波动
        variance = np.var(history)
        
        # 判断边界
        if success_rate < 0.3:
            # 成功率很低，这是能力边界外
            return CapabilityBoundary(
                boundary_type="hard_limit",
                description=f"任务类型 '{task_type}' 成功率仅 {success_rate:.1%}，超出能力边界",
                confidence=0.8,
                examples=[],
                inside_capabilities=[],
                outside_capabilities=[task_type]
            )
        elif variance > 0.2:
            # 波动很大，这是能力边界附近
            return CapabilityBoundary(
                boundary_type="soft_limit",
                description=f"任务类型 '{task_type}' 成功率波动大（方差 {variance:.2f}），处于能力边界",
                confidence=0.6,
                examples=[],
                inside_capabilities=[],
                outside_capabilities=[]
            )
        
        return None
    
    def get_self_knowledge(self) -> SelfKnowledge:
        """
        获取自我知识
        
        总结系统的能力认知
        """
        known = []
        unknown = []
        uncertain = []
        boundaries = []
        
        for task_type, history in self.capability_history.items():
            if len(history) < 5:
                unknown.append(task_type)
                continue
            
            success_rate = np.mean(history)
            variance = np.var(history)
            
            if success_rate > 0.8 and variance < 0.1:
                known.append(task_type)
            elif success_rate < 0.3:
                unknown.append(task_type)
                boundary = self.identify_capability_boundary(task_type)
                if boundary:
                    boundaries.append(boundary)
            else:
                uncertain.append(task_type)
        
        # 确定元认知状态
        if len(known) > len(unknown) * 2:
            state = "confident"
        elif len(unknown) > len(known) * 2:
            state = "uncertain"
        elif len(uncertain) > len(known):
            state = "cautious"
        else:
            state = "exploratory"
        
        # 计算各能力的置信度
        confidence_dist = {}
        for task_type, history in self.capability_history.items():
            if len(history) >= 5:
                confidence_dist[task_type] = np.mean(history)
        
        return SelfKnowledge(
            known_capabilities=known,
            unknown_capabilities=unknown,
            uncertain_capabilities=uncertain,
            capability_boundaries=boundaries,
            confidence_distribution=confidence_dist,
            metacognitive_state=state
        )
```

#### 3.2.2 新增模块：MetaCognitiveReporter（元认知报告器）

**文件路径**: `src/prome/cognition/metacognitive_reporter.py`

```python
class MetaCognitiveReporter:
    """元认知报告器"""
    
    def __init__(self, uncertainty_quantifier: UncertaintyQuantifier):
        self.quantifier = uncertainty_quantifier
    
    def generate_report(self) -> str:
        """生成元认知报告"""
        self_knowledge = self.quantifier.get_self_knowledge()
        
        report = []
        report.append("=" * 60)
        report.append("系统自我认知报告")
        report.append("=" * 60)
        report.append("")
        
        # 元认知状态
        report.append(f"当前状态：{self_knowledge.metacognitive_state}")
        report.append("")
        
        # 已知能力
        report.append(f"已知能力（{len(self_knowledge.known_capabilities)} 项）：")
        for cap in self_knowledge.known_capabilities[:10]:
            conf = self_knowledge.confidence_distribution.get(cap, 0)
            report.append(f"  - {cap}（置信度：{conf:.1%}）")
        report.append("")
        
        # 不确定能力
        report.append(f"不确定能力（{len(self_knowledge.uncertain_capabilities)} 项）：")
        for cap in self_knowledge.uncertain_capabilities[:10]:
            conf = self_knowledge.confidence_distribution.get(cap, 0)
            report.append(f"  - {cap}（置信度：{conf:.1%}）")
        report.append("")
        
        # 未知能力
        report.append(f"未知能力（{len(self_knowledge.unknown_capabilities)} 项）：")
        for cap in self_knowledge.unknown_capabilities[:10]:
            report.append(f"  - {cap}")
        report.append("")
        
        # 能力边界
        report.append(f"能力边界（{len(self_knowledge.capability_boundaries)} 个）：")
        for boundary in self_knowledge.capability_boundaries:
            report.append(f"  - {boundary.boundary_type}: {boundary.description}")
        report.append("")
        
        report.append("=" * 60)
        
        return "\n".join(report)
    
    def answer_question(self, question: str) -> str:
        """
        回答关于自我的问题
        
        实现"知道自己知道什么"
        """
        self_knowledge = self.quantifier.get_self_knowledge()
        
        question_lower = question.lower()
        
        if "能做什么" in question_lower or "能力" in question_lower:
            return f"我能完成 {len(self_knowledge.known_capabilities)} 类任务，包括：{', '.join(self_knowledge.known_capabilities[:5])}"
        
        elif "不能做什么" in question_lower or "边界" in question_lower:
            if self_knowledge.capability_boundaries:
                boundaries = [b.description for b in self_knowledge.capability_boundaries[:3]]
                return f"我的能力边界包括：{'; '.join(boundaries)}"
            else:
                return "我目前没有明确的能力边界"
        
        elif "不确定" in question_lower:
            return f"我对 {len(self_knowledge.uncertain_capabilities)} 类任务不确定，包括：{', '.join(self_knowledge.uncertain_capabilities[:5])}"
        
        elif "状态" in question_lower:
            return f"我当前的元认知状态是：{self_knowledge.metacognitive_state}"
        
        else:
            return "我不太理解你的问题，请问我关于能力、边界或不确定性的问题"
```

### 3.3 优点（简述）

| 优点 | 说明 |
|------|------|
| **更可靠的决策** | 基于不确定性做决策，避免盲目自信 |
| **能力边界识别** | 明确知道自己能做什么、不能做什么 |
| **自适应学习** | 高不确定性时触发学习 |
| **用户信任** | 承认不确定性，增加用户信任 |
| **符合认识论原理** | 承认认识的局限性 |

### 3.4 缺点（着重分析）

#### 缺点 1：不确定性量化的可靠性问题 ⚠️⚠️⚠️⚠️⚠️

**问题描述**：
- 不确定性量化本身就是一个估计
- "估计的不确定性"有多可靠？
- 可能出现"错误地认为自己知道"或"错误地认为自己不知道"

**数学问题**：
```
递归困境：
- 我们估计能力评分的不确定性
- 但估计本身也有不确定性
- 那不确定性估计的不确定性呢？
- 无限递归...

实际影响：
- 系统可能过度自信（低估不确定性）
- 系统可能过度谨慎（高估不确定性）
- 校准困难
```

#### 缺点 2：不确定性阈值设定困难 ⚠️⚠️⚠️⚠️

**问题描述**：
- 什么程度的不确定性应该触发学习？
- 什么程度的不确定性应该询问用户？
- 阈值设定依赖经验

**阈值困境**：
```
阈值太低（如 0.3）：
- 系统频繁触发学习
- 效率低下
- 用户体验差

阈值太高（如 0.7）：
- 系统盲目执行
- 失败率高
- 用户信任度下降

最佳阈值：
- 因任务而异
- 因用户而异
- 需要持续调优
```

#### 缺点 3：与现有系统的冲突 ⚠️⚠️⚠️

**问题描述**：
- 现有系统已有"置信度"机制
- 不确定性量化与置信度是什么关系？
- 可能造成概念混淆和代码冗余

**概念冲突**：
```
现有概念：
- capability_score（能力评分）
- confidence_threshold（置信度阈值）

新增概念：
- total_uncertainty（总不确定性）
- epistemic_uncertainty（认知不确定性）
- aleatory_uncertainty（偶然不确定性）

问题：
- capability_score 和 uncertainty 是什么关系？
- confidence_threshold 和 uncertainty_threshold 如何协调？
- 是否需要两套机制？
```

#### 缺点 4：计算复杂度高 ⚠️⚠️⚠️

**问题描述**：
- 需要维护大量历史数据
- 需要计算方差、置信区间等统计量
- 每次评估都需要计算不确定性

**性能估算**：
```
单次不确定性量化：
- 数据不确定性：约 1-5ms
- 模型不确定性：约 2-10ms
- 偶然不确定性：约 2-10ms
- 认知不确定性：约 1-5ms
- 综合：约 6-30ms

元认知报告生成：
- 遍历所有能力历史：约 50-200ms

总体影响：
- 每次任务评估增加约 10-40ms
- 定期报告生成约 50-200ms
```

#### 缺点 5：冷启动问题 ⚠️⚠️⚠️⚠️

**问题描述**：
- 新系统没有历史数据
- 无法估计不确定性
- 初期表现可能很差

**冷启动行为**：
```
无历史数据时：
- data_uncertainty = 1.0（最高）
- model_uncertainty = 0.5（默认）
- aleatory_uncertainty = 0.5（默认）
- epistemic_uncertainty = 1.0（最高）

结果：
- 总不确定性很高
- 系统可能过度谨慎
- 拒绝执行大多数任务

需要时间积累数据才能正常工作
```

#### 缺点 6：过度哲学化的风险 ⚠️⚠️⚠️⚠️⚠️

**问题描述**：
- "知道自己不知道"是一个哲学理想
- 工程实现是否真的能达到？
- 是否过度追求哲学完美？

**哲学 vs 工程**：
```
哲学理想：
- 苏格拉底式的智慧
- 完全的自我认知
- 清晰的能力边界

工程现实：
- 不确定性估计本身不确定
- 边界识别依赖有限数据
- 永远无法"完全"知道自己

风险：
- 追求哲学完美导致过度工程
- 投入大量资源但收益有限
- 可能违背"无为原则"
```

#### 缺点 7：用户可能不理解 ⚠️⚠️⚠️

**问题描述**：
- 不确定性是一个抽象概念
- 用户可能不理解"认知不确定性"和"偶然不确定性"
- 报告可能过于技术化

**用户困惑**：
```
用户看到：
"该任务认知不确定性 0.6，建议先学习"

用户想：
"什么是不确定性 0.6？我该怎么做？"

更好的表达：
"我对这个任务不太有把握，建议先学习一下"

但后者失去了不确定性量化的精确性
```

### 3.5 实施建议

#### 建议 1：简化不确定性类型

```
Phase 1: 仅使用总不确定性
- 不区分偶然/认知/模型/数据
- 使用简单的启发式方法
- 积累数据后再细化

Phase 2: 区分主要不确定性
- 数据不确定性（历史数据量）
- 认知不确定性（知识覆盖度）

Phase 3: 完整实现（如果验证有效）
```

#### 建议 2：与现有置信度机制融合

```python
# 不要创建新机制，增强现有机制
class CapabilityAssessment:
    score: float              # 能力评分
    confidence: float         # 置信度（现有）
    
    # 增强
    uncertainty: float        # 不确定性（新增）
    confidence_interval: tuple  # 置信区间（新增）
```

#### 建议 3：渐进式验证

```
Step 1: 收集预测和实际结果
Step 2: 分析预测误差
Step 3: 验证不确定性估计是否准确
Step 4: 如果准确，继续实施；如果不准确，重新设计
```

---

## 方案对比与选择建议

### 对比矩阵

| 维度 | 方案一：具身性 | 方案二：情境感知 | 方案三：自我认知 |
|------|---------------|-----------------|-----------------|
| **开发难度** | 中 | 高 | 很高 |
| **开发周期** | 1-2 周 | 3-4 周 | 2-3 周 |
| **性能开销** | 中（5-15ms） | 高（100-300ms） | 中（10-40ms） |
| **数据需求** | 低 | 很高 | 中 |
| **维护成本** | 中 | 高 | 中 |
| **预期收益** | 中 | 中-高 | 中-高 |
| **风险等级** | 低 | 中 | 高 |
| **过度工程风险** | 中 | 高 | 很高 |

### 推荐实施顺序

```
优先级排序：

P0（必须）：无
- 三个方案都不是必需的

P1（推荐优先）：方案一 - 增强具身性
- 开发难度适中
- 性能开销可控
- 风险较低
- 可以分阶段实施

P2（有条件推荐）：方案三 - 增强自我认知
- 与现有机制融合
- 渐进式验证
- 如果验证有效再深入

P3（谨慎考虑）：方案二 - 增强情境感知
- 复杂度最高
- 数据需求最大
- 建议先验证假设
```

### 最终建议

**基于哲学分析的最终建议**：

1. **不要急于实施**
   - 三个方案都有明显的缺点
   - 当前系统可能已经足够好
   - 遵循"无为原则"，不要过度干预

2. **先验证假设**
   - 验证系统是否真的存在"疲劳"现象
   - 验证情境因素是否真的影响成功率
   - 验证不确定性估计是否真的有用

3. **渐进式实施**
   - 如果决定实施，从最简单的开始
   - 每一步都要验证效果
   - 随时准备回滚

4. **保持哲学清醒**
   - 不要追求哲学完美
   - 工程实用主义优先
   - 承认改进本身的局限性

---

**文档结束**

> 本文档详细分析了三个架构改进方案  
> 着重分析了各方案的缺点和风险  
> 目的是帮助做出明智的决策  
> **最后更新**: 2026-04-16
