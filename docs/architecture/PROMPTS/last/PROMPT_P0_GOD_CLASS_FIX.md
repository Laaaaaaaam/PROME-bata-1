# PROME架构优化 - P0任务：拆分God Class

## Context

[UnifiedExecutionEngine](file:///E:/PROME/src/prome/core/unified_engine.py) 承担6项职责，违反SRP和OCP：

1. 执行循环编排 (`run`, `_run_loop`)
2. 感知调度 (`_perceive`)
3. 决策逻辑 (`_decide`, `_llm_decide`, `_default_decide`)
4. 动作执行 (`_act`)
5. 状态管理 (`_update_state`, `_is_goal_achieved`)
6. 事件发布 (`_emit`)

## Objective

将决策逻辑提取为独立策略类，使引擎仅负责编排。

## Response Format

### 1. 目标架构

```
UnifiedExecutionEngine
├── _decision_strategy: DecisionStrategy  ← 注入依赖
├── _goal_checker: GoalChecker            ← 注入依赖
├── _executor: UnifiedSkillExecutor
├── _perception: UnifiedPerceptionSystem
├── _memory: UnifiedMemorySystem
└── _event_bus: UnifiedEventBus
```

### 2. 实施步骤

**步骤1**: 确认 `protocols.py` 中已有 `DecisionStrategyProtocol` 和 `GoalCheckerProtocol`

**步骤2**: 创建 `src/prome/core/strategies/decision.py`

```python
"""决策策略实现"""
from typing import Any, Protocol, runtime_checkable
from ...core.schemas import State, Action

@runtime_checkable
class DecisionStrategy(Protocol):
    async def decide(self, goal: str, state: State, perception: Any, memory: Any, executor: Any) -> Action: ...

class LLMDecisionStrategy:
    def __init__(self, llm_provider): self._llm = llm_provider
    async def decide(self, goal, state, perception, memory, executor) -> Action:
        # 从 UnifiedEngine._llm_decide 迁移

class RuleBasedDecisionStrategy:
    async def decide(self, goal, state, perception, memory, executor) -> Action:
        # 从 UnifiedEngine._default_decide 迁移
```

**步骤3**: 重构 `UnifiedExecutionEngine`

```python
class UnifiedExecutionEngine:
    def __init__(self, ...):
        self._decision_strategy: DecisionStrategy = RuleBasedDecisionStrategy()
        self._goal_checker: GoalChecker = SimpleGoalChecker()
        ...

    async def _decide(self, goal, state, perception) -> Action:
        return await self._decision_strategy.decide(
            goal, state, perception, self._memory, self._executor
        )
```

**步骤4**: 移除已迁移的方法：`_llm_decide`, `_default_decide`, `_is_goal_achieved`, `_update_state`

**步骤5**: 更新测试，添加策略替换测试

```python
async def test_swappable_decision_strategy():
    engine = UnifiedExecutionEngine()
    engine._decision_strategy = MyCustomStrategy()
    result = await engine.run("test goal", max_iterations=1)
    assert "success" in result
```

## Verification Criteria

- [ ] UnifiedExecutionEngine 方法数减少50%以上
- [ ] 可通过注入不同策略改变执行行为
- [ ] 159个测试全部通过
- [ ] `isinstance(strategy, DecisionStrategy)` 对所有策略返回True

## Rollback

```bash
git checkout HEAD -- src/prome/core/unified_engine.py
git checkout HEAD -- src/prome/core/strategies/
```

## Notes

- 保持 `_decide` 接口不变，确保调用方无需修改
- `LLMDecisionStrategy` 和 `RuleBasedDecisionStrategy` 作为默认策略注册
- 后续可通过 `engine._decision_strategy = CustomStrategy()` 注入自定义策略
