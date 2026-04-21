# 执行确认机制渐进式实施计划

> 文档版本：v1.0  
> 创建日期：2026-04-16  
> 状态：待审批  
> 基于：三脑DC讨论共识（DC1质疑+DC2愿景+DC3工程落地）

---

## 总体概览

### 演进路径

```
阶段0（1-2周）    阶段1（2-4周）    阶段2（4-8周）    阶段3（8-16周）   阶段4（16-24周+）
明确定义        → 基础规则验证   → 不确定性驱动验证 → 增强感知验证   → 轻量世界模型
定义问题         建立数据         提升效率         扩展能力         预测优化
```

### 设计原则

1. **每阶段独立价值**——不依赖后续阶段即可交付可用功能
2. **向后兼容**——所有改动保持向后兼容，不破坏现有功能
3. **数据驱动**——阶段1全量验证为阶段2提供数据燃料
4. **工程可实现**——裁剪学术理想方案，选择务实工程路径

---

## 阶段0：明确定义（1-2周）

### 目标

解决GLM‑5.1的L1漏洞："预期结果"未定义，问题本身不成立。

### 交付物

1. 结构化`ExpectedOutcome`数据类
2. `ExpectedOutcome`生成规则
3. 验证类型判定标准

### 详细设计

#### 1. 数据结构定义

**文件**：`src/prome/loops/inner.py`（或新增`src/prome/core/expected_outcome.py`）

```python
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Literal

@dataclass
class ExpectedOutcome:
    """结构化的预期结果定义"""
    description: str  # 自然语言描述（向后兼容）
    verification_type: Literal["skip", "visual", "state", "custom"] = "skip"
    # 可选的结构化验证条件
    conditions: Optional[List[Dict[str, Any]]] = field(default_factory=list)
    # 自定义验证函数名（仅当verification_type="custom"时使用）
    custom_verifier: Optional[str] = None
    
    # 向后兼容：支持从字符串构造
    @classmethod
    def from_string(cls, description: str) -> "ExpectedOutcome":
        return cls(description=description, verification_type="skip")
```

#### 2. 验证类型判定规则

**文件**：`src/prome/brains/planner.py`

在Planner生成Step时，自动推导`verification_type`：

```python
VERIFICATION_RULES = [
    # 关键词模式 → 验证类型
    (["打开", "创建", "下载", "保存", "生成"], "state"),      # 文件/数据操作
    (["点击", "选择", "输入", "滚动", "拖拽"], "visual"),     # UI交互操作
    (["设置", "配置", "修改", "切换"], "skip"),               # 确定性配置操作
    (["等待", "延迟", "暂停"], "skip"),                       # 时间操作
]

def infer_verification_type(action_description: str) -> str:
    """根据动作描述推断验证类型"""
    for keywords, v_type in VERIFICATION_RULES:
        if any(kw in action_description for kw in keywords):
            return v_type
    return "skip"  # 默认跳过
```

#### 3. 验证条件格式

**state验证条件示例**：
```python
conditions = [
    {"type": "file_exists", "path": "report.pdf"},
    {"type": "process_running", "name": "chrome.exe"},
    {"type": "window_visible", "title_contains": "成功"},
]
```

**visual验证条件示例**：
```python
conditions = [
    {"type": "text_present", "text": "提交成功"},
    {"type": "element_visible", "selector": "#success-dialog"},
]
```

### 实施步骤

| 步骤 | 操作 | 文件 | 预估行数 |
|------|------|------|----------|
| 0.1 | 创建`ExpectedOutcome`数据类 | `src/prome/core/expected_outcome.py` | ~50行 |
| 0.2 | 实现`infer_verification_type`规则函数 | `src/prome/brains/planner.py` | ~30行 |
| 0.3 | 修改Planner生成Step时附带`ExpectedOutcome` | `src/prome/brains/planner.py` | ~20行 |
| 0.4 | 修改Inner Loop兼容新旧格式 | `src/prome/loops/inner.py` | ~20行 |

### 验收标准

- [ ] `ExpectedOutcome`可正确从字符串构造（向后兼容）
- [ ] Planner生成的Step自动附带`verification_type`
- [ ] 所有新生成的Step都有明确的验证类型
- [ ] 现有功能不受影响（新旧格式兼容）

### 过渡条件

结构化`expected_outcome`稳定运行1周，无格式错误 → 进入阶段1。

---

## 阶段1：基础规则验证（2-4周）

### 目标

解决冷启动问题，建立初始验证数据集。

### 交付物

1. 基础验证器（`BasicVerifier`）
2. Inner Loop验证步骤
3. 验证结果记录到FailureTracker

### 详细设计

#### 1. 基础验证器

**文件**：`src/prome/loops/basic_verifier.py`（新增）

```python
class BasicVerifier:
    """基础规则验证器（不依赖LLM）"""
    
    async def verify(self, expected_outcome: ExpectedOutcome) -> VerificationResult:
        if expected_outcome.verification_type == "skip":
            return VerificationResult(status="skipped", reason="skip_type")
        
        elif expected_outcome.verification_type == "state":
            return await self._verify_state(expected_outcome.conditions)
        
        elif expected_outcome.verification_type == "visual":
            return await self._verify_visual(expected_outcome.conditions)
        
        elif expected_outcome.verification_type == "custom":
            return await self._verify_custom(expected_outcome.custom_verifier)
        
        return VerificationResult(status="error", message="unknown_verification_type")
    
    async def _verify_state(self, conditions: List[Dict]) -> VerificationResult:
        """系统状态验证"""
        for condition in conditions:
            if condition["type"] == "file_exists":
                if not os.path.exists(condition["path"]):
                    return VerificationResult(status="failed", 
                                            message=f"文件不存在: {condition['path']}")
            elif condition["type"] == "process_running":
                if not self._is_process_running(condition["name"]):
                    return VerificationResult(status="failed",
                                            message=f"进程未运行: {condition['name']}")
            elif condition["type"] == "window_visible":
                if not self._is_window_visible(condition["title_contains"]):
                    return VerificationResult(status="failed",
                                            message=f"窗口未显示: {condition['title_contains']}")
        return VerificationResult(status="success")
    
    async def _verify_visual(self, conditions: List[Dict]) -> VerificationResult:
        """视觉验证（截图+OCR）"""
        screenshot = await self._take_screenshot()
        
        for condition in conditions:
            if condition["type"] == "text_present":
                # 使用PaddleOCR检查文本
                ocr_result = await self._ocr_extract_text(screenshot)
                if condition["text"] not in ocr_result:
                    return VerificationResult(status="failed",
                                            message=f"未找到文本: {condition['text']}")
            elif condition["type"] == "element_visible":
                # 简化：检查截图是否包含元素特征
                if not self._check_element_visible(screenshot, condition["selector"]):
                    return VerificationResult(status="failed",
                                            message=f"元素不可见: {condition['selector']}")
        
        return VerificationResult(status="success")
```

#### 2. Inner Loop验证步骤

**文件**：`src/prome/loops/inner.py`

在`step()`方法后增加验证：

```python
async def step(self, ...) -> StepResult:
    # 现有执行逻辑...
    result = await self.actor.execute(action_edge)
    
    # 新增：基础验证（阶段1）
    verification_result = None
    if step.expected_outcome and step.expected_outcome.verification_type != "skip":
        verification_result = await self.basic_verifier.verify(step.expected_outcome)
        
        # 记录验证结果（不阻塞流程）
        if verification_result.status == "failed":
            self.failure_tracker.record_failure(
                task_id=step.task_id,
                reason=f"验证失败: {verification_result.message}",
                action_type=action_edge.action_type,
            )
    
    return StepResult(
        action_result=result,
        verification_result=verification_result,
        # ... 其他字段
    )
```

### 实施步骤

| 步骤 | 操作 | 文件 | 预估行数 |
|------|------|------|----------|
| 1.1 | 创建`BasicVerifier`类 | `src/prome/loops/basic_verifier.py` | ~120行 |
| 1.2 | 实现`_verify_state`方法 | `src/prome/loops/basic_verifier.py` | ~40行 |
| 1.3 | 实现`_verify_visual`方法 | `src/prome/loops/basic_verifier.py` | ~40行 |
| 1.4 | 修改Inner Loop `step()`增加验证 | `src/prome/loops/inner.py` | ~30行 |
| 1.5 | 修改`StepResult`包含验证结果 | `src/prome/loops/inner.py` | ~10行 |
| 1.6 | 集成测试 | `tests/loops/test_basic_verifier.py` | ~50行 |

### 验收标准

- [ ] 验证覆盖率100%（除skip类型外）
- [ ] 验证误报率<20%（规则验证初期可接受较高误报）
- [ ] 每个任务的验证结果写入`failure_tracker`
- [ ] 验证失败不阻塞流程（观察阶段）
- [ ] 单任务延迟增加<50%（截图+OCR耗时）

### 过渡条件

积累至少100个任务的验证数据，`failure_tracker`有足够的历史成功率统计 → 进入阶段2。

---

## 阶段2：不确定性驱动验证（4-8周）

### 目标

实现方案D的核心逻辑，用数据驱动替代全量验证，提升资源效率。

### 交付物

1. 增强`CapabilityAssessor`不确定性字段
2. 动态验证策略
3. 探索-利用策略（解决冷启动）

### 详细设计

#### 1. 增强CapabilityAssessor

**文件**：`src/prome/brains/capability_assessor.py`

新增字段：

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
    
    # 新增不确定性字段
    uncertainty: float = 0.0                    # 0.0-1.0，越高越不确定
    data_sufficiency: float = 1.0               # 0.0-1.0，数据充足度
    confidence_interval: Tuple[float, float] = (0.0, 1.0)  # 置信区间
    is_near_boundary: bool = False              # 是否接近能力边界
    boundary_description: Optional[str] = None  # 边界描述
```

新增方法：

```python
def _calculate_uncertainty(self, assessment: CapabilityAssessment) -> float:
    """计算不确定性"""
    # 基于数据充足度、历史波动性、知识覆盖度
    data_factor = 1.0 - assessment.data_sufficiency
    history_factor = 1.0 - assessment.historical_success
    knowledge_factor = 1.0 - assessment.knowledge_coverage
    return 0.4 * data_factor + 0.4 * history_factor + 0.2 * knowledge_factor

def _calculate_data_sufficiency(self, task_type: str, history_count: int) -> float:
    """计算数据充足度"""
    # 最少需要30个样本才能可靠评估
    return min(1.0, history_count / 30.0)
```

#### 2. 动态验证策略

**文件**：`src/prome/loops/inner.py`

```python
async def _verify_with_uncertainty(self, expected_outcome: ExpectedOutcome, 
                                   assessment: CapabilityAssessment) -> VerificationResult:
    """基于不确定性的动态验证"""
    
    # 冷启动/数据不足：强制验证
    if assessment.data_sufficiency < 0.3:
        return await self.basic_verifier.verify(expected_outcome)
    
    # 探索-利用策略：10%探索率
    if random.random() < 0.1:  # 10%概率强制验证
        return await self.basic_verifier.verify(expected_outcome)
    
    # 不确定性驱动
    if assessment.uncertainty < 0.3:
        return VerificationResult(status="skipped", reason="low_uncertainty")
    elif assessment.uncertainty < 0.6:
        return await self.basic_verifier.verify(expected_outcome)
    else:
        # 高不确定性：使用LLM视觉验证（阶段3实现）
        return await self.basic_verifier.verify(expected_outcome)
```

#### 3. 更新FailureTracker集成

验证结果需要纳入不确定性计算，形成闭环：

```python
# 验证成功后更新历史记录
if verification_result.status == "success":
    self.failure_tracker.record_success(task_id=step.task_id)
    # 更新不确定性评估
    assessment.data_sufficiency = self.assessor._calculate_data_sufficiency(
        task_type, self.failure_tracker.get_count(task_id)
    )
    assessment.uncertainty = self.assessor._calculate_uncertainty(assessment)
```

### 实施步骤

| 步骤 | 操作 | 文件 | 预估行数 |
|------|------|------|----------|
| 2.1 | 增强`CapabilityAssessment`数据类 | `src/prome/brains/capability_assessor.py` | ~20行 |
| 2.2 | 实现`_calculate_uncertainty`方法 | `src/prome/brains/capability_assessor.py` | ~30行 |
| 2.3 | 实现`_calculate_data_sufficiency`方法 | `src/prome/brains/capability_assessor.py` | ~15行 |
| 2.4 | 实现动态验证策略 | `src/prome/loops/inner.py` | ~40行 |
| 2.5 | 集成探索-利用策略 | `src/prome/loops/inner.py` | ~15行 |
| 2.6 | 修改FailureTracker集成验证结果 | `src/prome/brains/failure_tracker.py` | ~30行 |
| 2.7 | 单元测试 | `tests/brains/test_uncertainty.py` | ~80行 |

### 验收标准

- [ ] 验证覆盖率降至30-50%（相比阶段1的100%）
- [ ] 漏检率（应该验证但跳过的失败）<5%
- [ ] 单任务延迟增加<30%
- [ ] 不确定性评估准确率>70%
- [ ] 探索-利用策略正常工作（10%探索率）

### 过渡条件

不确定性评估准确率>70%，漏检率稳定<5%，运行2周无重大异常 → 进入阶段3。

---

## 阶段3：增强感知验证（8-16周）

### 目标

实现DC2的部分能力，扩展验证感知方式，实现局部因果链验证。

### 交付物

1. 扩展UnifiedPerceptionSystem验证探针
2. 局部因果链验证器
3. Planner生成验证链

### 详细设计

#### 1. 验证探针协议

**文件**：`src/prome/perception/verification_probes.py`（新增）

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Optional

@dataclass
class ProbeResult:
    success: bool
    message: str
    confidence: float  # 0.0-1.0
    metadata: Optional[Dict[str, Any]] = None

class VerificationProbe(ABC):
    """验证探针基类"""
    
    @abstractmethod
    async def check(self, condition: Dict[str, Any]) -> ProbeResult:
        pass
    
    @abstractmethod
    def get_probe_type(self) -> str:
        pass

class VisualProbe(VerificationProbe):
    """视觉验证探针（截图+OCR/LLM）"""
    
    def __init__(self, perception_system):
        self.perception = perception_system
    
    async def check(self, condition: Dict[str, Any]) -> ProbeResult:
        screenshot = await self.perception.capture_screen()
        
        if condition.get("type") == "text_present":
            ocr_result = await self.perception.ocr.extract_text(screenshot)
            if condition["text"] in ocr_result:
                return ProbeResult(success=True, message="文本存在", confidence=0.9)
            return ProbeResult(success=False, message="文本不存在", confidence=0.9)
        
        # 其他视觉条件...
        return ProbeResult(success=False, message="不支持的条件", confidence=0.0)
    
    def get_probe_type(self) -> str:
        return "visual"

class SystemStateProbe(VerificationProbe):
    """系统状态验证探针"""
    
    async def check(self, condition: Dict[str, Any]) -> ProbeResult:
        if condition["type"] == "file_exists":
            exists = os.path.exists(condition["path"])
            return ProbeResult(
                success=exists,
                message="文件存在" if exists else "文件不存在",
                confidence=1.0
            )
        
        elif condition["type"] == "process_running":
            running = self._is_process_running(condition["name"])
            return ProbeResult(
                success=running,
                message="进程运行中" if running else "进程未运行",
                confidence=1.0
            )
        
        # 其他系统状态条件...
        return ProbeResult(success=False, message="不支持的条件", confidence=0.0)
    
    def get_probe_type(self) -> str:
        return "system"

class EventProbe(VerificationProbe):
    """事件监听验证探针"""
    
    def __init__(self):
        self.event_listeners = {}
    
    async def check(self, condition: Dict[str, Any]) -> ProbeResult:
        if condition["type"] == "event_occurred":
            event_name = condition["event"]
            timeout = condition.get("timeout", 5.0)
            
            # 等待事件发生
            occurred = await self._wait_for_event(event_name, timeout)
            return ProbeResult(
                success=occurred,
                message="事件已发生" if occurred else "事件未发生",
                confidence=0.8
            )
        
        return ProbeResult(success=False, message="不支持的条件", confidence=0.0)
    
    def get_probe_type(self) -> str:
        return "event"
```

#### 2. 局部因果链验证器

**文件**：`src/prome/loops/causal_chain_verifier.py`（新增）

```python
class CausalChainVerifier:
    """局部因果链验证器"""
    
    def __init__(self, probes: Dict[str, VerificationProbe]):
        self.probes = probes
    
    async def verify_chain(self, steps: List[VerificationStep]) -> ChainVerificationResult:
        """验证因果链"""
        results = []
        
        for i, step in enumerate(steps):
            probe = self.probes.get(step.probe_type)
            if not probe:
                return ChainVerificationResult(
                    status="error",
                    message=f"未找到探针类型: {step.probe_type}",
                    failed_at=i
                )
            
            result = await probe.check(step.condition)
            results.append(result)
            
            if not result.success:
                # 失败立即返回，定位到具体步骤
                return ChainVerificationResult(
                    status="failed",
                    message=f"步骤{i}验证失败: {result.message}",
                    failed_at=i,
                    results=results
                )
        
        return ChainVerificationResult(
            status="success",
            message="所有验证步骤通过",
            results=results
        )

@dataclass
class VerificationStep:
    probe_type: str  # "visual", "system", "event"
    condition: Dict[str, Any]
    description: str  # 人类可读描述

@dataclass
class ChainVerificationResult:
    status: str  # "success", "failed", "error"
    message: str
    failed_at: Optional[int] = None
    results: Optional[List[ProbeResult]] = None
```

#### 3. Planner生成验证链

**文件**：`src/prome/brains/planner.py`

```python
def generate_verification_chain(self, action_description: str) -> List[VerificationStep]:
    """为动作生成验证链"""
    chain = []
    
    if "点击" in action_description or "选择" in action_description:
        # UI操作：先检查元素可见，再检查结果
        chain.append(VerificationStep(
            probe_type="visual",
            condition={"type": "element_visible", "selector": "..."},
            description="检查元素可见"
        ))
        chain.append(VerificationStep(
            probe_type="visual",
            condition={"type": "text_present", "text": "..."},
            description="检查操作结果"
        ))
    
    elif "打开" in action_description or "创建" in action_description:
        # 文件操作：检查文件是否存在
        chain.append(VerificationStep(
            probe_type="system",
            condition={"type": "file_exists", "path": "..."},
            description="检查文件存在"
        ))
    
    return chain
```

### 实施步骤

| 步骤 | 操作 | 文件 | 预估行数 |
|------|------|------|----------|
| 3.1 | 定义`VerificationProbe`协议 | `src/prome/perception/verification_probes.py` | ~30行 |
| 3.2 | 实现`VisualProbe` | `src/prome/perception/verification_probes.py` | ~40行 |
| 3.3 | 实现`SystemStateProbe` | `src/prome/perception/verification_probes.py` | ~40行 |
| 3.4 | 实现`EventProbe` | `src/prome/perception/verification_probes.py` | ~40行 |
| 3.5 | 实现`CausalChainVerifier` | `src/prome/loops/causal_chain_verifier.py` | ~60行 |
| 3.6 | 修改Planner生成验证链 | `src/prome/brains/planner.py` | ~50行 |
| 3.7 | 集成到Inner Loop | `src/prome/loops/inner.py` | ~40行 |
| 3.8 | 单元测试 | `tests/perception/test_probes.py` | ~100行 |

### 验收标准

- [ ] 三种探针（Visual/System/Event）正常工作
- [ ] 复杂操作验证准确率>85%
- [ ] 验证失败时能定位到具体失败步骤
- [ ] 验证链平均长度2-3步，无无限循环
- [ ] 探针误报率<10%

### 过渡条件

局部因果链稳定运行4周，积累足够状态转移数据（>500个验证记录） → 进入阶段4。

---

## 阶段4：轻量世界模型（16-24周+）

### 目标

实现DC2的世界模型能力，裁剪为工程可实现版本。

### 交付物

1. 状态转移表（SimpleWorldModel）
2. 预测驱动验证策略
3. 持续学习机制

### 详细设计

#### 1. 轻量世界模型

**文件**：`src/prome/brains/world_model.py`（新增）

```python
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

@dataclass
class TransitionStats:
    success_count: int = 0
    failure_count: int = 0
    total_time: float = 0.0
    common_failures: List[str] = field(default_factory=list)
    
    @property
    def success_rate(self) -> float:
        total = self.success_count + self.failure_count
        return self.success_count / total if total > 0 else 0.5
    
    @property
    def avg_time(self) -> float:
        total = self.success_count + self.failure_count
        return self.total_time / total if total > 0 else 0.0

@dataclass
class Prediction:
    success_probability: float
    expected_time: float
    risk_points: List[str]
    recommended_verification: str  # "skip", "rule", "llm"

class SimpleWorldModel:
    """轻量世界模型（基于状态转移表）"""
    
    def __init__(self):
        # (task_type, action_type) -> TransitionStats
        self.transitions: Dict[Tuple[str, str], TransitionStats] = defaultdict(TransitionStats)
    
    def record_transition(self, task_type: str, action_type: str, 
                       success: bool, time_taken: float, failure_reason: Optional[str] = None):
        """记录状态转移"""
        key = (task_type, action_type)
        stats = self.transitions[key]
        
        if success:
            stats.success_count += 1
        else:
            stats.failure_count += 1
            if failure_reason and failure_reason not in stats.common_failures:
                stats.common_failures.append(failure_reason)
        
        stats.total_time += time_taken
    
    def predict(self, task_type: str, action_type: str) -> Prediction:
        """预测动作效果"""
        key = (task_type, action_type)
        
        if key in self.transitions:
            stats = self.transitions[key]
            return Prediction(
                success_probability=stats.success_rate,
                expected_time=stats.avg_time,
                risk_points=stats.common_failures[:3],  # 前3个常见失败原因
                recommended_verification=self._recommend_verification(stats)
            )
        
        # 无历史数据：中等不确定性
        return Prediction(
            success_probability=0.5,
            expected_time=0.0,
            risk_points=["无历史数据"],
            recommended_verification="rule"
        )
    
    def _recommend_verification(self, stats: TransitionStats) -> str:
        """推荐验证策略"""
        if stats.success_rate > 0.95 and stats.success_count > 50:
            return "skip"
        elif stats.success_rate > 0.8:
            return "rule"
        else:
            return "llm"  # 高不确定性需要LLM验证
```

#### 2. 预测驱动验证

**文件**：`src/prome/loops/inner.py`

```python
async def _predict_and_verify(self, step: Step) -> VerificationResult:
    """预测驱动验证"""
    # 获取世界模型预测
    prediction = self.world_model.predict(step.task_type, step.action_type)
    
    # 根据预测选择验证策略
    if prediction.recommended_verification == "skip":
        return VerificationResult(status="skipped", reason="high_confidence_prediction")
    
    elif prediction.recommended_verification == "rule":
        return await self.basic_verifier.verify(step.expected_outcome)
    
    else:  # "llm"
        return await self.llm_verifier.verify(step.expected_outcome, 
                                             risk_points=prediction.risk_points)
```

#### 3. 持续学习机制

验证结果自动更新世界模型：

```python
# 在Inner Loop的step()方法中
async def step(self, ...) -> StepResult:
    # 执行...
    result = await self.actor.execute(action_edge)
    
    # 验证...
    verification_result = await self._predict_and_verify(step)
    
    # 更新世界模型
    self.world_model.record_transition(
        task_type=step.task_type,
        action_type=action_edge.action_type,
        success=verification_result.status == "success",
        time_taken=result.execution_time_ms / 1000,
        failure_reason=verification_result.message if verification_result.status == "failed" else None
    )
    
    return StepResult(...)
```

### 实施步骤

| 步骤 | 操作 | 文件 | 预估行数 |
|------|------|------|----------|
| 4.1 | 实现`SimpleWorldModel`类 | `src/prome/brains/world_model.py` | ~100行 |
| 4.2 | 实现`record_transition`方法 | `src/prome/brains/world_model.py` | ~30行 |
| 4.3 | 实现`predict`方法 | `src/prome/brains/world_model.py` | ~40行 |
| 4.4 | 实现预测驱动验证策略 | `src/prome/loops/inner.py` | ~30行 |
| 4.5 | 集成持续学习机制 | `src/prome/loops/inner.py` | ~20行 |
| 4.6 | 世界模型持久化 | `src/prome/brains/world_model.py` | ~40行 |
| 4.7 | 单元测试 | `tests/brains/test_world_model.py` | ~100行 |
| 4.8 | 集成测试 | `tests/loops/test_prediction_verification.py` | ~80行 |

### 验收标准

- [ ] 世界模型预测准确率>60%（初期）
- [ ] 基于预测的验证策略比随机验证效率提升>30%
- [ ] 世界模型可持久化加载
- [ ] 持续学习机制正常工作（验证结果自动更新模型）
- [ ] 无内存泄漏（转移表大小可控）

### 长期优化方向

- 引入时间衰减因子（近期数据权重更高）
- 支持环境变化检测（自动重置过时数据）
- 探索强化学习优化验证策略

---

## 总体风险评估与缓解

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| 阶段1验证误报率高 | 高 | 中 | 误报只记录不阻断，人工复核校正 |
| 不确定性评估不准确 | 中 | 高 | 保留探索-利用策略，10%强制验证 |
| 环境剧变导致历史数据失效 | 低 | 高 | 定期基准测试，检测到剧变时重置不确定性 |
| 验证延迟影响用户体验 | 中 | 中 | 阶段2+控制验证覆盖率<50%，延迟<30% |
| 探针组合爆炸 | 低 | 中 | 限制每步验证链长度≤3，按需组合 |
| 世界模型过拟合 | 中 | 低 | 使用平滑因子，避免过度依赖历史 |

---

## 与现有架构的集成总结

| 阶段 | 修改模块 | 新增模块 | 修改量 | 向后兼容性 |
|------|----------|----------|--------|------------|
| 阶段0 | `planner.py`, `inner.py` | `expected_outcome.py` | ~120行 | 完全兼容 |
| 阶段1 | `inner.py`, `failure_tracker.py` | `basic_verifier.py` | ~290行 | 向后兼容 |
| 阶段2 | `capability_assessor.py`, `inner.py` | - | ~230行 | 向后兼容（新字段默认值） |
| 阶段3 | `planner.py`, `inner.py`, `unified_perception.py` | `verification_probes.py`, `causal_chain_verifier.py` | ~400行 | 向后兼容 |
| 阶段4 | `inner.py` | `world_model.py` | ~440行 | 向后兼容 |

**总代码量**：约1480行新增/修改代码

---

## 附录：关键概念对照表

| 概念 | 定义 | 所属阶段 |
|------|------|----------|
| `ExpectedOutcome` | 结构化的预期结果定义 | 阶段0 |
| `verification_type` | 验证类型（skip/visual/state/custom） | 阶段0 |
| `BasicVerifier` | 基础规则验证器 | 阶段1 |
| `uncertainty` | 不确定性评分（0.0-1.0） | 阶段2 |
| `data_sufficiency` | 数据充足度（0.0-1.0） | 阶段2 |
| 探索-利用策略 | 10%探索率强制验证 | 阶段2 |
| `VerificationProbe` | 验证探针协议 | 阶段3 |
| `CausalChainVerifier` | 局部因果链验证器 | 阶段3 |
| `SimpleWorldModel` | 轻量世界模型（状态转移表） | 阶段4 |
| 预测驱动验证 | 基于世界模型预测选择验证策略 | 阶段4 |

---

## 修订历史

| 版本 | 日期 | 修改内容 | 修改人 |
|------|------|----------|--------|
| v1.0 | 2026-04-16 | 初始版本，五阶段渐进计划 | AI Assistant |
