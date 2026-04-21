# EXP_002 实验暂停检查报告

> **暂停时间**: 2026-04-17 18:06  
> **实验运行时长**: ~18 分钟 (17:48 - 18:06)  
> **暂停原因**: 用户请求

---

## 📊 实验状态检查

### 1. 采集数据情况

#### ✅ 成功采集的数据
- **执行前截图**: 1 张
  - 路径：`pre_execution_step_000_pre_execution.png`
  - 时间：2026-04-17 17:48:34
  - 状态：✅ 正常

- **系统快照**: 1 个
  - 路径：`snapshot_pre_execution_20260417_174834.json`
  - 时间：2026-04-17 17:48:34
  - 内容：配置状态、注册技能、内存统计等
  - 状态：✅ 正常

#### ❌ 未采集到的数据
- **ExecutionLog**: 0 条
- **EventBus 事件**: 0 个
- **协作日志**: 0 条
- **能力评估**: 0 条
- **失败日志**: 0 条
- **执行中截图**: 0 张

### 2. 问题分析

#### 问题 1: 轮询持续失败
```
[DEBUG] 获取任务状态失败：'WorkflowEngine' object has no attribute 'get_state'
```
- **持续时间**: 18 分钟（直到暂停）
- **频率**: 每秒 1 次
- **影响**: 无法获取任务执行状态
- **根本原因**: WorkflowEngine 没有 `get_state` 方法

#### 问题 2: EventBus 事件监听器未触发
**可能原因**:
1. **异步订阅未 await**
```python
# 问题代码
self.event_bus.subscribe("INQUIRY_DETECTED", self._on_inquiry_event)
# RuntimeWarning: coroutine 'UnifiedEventBus.subscribe' was never awaited
```

2. **WorkflowEngine 使用同步订阅**
```python
# WorkflowEngine 内部使用
self._event_bus.subscribe_sync(...)
```

3. **事件类型不匹配**
```python
# 实验脚本订阅的事件类型
"INQUIRY_DETECTED"
"DISTILLATION_STARTED"
"SKILL_GENERATED"

# WorkflowEngine 发布的事件类型
EventType.TASK_COMPLETED.value
EventType.STEP_COMPLETED.value
EventType.PROGRESS_UPDATED.value
```

#### 问题 3: 任务实际执行情况未知
- **任务是否开始执行**: ❓ 未知
- **浏览器是否打开**: ❓ 未知
- **Actor 是否工作**: ❓ 未知
- **Planner 是否决策**: ❓ 未知

**原因**: 无任何执行日志或事件记录

---

## 🔍 根本原因分析

### 架构不匹配

**实验脚本假设**:
```python
# 假设 1: WorkflowEngine 有 get_state 方法
state = self.engine.get_state(task_id)

# 假设 2: EventBus 发布自定义事件类型
self.event_bus.subscribe("INQUIRY_DETECTED", handler)

# 假设 3: 任务执行过程会发布状态事件
while not task_completed:
    await asyncio.sleep(1.0)
```

**实际 WorkflowEngine API**:
```python
# 实际 1: 无 get_state 方法
class WorkflowEngine:
    # ❌ 无 get_state()
    # ✅ 有 submit_task()
    # ✅ 有 execute()
    # ✅ 使用回调和 EventBus 通知状态

# 实际 2: 使用标准 EventType 枚举
EventType.TASK_COMPLETED
EventType.STEP_COMPLETED
EventType.PROGRESS_UPDATED
EventType.TASK_FAILED

# 实际 3: 使用同步订阅
self._event_bus.subscribe_sync(event_type, handler)
```

### DCALL 探讨验证

**DC1 质疑应验**:
> "轮询机制影响真实性，应改为事件驱动"

**实际情况**: 
- 轮询不仅影响真实性，而且**完全失败**
- 事件驱动**部分失败**（事件类型不匹配）

**DC2 建议应验**:
> "应完全依赖 EventBus，移除轮询代码"

**实际情况**: 
- 应该依赖 EventBus ✅
- 但需要使用**正确的事件类型和订阅方式**

**DC3 评估应验**:
> "需明确 Parser 职责边界"

**实际情况**:
- Parser 正常工作 ✅
- 但后续执行完全脱节 ❌

---

## 📋 符合度重新评估

### 原评估 vs 实际情况

| 干预点 | 原评估 | 实际符合度 | 说明 |
|--------|--------|-----------|------|
| 前置校验 | 90% | 90% | ✅ Parser 正常工作 |
| 轮询观测 | 95% | **0%** | ❌ 轮询完全失败 |
| 超时保护 | 80% | 80% | ✅ 分级超时实现 |
| 失败处理 | 75% | 75% | ✅ 等待恢复实现 |
| 事件监听 | 95% | **30%** | ⚠️ 部分失败 |
| **综合** | **85-90%** | **~50%** | **严重高估** |

### 符合度修正

**实际符合度**: **~50%** (而非 85-90%)

**原因**:
1. 轮询完全失败（0%）
2. 事件监听部分失败（30%）
3. 无法验证自主决策（数据缺失）
4. 无法验证能力评估（数据缺失）

---

## 🎯 数据可信度重新评估

### 原评估
- ✅ 高可信度：自主决策、事件触发、能力评估
- ⚠️ 中可信度：执行耗时
- ❌ 低可信度：无

### 实际评估
- ✅ 高可信度：**无**（无执行数据）
- ⚠️ 中可信度：**前置校验过程**
- ❌ 低可信度：**所有执行相关数据**（缺失）

**结论**: **实验数据不足以验证架构设计**

---

## 💡 改进建议

### Phase 0（立即修复）

#### 1. 使用正确的 EventBus API
```python
# 改为同步订阅
self.event_bus.subscribe_sync(
    EventType.TASK_COMPLETED.value,
    self._on_task_completed
)

# 或订阅所有事件
self.event_bus.subscribe_sync("*", self._on_any_event)
```

#### 2. 移除无效轮询代码
```python
# 移除
while step_index < max_steps:
    await asyncio.sleep(1.0)
    state = self.engine.get_state(task_id)  # ❌ 方法不存在
```

#### 3. 使用回调而非轮询
```python
# 设置 WorkflowEngine 回调
self.engine.set_callbacks(
    on_complete=self._on_task_completed,
    on_error=self._on_task_failed,
    on_progress=self._on_progress_updated
)

# 等待任务完成
await self.task_completed_event.wait()
```

### Phase 1（重新实验）

1. **修复事件监听**
   - 使用正确的事件类型
   - 使用同步订阅
   - 测试事件触发

2. **添加执行状态查询**
   - 检查 WorkflowEngine 实际 API
   - 使用 `engine._running` 等内部状态
   - 或直接等待回调

3. **简化实验逻辑**
   ```python
   # 最简版本
   task_id = engine.submit_task(task)
   await engine.execute(task_id)  # 直接等待完成
   # 回调会自动采集数据
   ```

### Phase 2（架构对齐）

#### 检查 WorkflowEngine 实际提供的方法
```python
# 可能的方法
engine.submit_task(task)
engine.execute(task_id)
engine.pause()
engine.resume()
engine.is_running()
engine._current_task_id
```

#### 使用正确的集成模式
```python
class EXP002Experiment:
    def __init__(self):
        self.engine = WorkflowEngine(...)
        self.task_completed_event = asyncio.Event()
        
    def _register_callbacks(self):
        # 使用回调而非轮询
        self.engine.set_callbacks(
            on_complete=lambda task_id, result: self._on_task_completed(task_id),
            on_error=lambda task_id, error: self._on_task_failed(task_id, error),
        )
        
    async def execute(self):
        task_id = self.engine.submit_task(self.task)
        await self.task_completed_event.wait()  # 等待回调
```

---

## 📊 实验结论

### 当前状态
- **实验运行**: 18 分钟
- **数据采集**: 仅执行前快照（无执行数据）
- **任务执行**: 状态未知
- **符合度**: ~50% (严重高估)

### 主要问题
1. ❌ 轮询代码调用不存在的方法
2. ❌ 事件监听使用错误的事件类型
3. ❌ 异步订阅未 await
4. ❌ 与 WorkflowEngine API 不匹配

### 下一步行动
1. **立即修复** EventBus 订阅方式
2. **移除**无效轮询代码
3. **使用**正确的 WorkflowEngine API
4. **重新实验**

---

**检查报告完成，等待修复指令。**

> **检查者**: DCALL 探讨组  
> **报告时间**: 2026-04-17 18:10  
> **建议优先级**: 🔴 高（需立即修复）
