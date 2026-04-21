# EXP_001 问题与限制清单

> **实验编号**: EXP-001
> **创建日期**: 2026-04-17
> **状态**: 活跃

---

## 一、FAIL问题

### FAIL-001: A1.4 EventBus优先级顺序与预期不符

| 属性 | 值 |
|------|-----|
| **严重等级** | 🟡 低 |
| **优先级** | P1 |
| **状态** | 待修复 |
| **发现时间** | 2026-04-17 08:50 |
| **模块** | EventBus |
| **文件** | `src/prome/core/event_bus.py` |

**问题描述**:
EventBus的优先级排序顺序与测试预期不符。测试预期高优先级（priority=10）先执行，但实际低优先级（priority=1）先执行。

**根因分析**:
```python
# 当前实现（第83-84行）
self._subscribers.setdefault(evt, []).append((priority, handler))
self._subscribers[evt].sort(key=lambda x: x[0])  # 升序排序
```

**修复建议**:
```python
# 修改为降序排序
self._subscribers[evt].sort(key=lambda x: x[0], reverse=True)
```

**影响范围**:
- 所有使用priority参数的订阅者
- 不影响无priority参数的订阅

---

### FAIL-002: L4.1-L4.3 password字段未脱敏

| 属性 | 值 |
|------|-----|
| **严重等级** | 🔴 高 |
| **优先级** | P0 |
| **状态** | 待修复 |
| **发现时间** | 2026-04-17 08:55 |
| **模块** | EventBus |
| **文件** | `src/prome/core/event_bus.py` |

**问题描述**:
INQUIRY_ANSWERED事件中，api_key字段脱敏成功（变为`***`），但password字段未脱敏，保留了原始值。

**根因分析**:
```python
# 当前实现（第133-136行）
def _sanitize(self, evt: str, data: Dict[str, Any]) -> Dict[str, Any]:
    if evt in _SENSITIVE_EVENTS:
        return {k: ("***" if "key" in k.lower() else v) for k, v in data.items()}
    return data
```

仅检查`"key" in k.lower()`，未覆盖password/secret/token等敏感字段。

**修复建议**:
```python
_SENSITIVE_PATTERNS = ["key", "password", "secret", "token", "credential", "auth"]

def _sanitize(self, evt: str, data: Dict[str, Any]) -> Dict[str, Any]:
    if evt in _SENSITIVE_EVENTS:
        return {
            k: ("***" if any(p in k.lower() for p in _SENSITIVE_PATTERNS) else v) 
            for k, v in data.items()
        }
    return data
```

**影响范围**:
- 所有敏感事件（ERROR_OCCURRED, INQUIRY_ANSWERED）
- 安全风险：可能泄露用户密码等敏感信息

---

## 二、ERROR问题（导入/实例化错误）

### ERROR-001: B1 UnifiedMemorySystem异步调用错误

| 属性 | 值 |
|------|-----|
| **严重等级** | 🟡 中 |
| **优先级** | P1 |
| **状态** | 待调查 |
| **错误信息** | `object NoneType can't be used in 'await' expression` |

**可能原因**:
- UnifiedMemorySystem的某些方法不是async或返回None
- 需要检查具体方法实现

---

### ERROR-002: B2/E UnifiedSkillExecutor导入错误

| 属性 | 值 |
|------|-----|
| **严重等级** | 🟡 中 |
| **优先级** | P1 |
| **状态** | 待调查 |
| **错误信息** | `cannot import name 'UnifiedSkillExecutor' from 'prome.skills.executor'` |

**可能原因**:
- 实际类名不是UnifiedSkillExecutor
- 需要检查`prome.skills.executor`模块的实际导出

---

### ERROR-003: C KnowledgeLevel未导入

| 属性 | 值 |
|------|-----|
| **严重等级** | 🟢 低 |
| **优先级** | P2 |
| **状态** | 测试脚本问题 |
| **错误信息** | `name 'KnowledgeLevel' is not defined` |

**原因**: 测试脚本导入语句遗漏KnowledgeLevel
**修复**: 添加`from prome.foundation.schemas import KnowledgeLevel`

---

### ERROR-004~007: 三脑架构实例化错误

| 模块 | 缺少参数 | 严重等级 | 优先级 |
|------|---------|---------|--------|
| Actor | mouse | 🟡 中 | P1 |
| Planner | store | 🟡 中 | P1 |
| Archivist | store, llm | 🟡 中 | P1 |
| CapabilityAssessor | memory | 🟡 中 | P1 |

**原因**: 这些模块采用依赖注入设计，需要传入依赖对象
**影响**: 无法进行无依赖单元测试
**建议**: 
1. 提供Mock对象进行单元测试
2. 或提供工厂方法创建默认实例

---

### ERROR-008: F OuterLoop导入错误

| 属性 | 值 |
|------|-----|
| **严重等级** | 🟡 中 |
| **优先级** | P1 |
| **状态** | 待调查 |
| **错误信息** | `cannot import name 'OuterLoop' from 'prome.loops.outer'` |

---

### ERROR-009: G L0ToL1Distiller导入错误

| 属性 | 值 |
|------|-----|
| **严重等级** | 🟡 中 |
| **优先级** | P1 |
| **状态** | 待调查 |
| **错误信息** | `cannot import name 'L0ToL1Distiller' from 'prome.distillation.l0_to_l1'` |

---

### ERROR-010: I CausalChainManager导入错误

| 属性 | 值 |
|------|-----|
| **严重等级** | 🟡 中 |
| **优先级** | P1 |
| **状态** | 待调查 |
| **错误信息** | `cannot import name 'CausalChainManager' from 'prome.memory.causal_chain'` |

---

### ERROR-011: J BanditStrategy导入错误

| 属性 | 值 |
|------|-----|
| **严重等级** | 🟡 中 |
| **优先级** | P1 |
| **状态** | 待调查 |
| **错误信息** | `cannot import name 'BanditStrategy' from 'prome.rl.action_strategies'` |

---

### ERROR-012: K infer_verification_type导入错误

| 属性 | 值 |
|------|-----|
| **严重等级** | 🟡 中 |
| **优先级** | P1 |
| **状态** | 待调查 |
| **错误信息** | `cannot import name 'infer_verification_type' from 'prome.loops.expected_outcome_utils'` |

---

## 三、已知预存问题（不阻塞实验）

| 问题 | 影响范围 | 状态 | 备注 |
|------|---------|------|------|
| pydantic v2 model_type验证错误 | test_unified_engine.py | 已知 | 需升级测试或调整模型 |
| `_default_decide`方法不存在 | test_unified_engine.py | 已知 | 方法已被移除 |
| `_is_goal_achieved`方法不存在 | test_unified_engine.py | 已知 | 方法已被移除 |
| protobuf/descriptor版本冲突 | test_auth.py | 已知 | 环境依赖问题 |
| admin模块IncEx导入错误 | tests/admin | 已知 | pydantic版本不兼容 |

---

## 四、实验限制

### 4.1 测试覆盖限制

1. **实例化限制**: 部分模块需要依赖注入，未进行完整实例化测试
2. **异步测试**: 部分异步方法未在正确的async上下文中测试
3. **集成深度**: 跨系统集成测试主要验证模块存在性，未进行深度端到端测试
4. **API假设**: 部分测试基于假设的类名/函数名

### 4.2 环境限制

1. Python版本: 3.9
2. 依赖库版本: pydantic >=2.0
3. 测试框架: asyncio

---

## 五、修复计划

| 优先级 | 问题 | 预计修复时间 | 负责人 |
|--------|------|------------|--------|
| P0 | FAIL-002 password脱敏 | 立即 | 安全团队 |
| P1 | FAIL-001 优先级顺序 | 近期 | 核心开发 |
| P1 | ERROR-001~012 导入/实例化错误 | 近期 | 测试团队 |
| P2 | ERROR-003 测试脚本问题 | 下次迭代 | 测试团队 |

---

**文档更新时间**: 2026-04-17
**文档版本**: v1.0
