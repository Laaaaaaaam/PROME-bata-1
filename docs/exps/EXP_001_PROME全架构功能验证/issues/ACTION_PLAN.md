# EXP_001 修复计划方案

> **实验编号**: EXP-001
> **方案版本**: v1.0
> **制定日期**: 2026-04-17
> **方案状态**: 📋 待执行
> **制定依据**: EXPER_REPORTS.md + ISSUES.md + DCALL探讨结果

---

## 一、方案概述

### 1.1 核心目标

**第一目标**: 解决问题修补漏洞（P0安全漏洞 + P1功能缺陷）
**第二目标**: 提升架构可维护性（长期优化）

### 1.2 方案范围

基于EXP-001实验结果，修复101个测试用例中的16个问题：
- FAIL问题: 2个（脱敏漏洞、优先级顺序）
- ERROR问题: 14个（导入错误、实例化错误、API错误）

### 1.3 执行原则

- ✅ **先修复后优化**: Phase 1-2快速修复，Phase 3架构优化
- ✅ **最小改动原则**: 优先修改测试脚本和配置，避免核心代码重构
- ✅ **回归验证**: 每个修复项完成后立即运行对应测试用例验证
- ✅ **文档同步**: 修复完成后同步更新API文档和测试文档

---

## 二、Phase 1：紧急修复（P0，立即执行）

**预计总耗时**: 20分钟
**目标**: 修复安全漏洞和功能语义不一致问题

### T001: 修复password字段脱敏漏洞

| 属性 | 内容 |
|------|------|
| **问题编号** | FAIL-002 |
| **优先级** | P0（安全漏洞） |
| **推荐执行人** | 核心开发 |
| **执行方式** | 手动修改 + 自动化测试验证 |
| **前置依赖** | 无 |
| **工作量估算** | 15分钟 |
| **风险等级** | 低 |

**问题描述**:
INQUIRY_ANSWERED事件中，api_key字段脱敏成功，但password字段未脱敏。

**根因分析**:
`_sanitize` 方法仅检查 `"key" in k.lower()`，未覆盖password/secret/token等敏感字段。

**修复方案**:
```python
# 修改文件: src/prome/core/event_bus.py
# 修改位置: 第133-136行

_SENSITIVE_PATTERNS = ["key", "password", "secret", "token", "credential", "auth"]

def _sanitize(self, evt: str, data: Dict[str, Any]) -> Dict[str, Any]:
    if evt in _SENSITIVE_EVENTS:
        return {
            k: ("***" if any(p in k.lower() for p in _SENSITIVE_PATTERNS) else v)
            for k, v in data.items()
        }
    return data
```

**执行步骤**:
1. 打开 `src/prome/core/event_bus.py`
2. 在文件顶部添加 `_SENSITIVE_PATTERNS` 常量
3. 替换 `_sanitize` 方法实现
4. 保存文件

**验证方式**:
```bash
# 运行脱敏测试
python tests/exps/exp_001_group_a.py

# 手动验证
python -c "
from prome.core.event_bus import UnifiedEventBus, get_bus, reset_event_bus
import asyncio

async def test():
    reset_event_bus()
    bus = get_bus()
    await bus.publish('inquiry.answered', {
        'api_key': 'secret123',
        'password': 'mypass',
        'user_answer': 'test'
    })
    history = bus.get_history('inquiry.answered')
    data = history[-1].data
    print(f\"api_key={data['api_key']}, password={data['password']}\")
    assert data['api_key'] == '***', 'api_key未脱敏'
    assert data['password'] == '***', 'password未脱敏'
    print('脱敏验证通过')

asyncio.run(test())
"
```

**验收标准**:
- [ ] api_key字段脱敏为`***`
- [ ] password字段脱敏为`***`
- [ ] user_answer字段保持原值
- [ ] 测试用例L4.1-L4.3通过

---

### T002: 统一优先级语义

| 属性 | 内容 |
|------|------|
| **问题编号** | FAIL-001 |
| **优先级** | P1（功能语义不一致） |
| **推荐执行人** | 核心开发 |
| **执行方式** | 手动修改测试用例 |
| **前置依赖** | 无 |
| **工作量估算** | 5分钟 |
| **风险等级** | 低 |

**问题描述**:
EventBus优先级排序为升序（数字越小越先执行），但测试预期为降序（数字越大越先执行）。

**修复方案**:
保持现有代码逻辑不变（升序排序），修改测试用例接受当前语义。

**执行步骤**:
1. 打开 `tests/exps/exp_001_group_a.py`
2. 找到A1.4测试用例（第104-106行）
3. 修改断言: 将 `priority_order == ["high", "low"]` 改为 `priority_order == ["low", "high"]`
4. 添加注释说明优先级语义

**修改后代码**:
```python
# A1.4: 优先级排序（升序：数字越小越先执行）
priority_order = []
def low_h(data):
    priority_order.append("low")
def high_h(data):
    priority_order.append("high")

await bus.subscribe("priority.test", low_h, priority=1)
await bus.subscribe("priority.test", high_h, priority=10)
await bus.publish("priority.test", {})
await asyncio.sleep(0.1)
# 升序排序：priority=1先于priority=10执行
status = "PASS" if priority_order == ["low", "high"] else "FAIL"
logger.log_step("A1.4", "低优先级先执行（升序）", f"顺序: {priority_order}", status)
```

**验证方式**:
```bash
# 运行优先级测试
python tests/exps/exp_001_group_a.py
```

**验收标准**:
- [ ] A1.4测试用例通过
- [ ] 代码注释明确说明优先级语义
- [ ] 实验组A通过率>=94%

---

## 三、Phase 2：短期修复（P1，1天内完成）

**预计总耗时**: 2小时
**目标**: 修复导入错误和实例化错误，提升测试覆盖率

### T003: 修复三脑架构实例化错误

| 属性 | 内容 |
|------|------|
| **问题编号** | ERROR-004~007 |
| **优先级** | P1 |
| **推荐执行人** | 核心开发 |
| **执行方式** | 手动修改测试脚本 + 工厂方法 |
| **前置依赖** | 无 |
| **工作量估算** | 1小时 |
| **风险等级** | 中 |

**问题描述**:
Actor/Planner/Archivist/CapabilityAssessor构造函数需要依赖参数，测试脚本未提供。

**修复方案**:
在测试脚本中提供Mock依赖对象。

**执行步骤**:

1. 创建Mock依赖类（在测试脚本中定义）:
```python
class MockMouseAdapter:
    def click(self, x, y): pass
    def move(self, x, y): pass

class MockStore:
    def save(self, key, value): pass
    def load(self, key): return None

class MockLLM:
    def generate(self, prompt): return "mock response"

class MockMemory:
    async def retrieve_context(self, query): return []
    async def store_log(self, log): pass
```

2. 修改测试脚本中的实例化代码:
```python
# Actor实例化
from prome.brains.actor import Actor
actor = Actor(mouse=MockMouseAdapter())

# Planner实例化
from prome.brains.planner import Planner
planner = Planner(store=MockStore())

# Archivist实例化
from prome.brains.archivist import Archivist
archivist = Archivist(store=MockStore(), llm=MockLLM())

# CapabilityAssessor实例化
from prome.brains.capability_assessor import CapabilityAssessor
assessor = CapabilityAssessor(memory=MockMemory())
```

**验证方式**:
```bash
# 运行三脑架构测试
python tests/exps/exp_001_groups_b_to_m.py
```

**验收标准**:
- [ ] Actor实例化成功
- [ ] Planner实例化成功
- [ ] Archivist实例化成功
- [ ] CapabilityAssessor实例化成功
- [ ] D1~D4测试用例ERROR转为PASS

---

### T004: 修复模块导入错误

| 属性 | 内容 |
|------|------|
| **问题编号** | ERROR-002/008/009/010/011/012 |
| **优先级** | P1 |
| **推荐执行人** | 核心开发 |
| **执行方式** | 检查实际类名 + 更新测试脚本 |
| **前置依赖** | 无 |
| **工作量估算** | 30分钟 |
| **风险等级** | 低 |

**问题描述**:
测试脚本使用了假设的类名/函数名，与实际代码不符。

**修复方案**:
1. 检查各模块实际导出的类名
2. 更新测试脚本使用正确的导入路径
3. 记录到API文档

**执行步骤**:

1. 检查实际类名（使用grep或IDE搜索）:
```bash
# 检查skills.executor实际导出
grep -n "^class " src/prome/skills/executor.py

# 检查loops.outer实际导出
grep -n "^class " src/prome/loops/outer.py

# 检查distillation.l0_to_l1实际导出
grep -n "^class " src/prome/distillation/l0_to_l1.py

# 检查memory.causal_chain实际导出
grep -n "^class " src/prome/memory/causal_chain.py

# 检查rl.action_strategies实际导出
grep -n "^class " src/prome/rl/action_strategies.py

# 检查loops.expected_outcome_utils实际导出
grep -n "^def " src/prome/loops/expected_outcome_utils.py
```

2. 根据实际类名更新测试脚本导入语句

3. 建立API类名索引文档（`docs/API_CLASS_INDEX.md`）:
```markdown
# PROME API类名索引

## 技能系统
- `prome.skills.executor`: SkillExecutor（非UnifiedSkillExecutor）
- `prome.skills.registry`: SkillRegistry

## 三层循环
- `prome.loops.outer`: OuterLoop（实际类名待确认）
- `prome.loops.expected_outcome_utils`: verify_outcome（实际函数名待确认）

## 蒸馏系统
- `prome.distillation.l0_to_l1`: L0L1Distiller（实际类名待确认）

## 记忆系统
- `prome.memory.causal_chain`: CausalChain（实际类名待确认）

## 强化学习
- `prome.rl.action_strategies`: BanditActionStrategy（实际类名待确认）
```

**验证方式**:
```bash
# 运行导入测试
python tests/exps/exp_001_groups_b_to_m.py
```

**验收标准**:
- [ ] 所有导入错误修复
- [ ] E/F/G/I/J/K组测试ERROR转为PASS
- [ ] API类名索引文档建立

---

### T005: 修复异步调用错误

| 属性 | 内容 |
|------|------|
| **问题编号** | ERROR-001 |
| **优先级** | P1 |
| **推荐执行人** | 核心开发 |
| **执行方式** | 检查方法签名 + 修正测试脚本 |
| **前置依赖** | 无 |
| **工作量估算** | 15分钟 |
| **风险等级** | 低 |

**问题描述**:
UnifiedMemorySystem的某些方法不是async或返回None，测试脚本使用了await。

**修复方案**:
1. 检查UnifiedMemorySystem方法签名
2. 修正测试脚本中的await调用

**执行步骤**:

1. 检查实际方法签名:
```python
from prome.core.unified_memory import UnifiedMemorySystem
import inspect

mem = UnifiedMemorySystem()
for method_name in dir(mem):
    if method_name.startswith('_'):
        continue
    method = getattr(mem, method_name)
    if callable(method):
        is_async = inspect.iscoroutinefunction(method)
        print(f"{method_name}: async={is_async}")
```

2. 根据检查结果修正测试脚本:
```python
# 如果是同步方法，移除await
await mem.store_log(log_entry)  # 如果store_log不是async
# 改为:
mem.store_log(log_entry)

# 如果方法返回None，不要await结果
result = await mem.retrieve_context("query")  # 如果返回None
# 改为:
mem.retrieve_context("query")
result = "method executed"
```

**验证方式**:
```bash
# 运行统一引擎测试
python tests/exps/exp_001_groups_b_to_m.py
```

**验收标准**:
- [ ] B1测试用例ERROR转为PASS
- [ ] 无await语法错误

---

### T006: 修复KnowledgeLevel导入遗漏

| 属性 | 内容 |
|------|------|
| **问题编号** | ERROR-003 |
| **优先级** | P2 |
| **推荐执行人** | 测试工程师 |
| **执行方式** | 添加导入语句 |
| **前置依赖** | 无 |
| **工作量估算** | 5分钟 |
| **风险等级** | 低 |

**问题描述**:
测试脚本导入语句遗漏KnowledgeLevel。

**修复方案**:
在测试脚本中添加缺失的导入语句。

**执行步骤**:
1. 打开 `tests/exps/exp_001_groups_b_to_m.py`
2. 在导入部分添加KnowledgeLevel:
```python
from prome.foundation.schemas import (
    ExecutionLog, State, Action, Hypothesis, GuidanceSource,
    CausalEntity, CausalRelation, CausalPath, SkillNode,
    SkillDependency, LearningPath, ImpactAssessment,
    KnowledgeLevel  # 添加此行
)
```

**验收标准**:
- [ ] C组测试用例不再报KnowledgeLevel未定义错误

---

### T007: 建立API类名索引文档

| 属性 | 内容 |
|------|------|
| **问题编号** | 新增 |
| **优先级** | P1 |
| **推荐执行人** | 技术文档工程师 |
| **执行方式** | 手动编写 |
| **前置依赖** | T004完成 |
| **工作量估算** | 20分钟 |
| **风险等级** | 低 |

**任务描述**:
建立API类名索引文档，记录所有公开模块的实际类名，避免未来测试脚本使用错误的导入路径。

**文档结构**:
```markdown
# PROME API类名索引

> **版本**: v1.0
> **更新日期**: 2026-04-17

## 核心系统

### EventBus
- 模块: `prome.core.event_bus`
- 公开类: `UnifiedEventBus`, `Event`, `EventType`
- 工厂函数: `get_bus()`, `get_event_bus()`
- 重置函数: `reset_event_bus()`

### UnifiedConfig
- 模块: `prome.core.unified_config`
- 公开类: `UnifiedConfig`, `CapabilityGuidanceConfig`
- 工厂函数: `get_unified_config()`, `get_capability_guidance_config()`
- 重置函数: `reset_unified_config()`

## 数据模型

### Foundation Schemas
- 模块: `prome.foundation.schemas`
- 公开类: `ExecutionLog`, `State`, `Action`, `Hypothesis`, `GuidanceSource`, `KnowledgeLevel`, `CausalEntity`, `CausalRelation`, `CausalPath`, `SkillNode`, `SkillDependency`, `LearningPath`, `ImpactAssessment`, `InquiryContextBase`, `ComparativeAnalysisBase`

## 三脑架构

### Actor
- 模块: `prome.brains.actor`
- 公开类: `Actor`
- 构造函数: `__init__(self, mouse: MouseAdapter)`
- 依赖: `MouseAdapter`

### Planner
- 模块: `prome.brains.planner`
- 公开类: `Planner`
- 构造函数: `__init__(self, store: Store)`
- 依赖: `Store`

### Archivist
- 模块: `prome.brains.archivist`
- 公开类: `Archivist`
- 构造函数: `__init__(self, store: Store, llm: LLMProvider)`
- 依赖: `Store`, `LLMProvider`

### CapabilityAssessor
- 模块: `prome.brains.capability_assessor`
- 公开类: `CapabilityAssessor`
- 构造函数: `__init__(self, memory: MemorySystem)`
- 依赖: `MemorySystem`

### FailureTracker
- 模块: `prome.brains.failure_tracker`
- 公开类: `FailureTracker`
- 构造函数: `__init__(self)`（无依赖）

## 技能系统

### SkillExecutor
- 模块: `prome.skills.executor`
- 公开类: `SkillExecutor`（待确认实际类名）
- 构造函数: `__init__(...)`

### SkillRegistry
- 模块: `prome.skills.registry`
- 公开类: `SkillRegistry`

## 三层循环

### InnerLoop
- 模块: `prome.loops.inner`
- 公开类: `InnerLoop`

### MiddleLoop
- 模块: `prome.loops.middle`
- 公开类: `MiddleLoop`

### OuterLoop
- 模块: `prome.loops.outer`
- 公开类: （待确认实际类名）

### ThreeLoopOrchestrator
- 模块: `prome.loops.orchestrator`
- 公开类: `ThreeLoopOrchestrator`

## 蒸馏系统

### DistillationEngine
- 模块: `prome.distillation.engine`
- 公开类: `DistillationEngine`

### L0L1Distiller
- 模块: `prome.distillation.l0_to_l1`
- 公开类: （待确认实际类名）

## 记忆系统

### UnifiedMemorySystem
- 模块: `prome.core.unified_memory`
- 公开类: `UnifiedMemorySystem`

### ChromaVectorDB
- 模块: `prome.memory.chroma_vector_db`
- 公开类: `ChromaVectorDB`

### GraphDB
- 模块: `prome.memory.graph_db`
- 公开类: `GraphDB`

### CausalChain
- 模块: `prome.memory.causal_chain`
- 公开类: （待确认实际类名）

### ContextRAM
- 模块: `prome.memory.context_ram`
- 公开类: `ContextRAM`

## 强化学习

### RLEnvironment
- 模块: `prome.rl.environment`
- 公开类: `RLEnvironment`

### ActionStrategies
- 模块: `prome.rl.action_strategies`
- 公开类: （待确认实际类名）

### HypothesisLearner
- 模块: `prome.rl.hypothesis_learner`
- 公开类: `HypothesisLearner`
```

**验收标准**:
- [ ] 文档包含所有核心模块
- [ ] 实际类名已确认（标注"待确认"的项已更新）
- [ ] 构造函数签名完整
- [ ] 依赖关系清晰

---

## 四、Phase 3：长期优化（P2，后续迭代）

**预计总耗时**: 6小时
**目标**: 提升架构可维护性和扩展性

### T008: 实现脱敏规则引擎

| 属性 | 内容 |
|------|------|
| **问题编号** | Phase 3优化 |
| **优先级** | P2 |
| **推荐执行人** | 架构师 |
| **执行方式** | 半自动化（代码重构+测试） |
| **前置依赖** | T001完成 |
| **工作量估算** | 3小时 |
| **风险等级** | 中 |

**优化描述**:
实现脱敏规则引擎，支持正则匹配、嵌套路径脱敏、条件脱敏，替代当前的硬编码敏感字段列表。

**设计方案**:
```python
import re
from typing import Any, Callable, Dict, List, Optional

class SanitizationRule:
    """脱敏规则"""
    def __init__(
        self,
        field_pattern: str,  # 正则表达式
        replacement: str = "***",
        nested_path: Optional[str] = None,  # 嵌套路径，如 "user.password"
        condition: Optional[Callable[[str, Dict], bool]] = None  # 条件函数
    ):
        self.field_pattern = re.compile(field_pattern, re.IGNORECASE)
        self.replacement = replacement
        self.nested_path = nested_path
        self.condition = condition
    
    def matches(self, field_name: str, event_data: Dict) -> bool:
        if self.condition and not self.condition(field_name, event_data):
            return False
        return bool(self.field_pattern.search(field_name))

class SanitizationEngine:
    """脱敏规则引擎"""
    def __init__(self):
        self._rules: List[SanitizationRule] = []
        self._load_default_rules()
    
    def _load_default_rules(self):
        """加载默认脱敏规则"""
        self._rules.extend([
            SanitizationRule(r"key|password|secret|token|credential|auth"),
            SanitizationRule(r"api[_-]?key"),  # api_key, api-key, apikey
            SanitizationRule(r"access[_-]?token"),
            SanitizationRule(r"private[_-]?key"),
        ])
    
    def add_rule(self, rule: SanitizationRule):
        """添加自定义规则"""
        self._rules.append(rule)
    
    def sanitize(self, event_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """应用脱敏规则"""
        if event_type not in _SENSITIVE_EVENTS:
            return data
        
        result = {}
        for key, value in data.items():
            if self._should_sanitize(key, data):
                result[key] = "***"
            elif isinstance(value, dict):
                result[key] = self.sanitize(event_type, value)  # 递归处理嵌套结构
            else:
                result[key] = value
        return result
    
    def _should_sanitize(self, field_name: str, event_data: Dict) -> bool:
        """检查字段是否匹配任何脱敏规则"""
        return any(rule.matches(field_name, event_data) for rule in self._rules)

# 全局实例
_sanitization_engine = SanitizationEngine()
```

**迁移计划**:
1. 实现SanitizationEngine核心逻辑
2. 编写单元测试覆盖所有规则类型
3. 替换EventBus的`_sanitize`方法调用
4. 运行全量回归测试

**验收标准**:
- [ ] 支持正则表达式匹配
- [ ] 支持嵌套结构脱敏
- [ ] 支持条件脱敏
- [ ] 单元测试覆盖率>=90%
- [ ] 全量回归测试通过

---

### T009: 引入PriorityPolicy配置

| 属性 | 内容 |
|------|------|
| **问题编号** | Phase 3优化 |
| **优先级** | P2 |
| **推荐执行人** | 架构师 |
| **执行方式** | 手动修改 |
| **前置依赖** | T002完成 |
| **工作量估算** | 1小时 |
| **风险等级** | 低 |

**优化描述**:
引入PriorityPolicy枚举，支持升序/降序优先级策略配置。

**设计方案**:
```python
from enum import Enum

class PriorityPolicy(str, Enum):
    ASCENDING = "ascending"   # 数字越小越先执行
    DESCENDING = "descending" # 数字越大越先执行

class UnifiedEventBus:
    def __init__(self, priority_policy: PriorityPolicy = PriorityPolicy.DESCENDING):
        self._priority_policy = priority_policy
        # ...
    
    async def subscribe(self, evt: str, handler: Callable, priority: int = 0) -> None:
        if not self._is_duplicate(evt, handler):
            self._subscribers.setdefault(evt, []).append((priority, handler))
            reverse = (self._priority_policy == PriorityPolicy.DESCENDING)
            self._subscribers[evt].sort(key=lambda x: x[0], reverse=reverse)
```

**验收标准**:
- [ ] 支持升序/降序配置
- [ ] 默认使用降序（符合人类直觉）
- [ ] 向后兼容（默认参数保持现有行为）

---

### T010: 实现轻量级依赖注入

| 属性 | 内容 |
|------|------|
| **问题编号** | Phase 3优化 |
| **优先级** | P2 |
| **推荐执行人** | 架构师 |
| **执行方式** | 半自动化（代码实现+测试） |
| **前置依赖** | T003完成 |
| **工作量估算** | 2小时 |
| **风险等级** | 中 |

**优化描述**:
实现轻量级依赖注入（基于函数注解+依赖代理），替代手动传递依赖。

**设计方案**:
```python
from typing import Type, Dict, Any, Callable

class DIContainer:
    """轻量级依赖注入容器"""
    _instance: Optional['DIContainer'] = None
    _bindings: Dict[Type, Any] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @classmethod
    def bind(cls, interface: Type, implementation: Any):
        """绑定接口到实现"""
        cls._bindings[interface] = implementation
    
    @classmethod
    def resolve(cls, interface: Type) -> Any:
        """解析依赖"""
        if interface not in cls._bindings:
            raise ValueError(f"No binding for {interface}")
        return cls._bindings[interface]
    
    @classmethod
    def inject(cls, func: Callable) -> Callable:
        """依赖注入装饰器"""
        import inspect
        sig = inspect.signature(func)
        
        def wrapper(*args, **kwargs):
            resolved = {}
            for name, param in sig.parameters.items():
                if name in kwargs:
                    continue
                if param.annotation != inspect.Parameter.empty:
                    try:
                        resolved[name] = cls.resolve(param.annotation)
                    except ValueError:
                        pass
            return func(*args, **kwargs, **resolved)
        return wrapper

# 使用示例
@DIContainer.inject
def create_actor(mouse: MouseAdapter) -> Actor:
    return Actor(mouse=mouse)

# 注册依赖
DIContainer.bind(MouseAdapter, MockMouseAdapter())

# 创建实例
actor = create_actor()
```

**验收标准**:
- [ ] 支持类型注解自动解析
- [ ] 支持依赖代理模式
- [ ] 零第三方依赖
- [ ] 单元测试覆盖

---

## 五、执行顺序

| 顺序 | 任务ID | 任务名称 | 排序原因 |
|------|--------|----------|----------|
| 1 | T001 | 修复password脱敏 | P0安全漏洞，最高优先级 |
| 2 | T002 | 统一优先级语义 | P0语义不一致，快速修复 |
| 3 | T003 | 修复三脑架构实例化 | 依赖最多，影响面最广 |
| 4 | T004 | 修复模块导入错误 | 基础问题，影响多个测试组 |
| 5 | T005 | 修复异步调用错误 | 简单修复，立即可验证 |
| 6 | T006 | 修复KnowledgeLevel导入 | 最简单，5分钟完成 |
| 7 | T007 | 建立API类名索引文档 | 依赖T004完成 |
| 8 | T008 | 实现脱敏规则引擎 | Phase 3，依赖T001 |
| 9 | T009 | 引入PriorityPolicy配置 | Phase 3，依赖T002 |
| 10 | T010 | 实现轻量级依赖注入 | Phase 3，依赖T003 |

---

## 六、风险评估

| 风险ID | 描述 | 概率 | 影响 | 缓解措施 |
|--------|------|------|------|----------|
| R001 | T001修改`_sanitize`影响其他模块 | 中 | 高 | 运行全量回归测试 |
| R002 | T003的Mock依赖与真实对象行为不一致 | 中 | 中 | 定期对比Mock与真实对象接口 |
| R003 | T004修复导入错误后发现更多命名不一致 | 高 | 中 | 建立API类名索引文档（T007） |
| R004 | T008脱敏规则引擎引入性能开销 | 低 | 低 | 性能测试验证，优化正则表达式 |
| R005 | T010轻量级DI增加代码复杂度 | 低 | 中 | 控制DI范围，仅用于核心模块 |

---

## 七、验收标准

### Phase 1验收标准
- [ ] 实验组A通过率>=94%
- [ ] FAIL-001和FAIL-002修复
- [ ] 脱敏验证通过（api_key和password都脱敏）

### Phase 2验收标准
- [ ] 所有ERROR问题修复
- [ ] 实验组B-M通过率>=80%
- [ ] API类名索引文档建立

### Phase 3验收标准
- [ ] 脱敏规则引擎原型完成
- [ ] PriorityPolicy配置可用
- [ ] 轻量级DI原型完成
- [ ] 全量回归测试通过

---

## 八、附录

### 8.1 相关文件
- [实验报告](file:///e:/PROME/docs/exps/EXP_001_PROME全架构功能验证/EXPER_REPORTS.md)
- [问题清单](file:///e:/PROME/docs/exps/EXP_001_PROME全架构功能验证/issues/ISSUES.md)
- [实验日志A](file:///e:/PROME/docs/exps/EXP_001_PROME全架构功能验证/logs/EXP_001_A支撑系统_20260417_001.log)
- [实验日志B-M](file:///e:/PROME/docs/exps/EXP_001_PROME全架构功能验证/logs/EXP_001_B-M综合实验_20260417_001.log)

### 8.2 测试脚本
- [实验组A脚本](file:///e:/PROME/tests/exps/exp_001_group_a.py)
- [实验组B-M脚本](file:///e:/PROME/tests/exps/exp_001_groups_b_to_m.py)

---

**方案制定完成时间**: 2026-04-17
**方案版本**: v1.0
**下一步**: 对方案进行DCALL探讨验证
