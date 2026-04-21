# 方案三（增强自我认知-简化版）实施计划

> **文档类型**: Implementation Plan（实施计划）  
> **生成时间**: 2026-04-16  
> **方案**: 方案三 - 增强自我认知（简化版）  
> **策略**: 增强现有模块，不新建独立模块  
> **预计周期**: 1-2 天

---

## 📋 目录

- [一、方案概述](#一方案概述)
- [二、改动清单](#二改动清单)
- [三、详细实施步骤](#三详细实施步骤)
- [四、测试计划](#四测试计划)
- [五、验收标准](#五验收标准)
- [六、风险与应对](#六风险与应对)
- [七、回滚方案](#七回滚方案)

---

## 一、方案概述

### 1.1 目标

在现有能力指导系统中增加**轻量级不确定性感知**能力，使系统能够：

1. ✅ 评估能力评分的不确定性
2. ✅ 评估数据充分性
3. ✅ 识别是否接近能力边界
4. ✅ 计算置信区间
5. ✅ 基于不确定性触发学习

### 1.2 核心原则

| 原则 | 说明 |
|------|------|
| **最小侵入** | 仅修改 3 个现有文件 |
| **向后兼容** | 新增字段都有默认值 |
| **轻量级** | ~200 行新增代码 |
| **零依赖** | 不引入新依赖 |
| **低性能开销** | assess() 延迟增加 <5ms |

### 1.3 涉及文件

| 文件 | 改动类型 | 新增行数 | 说明 |
|------|---------|---------|------|
| `capability_assessor.py` | 增强 | ~120 行 | 增加不确定性计算、边界检测 |
| `failure_tracker.py` | 增强 | ~60 行 | 增加失败趋势分析、边界提示 |
| `planner.py` | 增强 | ~40 行 | LearningTrigger 和 Planner 增强 |
| **总计** | - | **~220 行** | - |

### 1.4 时间规划

```
Day 1:
├── 上午：增强 CapabilityAssessment + CapabilityAssessor
├── 下午：增强 FailureTracker + LearningTrigger + Planner
└── 晚上：单元测试编写

Day 2:
├── 上午：集成测试 + 性能测试
├── 下午：文档更新 + 代码审查
└── 晚上：提交
```

---

## 二、改动清单

### 2.1 CapabilityAssessment 数据类增强

**文件**: `src/prome/brains/capability_assessor.py`  
**位置**: 第 13-33 行

**现有代码**:
```python
@dataclass
class CapabilityAssessment:
    task_id: str
    task_type: str
    skill_match: float
    historical_success: float
    knowledge_coverage: float
    overall_score: float
    should_learn: bool
    confidence_level: str  # HIGH/MEDIUM/LOW
```

**新增字段**:
```python
    # 新增：不确定性感知
    uncertainty: float = 0.0                    # 总不确定性 (0-1)
    data_sufficiency: float = 1.0               # 数据充分性 (0-1)
    confidence_interval: Tuple[float, float] = (0.0, 1.0)  # 置信区间
    is_near_boundary: bool = False              # 是否接近能力边界
    boundary_description: Optional[str] = None  # 边界描述
```

**需要新增的导入**:
```python
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
```

### 2.2 CapabilityAssessor 类增强

**文件**: `src/prome/brains/capability_assessor.py`  
**位置**: 第 37-248 行（类内部）

**新增方法**（4 个）:

| 方法 | 功能 | 行数 |
|------|------|------|
| `_calculate_uncertainty()` | 计算不确定性 | ~25 行 |
| `_calculate_data_sufficiency()` | 计算数据充分性 | ~15 行 |
| `_detect_boundary()` | 检测能力边界 | ~20 行 |
| `_calculate_confidence_interval()` | 计算置信区间 | ~10 行 |

**修改方法**:
- `assess()` - 增加不确定性计算逻辑

### 2.3 FailureTracker 类增强

**文件**: `src/prome/brains/failure_tracker.py`  
**位置**: 第 13-280 行（类内部）

**新增方法**（2 个）:

| 方法 | 功能 | 行数 |
|------|------|------|
| `get_failure_trend()` | 获取失败趋势分析 | ~35 行 |
| `get_capability_boundary_hints()` | 获取能力边界提示 | ~25 行 |

### 2.4 LearningTrigger 类增强

**文件**: `src/prome/brains/planner.py`  
**位置**: 第 39-95 行（类内部）

**修改方法**:
- `should_trigger()` - 增加 `uncertainty` 和 `is_near_boundary` 参数及触发条件

### 2.5 Planner 类增强

**文件**: `src/prome/brains/planner.py`  
**位置**: 第 98-280 行（类内部）

**修改方法**:
- `analyze_task()` - 传递不确定性和能力边界信息
- `_determine_learning_reason()` - 增加新的学习原因

---

## 三、详细实施步骤

### Step 1: 增强 CapabilityAssessment 数据类

**文件**: `src/prome/brains/capability_assessor.py`

**操作**:

1. 检查现有导入，确认 `from typing import ...` 包含 `Tuple, Optional`
2. 检查是否已导入 `numpy`，如未导入则添加 `import numpy as np`
3. 在 `CapabilityAssessment` 数据类中新增 5 个字段（都有默认值）

**代码变更**:
```python
@dataclass
class CapabilityAssessment:
    """
    能力评估结果
    
    Attributes:
        ... (现有字段保持不变)
        uncertainty: 总不确定性 (0-1)
        data_sufficiency: 数据充分性 (0-1)
        confidence_interval: 置信区间 (下限, 上限)
        is_near_boundary: 是否接近能力边界
        boundary_description: 边界描述（如果接近边界）
    """
    task_id: str
    task_type: str
    skill_match: float
    historical_success: float
    knowledge_coverage: float
    overall_score: float
    should_learn: bool
    confidence_level: str
    
    # 新增：不确定性感知（都有默认值，向后兼容）
    uncertainty: float = 0.0
    data_sufficiency: float = 1.0
    confidence_interval: Tuple[float, float] = (0.0, 1.0)
    is_near_boundary: bool = False
    boundary_description: Optional[str] = None
```

**验证点**:
- [ ] 现有代码可以正常导入 CapabilityAssessment
- [ ] 新增字段有默认值，向后兼容
- [ ] 类型注解正确

### Step 2: 为 CapabilityAssessor 新增不确定性计算方法

**文件**: `src/prome/brains/capability_assessor.py`  
**位置**: 在 `_extract_keywords()` 方法之后，`assess()` 方法之前

**操作**:

1. 添加 `_calculate_uncertainty()` 方法
2. 添加 `_calculate_data_sufficiency()` 方法
3. 添加 `_detect_boundary()` 方法
4. 添加 `_calculate_confidence_interval()` 方法

**代码**:
```python
    def _calculate_uncertainty(
        self,
        task_type: str,
        skill_match: float,
        historical_success: float,
        knowledge_coverage: float
    ) -> float:
        """
        计算不确定性（轻量级）
        
        基于三个维度的不一致性估计不确定性：
        - 如果三个维度评分差异大 → 不确定性高
        - 如果数据不足 → 不确定性高
        
        Args:
            task_type: 任务类型
            skill_match: 技能匹配度 (0-1)
            historical_success: 历史成功率 (0-1)
            knowledge_coverage: 知识覆盖度 (0-1)
        
        Returns:
            float: 不确定性 (0-1)
        """
        scores = [skill_match, historical_success, knowledge_coverage]
        
        # 维度间不一致性（方差归一化）
        if len(scores) > 1:
            variance = float(np.var(scores))
        else:
            variance = 0.0
        
        # 数据充分性
        data_sufficiency = self._calculate_data_sufficiency(task_type)
        
        # 综合不确定性
        uncertainty = 0.5 * variance * 4 + 0.5 * (1.0 - data_sufficiency)
        
        return min(1.0, max(0.0, uncertainty))
    
    def _calculate_data_sufficiency(self, task_type: str) -> float:
        """
        计算数据充分性
        
        基于该任务类型的历史数据量估计数据是否充分：
        - 0 条数据 → 0.0
        - 10 条数据 → 约 0.5
        - 50 条数据 → 约 0.8
        - 100+ 条数据 → 0.9-1.0
        
        Args:
            task_type: 任务类型
        
        Returns:
            float: 数据充分性 (0-1)
        """
        if not self.memory:
            return 0.5  # 无记忆系统，默认中等
        
        # 查询该任务类型的历史记录数
        try:
            count = self.memory.query_count_by_type(task_type)
        except Exception:
            count = 0
        
        # 对数衰减：0条→0.0, 10条→0.5, 50条→0.8, 100条→0.9
        if count == 0:
            return 0.0
        
        sufficiency = float(np.log(count + 1) / np.log(101))
        return min(1.0, max(0.0, sufficiency))
    
    def _detect_boundary(
        self,
        task_type: str,
        overall_score: float,
        uncertainty: float
    ) -> Tuple[bool, Optional[str]]:
        """
        检测能力边界
        
        判定条件：
        1. 评分在 0.3-0.6 之间 + 不确定性 > 0.5 → 不确定区域
        2. 评分 < 0.3 → 可能超出能力边界
        
        Args:
            task_type: 任务类型
            overall_score: 综合评分 (0-1)
            uncertainty: 不确定性 (0-1)
        
        Returns:
            Tuple[bool, Optional[str]]: (是否接近边界, 边界描述)
        """
        is_near = False
        description = None
        
        if 0.3 <= overall_score <= 0.6 and uncertainty > 0.5:
            is_near = True
            description = (
                f"任务类型 '{task_type}' 评分 {overall_score:.2f} "
                f"处于不确定区域，不确定性 {uncertainty:.2f}"
            )
        elif overall_score < 0.3:
            is_near = True
            description = (
                f"任务类型 '{task_type}' 评分 {overall_score:.2f} "
                f"可能超出能力边界"
            )
        
        return is_near, description
    
    def _calculate_confidence_interval(
        self,
        overall_score: float,
        uncertainty: float
    ) -> Tuple[float, float]:
        """
        计算置信区间（简化版）
        
        使用不确定性的 50% 作为边际
        
        Args:
            overall_score: 综合评分 (0-1)
            uncertainty: 不确定性 (0-1)
        
        Returns:
            Tuple[float, float]: (下限, 上限)
        """
        margin = uncertainty * 0.5
        lower = max(0.0, overall_score - margin)
        upper = min(1.0, overall_score + margin)
        return (lower, upper)
```

**验证点**:
- [ ] 4 个新方法语法正确
- [ ] 类型注解完整
- [ ] 文档字符串清晰
- [ ] 边界条件处理（max/min 确保 0-1 范围）

### Step 3: 修改 CapabilityAssessor.assess() 方法

**文件**: `src/prome/brains/capability_assessor.py`  
**位置**: 第 63-148 行

**操作**:

在现有评估逻辑之后、返回之前，添加不确定性计算逻辑。

**代码变更**（在 `overall_score = ...` 之后，`should_learn = ...` 之前添加）:
```python
        # 新增：不确定性计算
        uncertainty = self._calculate_uncertainty(
            task_type, skill_match, historical_success, knowledge_coverage
        )
        
        # 新增：数据充分性
        data_sufficiency = self._calculate_data_sufficiency(task_type)
        
        # 新增：能力边界检测
        is_near_boundary, boundary_description = self._detect_boundary(
            task_type, overall_score, uncertainty
        )
        
        # 新增：置信区间
        confidence_interval = self._calculate_confidence_interval(
            overall_score, uncertainty
        )
        
        # 判断是否需要学习（增强版）
        should_learn = (
            overall_score < self.confidence_threshold or
            uncertainty > 0.6 or  # 新增：高不确定性也触发学习
            is_near_boundary       # 新增：接近能力边界触发学习
        )
        
        # 置信度等级（增强版）
        if overall_score >= 0.8 and uncertainty < 0.3:
            confidence_level = "HIGH"
        elif overall_score >= 0.5 and uncertainty < 0.5:
            confidence_level = "MEDIUM"
        else:
            confidence_level = "LOW"
```

**修改返回语句**:
```python
        return CapabilityAssessment(
            task_id=task_id,
            task_type=task_type,
            skill_match=skill_match,
            historical_success=historical_success,
            knowledge_coverage=knowledge_coverage,
            overall_score=overall_score,
            should_learn=should_learn,
            confidence_level=confidence_level,
            # 新增字段
            uncertainty=uncertainty,
            data_sufficiency=data_sufficiency,
            confidence_interval=confidence_interval,
            is_near_boundary=is_near_boundary,
            boundary_description=boundary_description
        )
```

**验证点**:
- [ ] 新增代码不破坏现有逻辑
- [ ] should_learn 逻辑增强但向后兼容
- [ ] confidence_level 判定增强但逻辑一致
- [ ] 返回的 CapabilityAssessment 包含所有新字段

### Step 4: 增强 FailureTracker

**文件**: `src/prome/brains/failure_tracker.py`  
**位置**: 在 `reset()` 方法之前添加

**操作**:

添加两个新方法。

**代码**:
```python
    def get_failure_trend(self, task_id: str) -> Dict[str, Any]:
        """
        获取失败趋势分析
        
        分析失败是否在加速（可能暗示能力边界）
        
        Args:
            task_id: 任务 ID
        
        Returns:
            Dict[str, Any]: 趋势分析结果
        """
        timestamps = self.failure_timestamps.get(task_id, [])
        
        if len(timestamps) < 3:
            return {
                "task_id": task_id,
                "has_trend": False,
                "trend_direction": "unknown",
                "acceleration": 0.0
            }
        
        # 计算失败间隔
        intervals = []
        for i in range(1, len(timestamps)):
            interval = (timestamps[i] - timestamps[i-1]).total_seconds()
            intervals.append(interval)
        
        if len(intervals) < 2:
            return {
                "task_id": task_id,
                "has_trend": False,
                "trend_direction": "unknown",
                "acceleration": 0.0
            }
        
        # 计算趋势
        mid = len(intervals) // 2
        avg_first_half = sum(intervals[:mid]) / mid
        avg_second_half = sum(intervals[mid:]) / (len(intervals) - mid)
        
        if avg_first_half == 0:
            acceleration = 0.0
        else:
            acceleration = (avg_first_half - avg_second_half) / avg_first_half
        
        # 判断趋势方向
        if acceleration > 0.3:
            direction = "accelerating"  # 失败加速
        elif acceleration < -0.3:
            direction = "decelerating"  # 失败减速（可能在改善）
        else:
            direction = "stable"
        
        return {
            "task_id": task_id,
            "has_trend": True,
            "trend_direction": direction,
            "acceleration": acceleration,
            "avg_interval_seconds": sum(intervals) / len(intervals)
        }
    
    def get_capability_boundary_hints(self) -> List[Dict[str, Any]]:
        """
        获取能力边界提示
        
        基于全局失败数据，识别可能的能力边界
        
        Returns:
            List[Dict[str, Any]]: 边界提示列表
        """
        boundaries = []
        
        for task_id, count in self.failure_counts.items():
            if count >= 3:
                reasons = self.failure_reasons.get(task_id, [])
                trend = self.get_failure_trend(task_id)
                
                boundary_hint = {
                    "task_id": task_id,
                    "failure_count": count,
                    "common_reasons": reasons[:3] if reasons else [],
                    "trend": trend.get("trend_direction", "unknown"),
                    "is_likely_boundary": (
                        count >= 5 or 
                        trend.get("trend_direction") == "accelerating"
                    )
                }
                
                boundaries.append(boundary_hint)
        
        # 按失败次数排序
        boundaries.sort(key=lambda x: x["failure_count"], reverse=True)
        
        return boundaries
```

**验证点**:
- [ ] 新方法不依赖外部库
- [ ] 空列表情况处理正确
- [ ] 返回的字典结构清晰

### Step 5: 增强 LearningTrigger

**文件**: `src/prome/brains/planner.py`  
**位置**: 第 53-95 行（`should_trigger` 方法）

**操作**:

1. 修改方法签名，增加 `uncertainty` 和 `is_near_boundary` 参数
2. 增加两个新的触发条件

**代码变更**:
```python
    async def should_trigger(
        self,
        task,
        capability_score: float,
        failure_count: int,
        uncertainty: float = 0.0,       # 新增参数，有默认值
        is_near_boundary: bool = False   # 新增参数，有默认值
    ) -> bool:
        """
        判断是否应触发学习（增强版）
        
        新增触发条件：
        - 不确定性 > 0.6
        - 接近能力边界
        
        Args:
            task: 任务对象
            capability_score: 能力评分 (0-1)
            failure_count: 失败次数
            uncertainty: 不确定性 (0-1)
            is_near_boundary: 是否接近能力边界
        
        Returns:
            bool: 是否应触发学习
        """
        # 冷却期检查
        if task.id in self.last_trigger_time:
            elapsed = time.time() - self.last_trigger_time[task.id]
            if elapsed < self.COOLDOWN_PERIOD:
                logger.info(f"任务 {task.id} 处于冷却期，不触发学习")
                return False
        
        # 强制学习
        if task.metadata.get("force_learn", False):
            logger.info(f"任务 {task.id} 用户要求学习")
            self.last_trigger_time[task.id] = time.time()
            return True
        
        # 失败阈值
        if failure_count >= self.FAILURE_THRESHOLD:
            logger.info(f"任务 {task.id} 失败{failure_count}次，触发学习")
            self.last_trigger_time[task.id] = time.time()
            return True
        
        # 置信度阈值
        if capability_score < self.CONFIDENCE_THRESHOLD:
            logger.info(f"任务 {task.id} 置信度{capability_score:.2f}低于阈值，建议学习")
            self.last_trigger_time[task.id] = time.time()
            return True
        
        # 新增：高不确定性触发
        if uncertainty > 0.6:
            logger.info(f"任务 {task.id} 不确定性{uncertainty:.2f}过高，触发学习")
            self.last_trigger_time[task.id] = time.time()
            return True
        
        # 新增：能力边界触发
        if is_near_boundary:
            logger.info(f"任务 {task.id} 接近能力边界，触发学习")
            self.last_trigger_time[task.id] = time.time()
            return True
        
        return False
```

**验证点**:
- [ ] 新增参数有默认值，向后兼容
- [ ] 现有调用方式仍然有效
- [ ] 新增触发条件有日志输出

### Step 6: 增强 Planner.analyze_task()

**文件**: `src/prome/brains/planner.py`  
**位置**: 第 173-206 行

**操作**:

1. 修改 `should_trigger` 调用，传递新增参数
2. 返回结果中增加新字段

**代码变更**:
```python
        # 学习触发判断（增强版）
        should_learn = await self.learning_trigger.should_trigger(
            task=task,
            capability_score=assessment.overall_score,
            failure_count=failure_count,
            uncertainty=assessment.uncertainty,           # 新增
            is_near_boundary=assessment.is_near_boundary  # 新增
        )
```

**修改返回语句**:
```python
        return {
            "should_learn": should_learn,
            "capability_assessment": assessment,
            "capability_score": assessment.overall_score,
            "failure_count": failure_count,
            "learning_reason": self._determine_learning_reason(
                assessment, failure_count
            ),
            # 新增字段
            "uncertainty": assessment.uncertainty,
            "data_sufficiency": assessment.data_sufficiency,
            "confidence_interval": assessment.confidence_interval,
            "is_near_boundary": assessment.is_near_boundary,
            "boundary_description": assessment.boundary_description
        }
```

### Step 7: 增强 Planner._determine_learning_reason()

**文件**: `src/prome/brains/planner.py`  
**位置**: 第 208-230 行

**操作**:

增加两个新的学习原因。

**代码变更**:
```python
    def _determine_learning_reason(self, assessment, failure_count: int) -> str:
        """
        确定学习原因（增强版）
        
        Args:
            assessment: 能力评估结果
            failure_count: 失败次数
        
        Returns:
            str: 学习原因描述
        """
        if failure_count >= 3:
            return f"失败{failure_count}次，达到阈值"
        
        if assessment.overall_score < 0.6:
            return f"置信度{assessment.overall_score:.2f}低于阈值"
        
        # 新增：高不确定性
        if assessment.uncertainty > 0.6:
            return f"不确定性{assessment.uncertainty:.2f}过高"
        
        # 新增：能力边界
        if assessment.is_near_boundary:
            return f"接近能力边界：{assessment.boundary_description}"
        
        return "用户要求"
```

**验证点**:
- [ ] 新增原因描述清晰
- [ ] 逻辑顺序正确（先检查高优先级的原因）
- [ ] 向后兼容（现有调用不受影响）

---

## 四、测试计划

### 4.1 单元测试

**文件**: `tests/test_capability_assessor.py`

**新增测试用例**（10 个）:

| 测试名称 | 测试内容 | 预期结果 |
|---------|---------|---------|
| `test_uncertainty_calculation_high_variance` | 高方差（维度不一致） | uncertainty > 0.5 |
| `test_uncertainty_calculation_low_variance` | 低方差（维度一致） | uncertainty < 0.3 |
| `test_data_sufficiency_no_data` | 无数据 | data_sufficiency = 0.0 |
| `test_data_sufficiency_some_data` | 10 条数据 | data_sufficiency ≈ 0.5 |
| `test_data_sufficiency_enough_data` | 100+ 条数据 | data_sufficiency > 0.9 |
| `test_boundary_detection_uncertain_region` | 不确定区域检测 | is_near_boundary = True |
| `test_boundary_detection_below_threshold` | 低于阈值检测 | is_near_boundary = True |
| `test_boundary_detection_confident` | 高置信度 | is_near_boundary = False |
| `test_confidence_interval_high_uncertainty` | 高不确定性区间 | 区间宽度 > 0.3 |
| `test_confidence_interval_low_uncertainty` | 低不确定性区间 | 区间宽度 < 0.15 |

**测试代码示例**:
```python
def test_uncertainty_calculation_high_variance(self):
    """测试高方差情况下的不确定性计算"""
    assessor = CapabilityAssessor(memory=None, knowledge_base=None)
    
    uncertainty = assessor._calculate_uncertainty(
        task_type="test",
        skill_match=0.9,
        historical_success=0.2,
        knowledge_coverage=0.8
    )
    
    # 维度间差异大，不确定性应较高
    self.assertGreater(uncertainty, 0.5)
    self.assertLessEqual(uncertainty, 1.0)

def test_data_sufficiency_no_data(self):
    """测试无数据时的数据充分性"""
    assessor = CapabilityAssessor(memory=None, knowledge_base=None)
    
    sufficiency = assessor._calculate_data_sufficiency("test")
    
    # 无记忆系统，默认中等
    self.assertEqual(sufficiency, 0.5)

def test_boundary_detection_uncertain_region(self):
    """测试不确定区域的能力边界检测"""
    assessor = CapabilityAssessor(memory=None, knowledge_base=None)
    
    is_near, description = assessor._detect_boundary(
        task_type="test",
        overall_score=0.45,
        uncertainty=0.7
    )
    
    self.assertTrue(is_near)
    self.assertIn("不确定区域", description)

def test_confidence_interval_high_uncertainty(self):
    """测试高不确定性下的置信区间"""
    assessor = CapabilityAssessor(memory=None, knowledge_base=None)
    
    lower, upper = assessor._calculate_confidence_interval(
        overall_score=0.5,
        uncertainty=0.8
    )
    
    # 区间宽度应 > 0.3
    self.assertGreater(upper - lower, 0.3)
    self.assertGreaterEqual(lower, 0.0)
    self.assertLessEqual(upper, 1.0)
```

**文件**: `tests/test_failure_tracker.py`

**新增测试用例**（5 个）:

| 测试名称 | 测试内容 | 预期结果 |
|---------|---------|---------|
| `test_failure_trend_insufficient_data` | 数据不足的趋势分析 | has_trend = False |
| `test_failure_trend_accelerating` | 失败加速检测 | trend_direction = "accelerating" |
| `test_failure_trend_decelerating` | 失败减速检测 | trend_direction = "decelerating" |
| `test_boundary_hints_no_boundaries` | 无边界提示 | 返回空列表 |
| `test_boundary_hints_with_boundaries` | 有边界提示 | 返回按失败次数排序的列表 |

### 4.2 集成测试

**测试场景**:

| 场景 | 测试内容 | 预期结果 |
|------|---------|---------|
| 场景 1: 正常任务评估 | 完整调用 assess() | 返回包含新字段的 CapabilityAssessment |
| 场景 2: 高不确定性触发学习 | 构造高不确定性任务 | should_learn = True |
| 场景 3: 能力边界触发学习 | 构造边界任务 | should_learn = True |
| 场景 4: 向后兼容 | 使用旧方式调用 | 仍然正常工作 |

### 4.3 性能测试

**测试内容**:

| 指标 | 测试方法 | 通过标准 |
|------|---------|---------|
| assess() 延迟 | 对比增强前后的执行时间 | 延迟增加 < 5ms |
| 内存占用 | 对比增强前后的内存使用 | 内存增加 < 1MB |
| 并发测试 | 100 个并发 assess() 调用 | 无竞态条件 |

**性能测试代码**:
```python
import time

def test_assess_performance():
    """测试 assess() 方法的性能"""
    assessor = CapabilityAssessor(memory=mock_memory, knowledge_base=None)
    
    # 预热
    for _ in range(10):
        asyncio.get_event_loop().run_until_complete(
            assessor.assess("test task")
        )
    
    # 测试
    start = time.time()
    iterations = 100
    
    for _ in range(iterations):
        asyncio.get_event_loop().run_until_complete(
            assessor.assess("test task")
        )
    
    elapsed = time.time() - start
    avg_time_ms = (elapsed / iterations) * 1000
    
    print(f"平均 assess() 时间：{avg_time_ms:.2f}ms")
    
    # 应该 < 5ms
    assert avg_time_ms < 5.0, f"性能不达标：{avg_time_ms:.2f}ms"
```

---

## 五、验收标准

### 5.1 功能验收

| 验收项 | 标准 | 验证方法 |
|--------|------|---------|
| **不确定性计算** | 与人工判断一致性 >70% | 专家评审 20 个案例 |
| **数据充分性** | 数据量估计合理 | 单元测试验证 |
| **能力边界检测** | 误报率 <30% | 集成测试验证 |
| **置信区间** | 区间合理 | 单元测试验证 |
| **学习触发增强** | 新触发条件有效 | 集成测试验证 |

### 5.2 兼容性验收

| 验收项 | 标准 | 验证方法 |
|--------|------|---------|
| **向后兼容** | 现有测试全部通过 | 运行现有测试套件 |
| **新增参数默认值** | 调用不传参不报错 | 单元测试验证 |
| **API 不变** | 现有调用方式仍有效 | 集成测试验证 |

### 5.3 性能验收

| 指标 | 标准 | 测量方法 |
|------|------|---------|
| **assess() 延迟增加** | < 5ms | 性能测试 |
| **内存占用增加** | < 1MB | 内存分析 |
| **并发安全** | 无竞态条件 | 并发测试 |

### 5.4 质量验收

| 指标 | 标准 | 测量方法 |
|------|------|---------|
| **单元测试覆盖率** | > 80% | 测试报告 |
| **集成测试通过率** | 100% | CI/CD 流水线 |
| **代码审查通过率** | 100% | GitHub PR 审查 |

---

## 六、风险与应对

### 6.1 技术风险

| 风险 | 概率 | 影响 | 应对措施 |
|------|------|------|---------|
| **不确定性计算不合理** | 中 | 中 | 1. 预留阈值可配置<br>2. 收集实际数据后调优 |
| **性能开销超预期** | 低 | 低 | 1. 性能测试验证<br>2. 必要时简化计算 |
| **边界检测误报率高** | 中 | 中 | 1. 预留阈值可配置<br>2. 收集数据后调整条件 |

### 6.2 兼容性风险

| 风险 | 概率 | 影响 | 应对措施 |
|------|------|------|---------|
| **向后兼容破坏** | 低 | 高 | 1. 新增字段都有默认值<br>2. 运行完整测试套件验证 |
| **API 变更影响调用方** | 低 | 中 | 1. 新增参数都有默认值<br>2. 通知调用方可选升级 |

### 6.3 实施风险

| 风险 | 概率 | 影响 | 应对措施 |
|------|------|------|---------|
| **开发周期延长** | 低 | 低 | 1. 改动量小（~200 行）<br>2. 分步骤实施 |
| **测试覆盖不足** | 中 | 中 | 1. 编写详细测试用例<br>2. 代码审查检查覆盖 |

---

## 七、回滚方案

### 7.1 回滚条件

如果出现以下情况，执行回滚：

| 条件 | 说明 |
|------|------|
| 现有测试失败 > 5% | 说明向后兼容破坏 |
| assess() 延迟增加 > 10ms | 性能不达标 |
| 不确定性误报率 > 50% | 功能不可用 |

### 7.2 回滚步骤

```
1. 确认回滚原因
   ↓
2. 恢复 3 个文件到改动前版本
   ├── capability_assessor.py
   ├── failure_tracker.py
   └── planner.py
   ↓
3. 运行完整测试套件
   ↓
4. 确认测试通过
   ↓
5. 记录回滚原因到文档
   ↓
6. 分析原因，重新设计
```

### 7.3 回滚影响

| 影响 | 说明 |
|------|------|
| 数据丢失 | 无（新增字段有默认值，旧代码不使用新字段） |
| 功能丢失 | 仅丢失不确定性感知能力 |
| 用户影响 | 无（内部功能，不直接影响用户） |

---

## 八、实施检查清单

### 8.1 开发阶段

- [ ] Step 1: 增强 CapabilityAssessment 数据类
- [ ] Step 2: 新增不确定性计算方法（4 个）
- [ ] Step 3: 修改 assess() 方法
- [ ] Step 4: 增强 FailureTracker（2 个新方法）
- [ ] Step 5: 增强 LearningTrigger
- [ ] Step 6: 增强 Planner.analyze_task()
- [ ] Step 7: 增强 Planner._determine_learning_reason()

### 8.2 测试阶段

- [ ] 编写 10 个 CapabilityAssessor 单元测试
- [ ] 编写 5 个 FailureTracker 单元测试
- [ ] 运行现有测试套件，确认全部通过
- [ ] 编写 4 个集成测试
- [ ] 编写性能测试，确认延迟 < 5ms
- [ ] 编写并发测试，确认无竞态条件

### 8.3 文档阶段

- [ ] 更新 capability_assessor.py 的文档字符串
- [ ] 更新 failure_tracker.py 的文档字符串
- [ ] 更新 planner.py 的文档字符串
- [ ] 更新 IMPLEMENTED_FEATURES.md
- [ ] 创建更新文档（命名：更新次数_更新时间_简要更新内容.md）

### 8.4 发布阶段

- [ ] 代码审查通过
- [ ] 测试全部通过
- [ ] 合并到主分支
- [ ] 通知相关调用方
- [ ] 监控生产环境表现

---

## 九、代码变更统计

### 9.1 文件变更统计

| 文件 | 新增行数 | 修改行数 | 删除行数 | 净增行数 |
|------|---------|---------|---------|---------|
| `capability_assessor.py` | ~125 | ~15 | 0 | ~140 |
| `failure_tracker.py` | ~60 | 0 | 0 | ~60 |
| `planner.py` | ~40 | ~15 | 0 | ~55 |
| **总计** | **~225** | **~30** | **0** | **~255** |

### 9.2 测试文件统计

| 文件 | 新增测试用例 | 新增行数 |
|------|-------------|---------|
| `test_capability_assessor.py` | 10 | ~150 |
| `test_failure_tracker.py` | 5 | ~80 |
| **总计** | **15** | **~230** |

---

## 十、总结

### 10.1 方案核心

**只做一件事**：在现有模块中增加轻量级不确定性感知能力。

```
新增代码：~225 行
修改文件：3 个
新增依赖：0 个
性能开销：<5ms
开发周期：1-2 天
测试用例：15 个
```

### 10.2 核心价值

| 价值 | 说明 |
|------|------|
| **更可靠的决策** | 基于不确定性做决策，避免盲目自信 |
| **能力边界识别** | 系统明确知道自己"不能做什么" |
| **低侵入增强** | 不新建模块，完全向后兼容 |
| **渐进式实施** | 可随时回滚，风险可控 |

### 10.3 哲学意义

这次实施验证了三个哲学原则：

1. **无为**：最小侵入，不添加更多架构
2. **中庸**：在"完全不改"和"全面重构"之间找到平衡
3. **缘起**：改进的价值取决于现有架构的状态

> 最好的架构改进，是让现有架构发挥更大价值，而非添加更多架构。

---

**文档结束**

> 本文档为方案三（增强自我认知-简化版）的详细实施计划  
> 预计开发周期 1-2 天，风险可控，收益明确  
> **最后更新**: 2026-04-16
