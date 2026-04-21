# EXP-002 问题清单

> **实验编号**: EXP-002
> **创建时间**: 2026-04-17
> **问题总数**: 3

---

## 一、问题汇总

| 问题编号 | 优先级 | 模块 | 问题描述 | 状态 |
|---------|--------|------|---------|------|
| H-001 | 🔴 P0 | Core/Brains | `__init__.py` 相对导入导致模块加载失败 | ⚠️ 已知 |
| H-002 | 🟡 P1 | Brains | CapabilityAssessor 要求 State 对象而非字符串 | ⚠️ 已知 |
| H-003 | 🟡 P1 | Core | UnifiedMemorySystem 缺少 `query_count_by_type` 方法 | ⚠️ 已知 |

---

## 二、详细问题描述

### H-001: `__init__.py` 相对导入导致模块加载失败

**问题描述**: 
当通过 `importlib.util` 加载 `prome.core.unified_memory` 或 `prome.loops.inner` 等模块时，触发 `__init__.py` 中的三级相对导入，导致 `ImportError: attempted relative import beyond top-level package`。

**根因分析**:
- `prome/core/__init__.py` 导入了 `council_minimal.py`
- `council_minimal.py` 使用 `from ...foundation.schemas import Action, State`
- 当模块被动态加载时，包层级不完整，相对导入越界

**影响范围**:
- UnifiedMemorySystem 无法直接实例化
- InnerLoop 无法直接加载
- 任何依赖 `prome.core.__init__` 的模块

**当前规避方案**:
使用不注册到 `sys.modules` 的动态加载方式，绕过 `__init__.py`。

**建议修复**:
1. 将 `council_minimal.py` 的三级相对导入改为绝对导入
2. 或从 `prome/core/__init__.py` 中移除对 `council_minimal` 的导入

---

### H-002: CapabilityAssessor 要求 State 对象而非字符串

**问题描述**: 
`CapabilityAssessor.assess()` 方法期望接收 State 对象（具有 `.features` 属性），但实验传入字符串任务描述，导致 `'str' object has no attribute 'features'` 警告。

**根因分析**:
- `assess(task)` 方法签名要求 `task: Any`，但内部调用 `_calculate_skill_match(task_description)` 期望 State 对象
- 方法内部访问 `task.features` 时失败

**影响范围**:
- 能力评估降级使用默认值 0.5
- 置信度输出为 LOW

**建议修复**:
在 `assess()` 方法中添加类型判断，若输入为字符串则自动包装为 State 对象。

---

### H-003: UnifiedMemorySystem 缺少 `query_count_by_type` 方法

**问题描述**: 
CapabilityAssessor 调用 `memory.query_count_by_type()` 方法，但 UnifiedMemorySystem 未实现该方法，导致 `'UnifiedMemorySystem' object has no attribute 'query_count_by_type'` 警告。

**根因分析**:
- CapabilityAssessor 期望 Memory 系统提供统计查询接口
- UnifiedMemorySystem 未实现该方法

**影响范围**:
- 历史成功率计算降级使用默认值 0.5
- 知识覆盖度计算降级使用默认值 0.5

**建议修复**:
在 UnifiedMemorySystem 中添加 `query_count_by_type()` 方法，返回指定类型的日志数量。

---

## 三、实验发现的 API 差异

| 预期 API | 实际 API | 模块 | 影响 |
|---------|---------|------|------|
| `assess_capability()` | `assess()` | CapabilityAssessor | 实验脚本需要更新 |
| `get_stats()` | `get_statistics()` | FailureTracker | 实验脚本需要更新 |
| `analyze_trend()` | `get_failure_patterns()` | FailureTracker | 实验脚本需要更新 |
| `record_failure(log)` | `record_failure(task_id, reason)` | FailureTracker | 实验脚本需要更新 |

---

## 四、环境依赖状态

| 依赖 | 状态 | 版本 |
|------|------|------|
| pyautogui | ✅ 已安装 | 0.9.54 |
| paddleocr | ✅ 已安装 | - |
| chromadb | ✅ 已安装 | 1.5.7 |
| ollama | ✅ 已安装 | 0.20.7 |
| playwright | ❌ 未安装 | - |
| pywin32 | ❌ 未安装 | - |

---

**问题清单创建时间**: 2026-04-17
**最后更新**: 2026-04-17
