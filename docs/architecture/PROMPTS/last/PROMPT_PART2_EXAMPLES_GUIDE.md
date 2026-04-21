# PROME系统架构优化 - Prompt Part 2: 示例与执行指南

## 完整任务示例

---

# Examples (示例)

## 示例1: 统一技能执行任务输出

```markdown
# T001: 统一技能执行

## 1. 任务概述
- **优先级**: P0
- **工作量**: 3-4人天
- **风险等级**: 低
- **依赖关系**: 无

## 2. 设计方案

### 2.1 架构设计
```

┌─────────────────────────────────────┐
│     UnifiedSkillExecutor            │
├─────────────────────────────────────┤
│  - actor: Actor                     │
│  - skill_registry: SkillRegistry    │
├─────────────────────────────────────┤
│  + execute(action) -> Result        │
│  - _is_primitive_action(action)     │
│  - _create_action_edge(action)      │
└─────────────────────────────────────┘
         │
         ├─> Actor (底层操作)
         │   - 支持重试
         │   - 异步执行
         │
         └─> SkillRegistry (高级技能)
             - 复合操作
             - 业务逻辑

```
### 2.2 核心接口
```python
# 文件: src/prome/core/unified_executor.py
from typing import Dict, Any
from prome.brains.actor import Actor
from prome.skills.registry import SkillRegistryImpl
from prome.core.schemas import Action, ExecutionResult

class UnifiedSkillExecutor:
    """统一技能执行器,所有技能执行统一走Actor"""

    def __init__(self, actor: Actor, skill_registry: SkillRegistryImpl):
        self.actor = actor
        self.skill_registry = skill_registry

    async def execute(self, action: Action) -> ExecutionResult:
        """统一执行技能"""
        if self._is_primitive_action(action):
            edge = self._create_action_edge(action)
            result = await self.actor.execute(edge)
            return ExecutionResult(
                success=result.success,
                message=result.message,
                execution_time_ms=result.execution_time_ms
            )
        else:
            result = self.skill_registry.execute_skill(action)
            return ExecutionResult(
                success=result.get("success", False),
                message=result.get("error", ""),
                execution_time_ms=0
            )

    def _is_primitive_action(self, action: Action) -> bool:
        """判断是否为底层操作"""
        primitive_skills = {"click", "type", "scroll", "wait", "grab", "observe"}
        return action.skill_name in primitive_skills
```

### 2.3 数据流

```
InnerLoop.step()
    ↓
UnifiedSkillExecutor.execute(action)
    ↓
    ├─> primitive action?
    │   └─> Actor.execute(edge)
    │
    └─> complex skill?
        └─> SkillRegistry.execute_skill(action)
```

## 3. 实施步骤

### 步骤1: 创建UnifiedSkillExecutor类

- **文件**: src/prome/core/unified_executor.py
- **操作**: 创建新文件,实现UnifiedSkillExecutor类

### 步骤2: 修改InnerLoop使用统一执行器

- **文件**: src/prome/loops/inner.py
- **操作**: 注入UnifiedSkillExecutor,替换原有执行逻辑

### 步骤3: 废弃WorkflowEngine的直接执行

- **文件**: src/prome/agent_app/core/workflow_engine.py
- **操作**: 删除_action_click等直接执行方法,改用UnifiedSkillExecutor

## 4. 测试验证

### 4.1 单元测试

```python
# 文件: tests/core/test_unified_executor.py
@pytest.mark.asyncio
async def test_execute_primitive_action():
    """测试底层操作执行"""
    executor = UnifiedSkillExecutor(mock_actor, mock_registry)
    action = Action(skill_name="click", parameters={"x": 100, "y": 200})
    result = await executor.execute(action)
    assert result.success == True
```

### 4.2 验证标准

- [x] 单元测试覆盖率 85%
- [x] 集成测试通过
- [x] 性能无明显下降(延迟增加<5%)

## 5. 风险与缓解

| 风险     | 概率  | 影响  | 缓解措施              |
| ------ | --- | --- | ----------------- |
| 破坏现有功能 | 中   | 高   | 充分测试,保留旧代码路径,配置开关 |

## 6. 回滚策略

1. 保留旧的执行路径代码

2. 通过配置开关切换新旧实现

3. 回滚时间 < 5分钟
   
   ```
   
   ```

---

# Reasoning Guide (思维引导)

## 执行每个任务时的思考步骤

### Step 1: 理解任务需求

- 阅读任务描述和背景
- 识别核心问题和优化目标
- 理解依赖关系和前置条件
- 确定成功标准

### Step 2: 设计解决方案

- 分析现有代码结构
- 设计新的架构和接口
- 考虑向后兼容性
- 评估性能影响
- 识别潜在风险

### Step 3: 实施代码修改

- 按步骤修改代码
- 遵循代码规范
- 添加类型注解和文档
- 处理边界情况
- 实现错误处理

### Step 4: 编写测试用例

- 单元测试: 测试核心逻辑
- 集成测试: 测试模块交互
- 性能测试: 验证性能指标
- 边界测试: 测试异常情况

### Step 5: 验证和优化

- 运行所有测试
- 检查代码覆盖率
- 性能基准测试
- 代码审查
- 文档更新

### Step 6: 风险评估

- 识别潜在问题
- 准备回滚策略
- 制定监控方案
- 用户影响评估

---

# Quality Checklist (质量检查清单)

执行任务时,确保满足以下标准:

```
□ 代码质量
  □ 遵循PEP 8规范
  □ 类型注解完整
  □ 文档字符串清晰
  □ 错误处理完善
  □ 无明显性能问题

□ 测试覆盖
  □ 单元测试覆盖率 > 80%
  □ 集成测试通过
  □ 边界情况测试
  □ 性能测试通过

□ 架构设计
  □ 接口设计清晰
  □ 依赖关系合理
  □ 向后兼容
  □ 易于扩展

□ 文档更新
  □ 架构文档更新
  □ API文档更新
  □ 代码注释充分
  □ 示例代码清晰

□ 风险管理
  □ 风险识别完整
  □ 缓解措施具体
  □ 回滚策略明确
  □ 监控方案可行
```

---

# Execution Order (执行顺序)

按照以下顺序执行任务:

1. **T001: 统一技能执行** (基础依赖,优先执行)
2. **T002: 合并感知系统** (独立性强,可并行)
3. **T003: 统一记忆系统** (独立性强,可并行)
4. **T005: 统一事件系统** (独立性强,可并行)
5. **T004: 统一执行引擎** (依赖T001/T002/T003)
6. **T006: 统一配置系统** (独立性强,可并行)
7. **T007: 重构Agent应用** (依赖所有前置任务)

**并行执行建议**:

- 阶段1: T001, T002, T003, T005, T006 可并行执行
- 阶段2: T004 等待T001/T002/T003完成后执行
- 阶段3: T007 等待所有任务完成后执行

---

# Important Notes (重要提示)

1. **保持向后兼容**: 所有修改必须保持API向后兼容,避免破坏现有功能
2. **充分测试**: 每个修改都要有完整的测试覆盖,确保质量
3. **性能监控**: 持续监控性能指标,及时优化
4. **文档同步**: 代码修改的同时更新相关文档
5. **风险控制**: 识别风险并准备缓解措施,制定回滚策略
6. **分阶段实施**: 不要一次性修改太多,分阶段逐步迁移
7. **代码审查**: 重要修改需要代码审查,确保质量

---

**使用说明**: 

- 这是Prompt的第2部分,包含示例和执行指南
- 请与Prompt第1部分(核心框架)配合使用
- 开始执行任务时,请严格按照上述格式输出
