# PROME架构优化 - P1任务：注册表模式改造

## Context

当前代码使用if/elif硬编码分支，违反OCP：

1. `PRIMITIVE_SKILLS` frozenset — 硬编码底层技能
2. `_build_action_dict` if/elif — 硬编码动作映射
3. `perceive` 方法 if/elif — 硬编码感知模式分派

## Objective

改为注册表模式，支持运行时扩展而不修改代码。

## Response Format

### 1. 技能注册表实现

```python
# unified_executor.py

class SkillRegistry:
    """技能注册表，支持运行时注册"""
    _primitives: Dict[str, Callable] = {}
    _special_steps: Dict[str, Callable] = {}

    @classmethod
    def register_primitive(cls, name: str, handler: Callable) -> None:
        cls._primitives[name] = handler

    @classmethod
    def is_primitive(cls, name: str) -> bool:
        return name in cls._primitives

    @classmethod
    def build_action_dict(cls, skill_name: str, params: Dict) -> Dict:
        if skill_name in cls._primitives:
            return cls._primitives[skill_name](params)
        return {"type": skill_name, **params}

    @classmethod
    def register_special_step(cls, name: str, handler: Callable) -> None:
        cls._special_steps[name] = handler

    @classmethod
    def is_special_step(cls, name: str) -> bool:
        return name in cls._special_steps

# 默认注册
SkillRegistry.register_primitive("click", lambda p: {"type": "click", "x": p.get("x",0), "y": p.get("y",0)})
SkillRegistry.register_primitive("type", lambda p: {"type": "type", "text": p.get("text","")})
SkillRegistry.register_primitive("scroll", lambda p: {"type": "scroll", **p})
SkillRegistry.register_primitive("wait", lambda p: {"type": "wait"})
SkillRegistry.register_primitive("grab", lambda p: {"type": "grab", **p})
SkillRegistry.register_primitive("observe", lambda p: {"type": "observe", **p})

SkillRegistry.register_special_step("capture", lambda p: {"success": True, "message": "需要vision_client"})
SkillRegistry.register_special_step("analyze", lambda p: {"success": True, "message": "需要reasoning_client"})
SkillRegistry.register_special_step("report", lambda p: {"success": True, "message": "状态已报告"})
```

### 2. 重构 UnifiedSkillExecutor

```python
# 替换 PRIMITIVE_SKILLS frozenset
def _is_primitive_action(self, action: Action) -> bool:
    return SkillRegistry.is_primitive(action.skill_name)

# 替换 _build_action_dict
def _build_action_dict(self, action: Action) -> Dict:
    return SkillRegistry.build_action_dict(action.skill_name, action.parameters)

# 替换 _execute_special_step if/elif
def _execute_special_step(self, action_type: str, params: Dict) -> Dict:
    if SkillRegistry.is_special_step(action_type):
        return SkillRegistry._special_steps[action_type](params)
    return {"success": False, "error": f"未知特殊操作: {action_type}"}
```

### 3. 验证

```python
# 测试运行时注册
SkillRegistry.register_primitive("new_click", lambda p: {"type": "new_click", **p})
assert SkillRegistry.is_primitive("new_click")

# 测试原有功能
from prome.core.schemas import Action
action = Action(skill_name="click", parameters={"x": 100, "y": 200})
assert SkillRegistry.build_action_dict("click", action.parameters)["type"] == "click"

# 运行测试
python -m pytest tests/core/test_unified_executor.py -v --tb=short
```

## Verification Criteria

- [ ] 可运行时注册新技能: `SkillRegistry.register_primitive("new_skill", handler)`
- [ ] 无 if/elif 硬编码分支判断技能类型
- [ ] 159个测试通过

## Rollback

```bash
git checkout HEAD -- src/prome/core/unified_executor.py
```

## Notes

- 注册表使用类变量，单例模式，全局共享
- 运行时注册的技能在进程内持久生效
- 新技能注册后可立即被 `UnifiedSkillExecutor` 使用
- 考虑添加 `unregister_primitive` 方法支持动态卸载
