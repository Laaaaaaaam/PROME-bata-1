# Prompt: MetaController 职责拆分 - Part 4C

## 前置条件
已完成 Part 4A 和 Part 4B：创建辅助类和 MetaController 主类核心方法

## 目标
本Part实现 MetaController 的剩余方法（learn_from_web、get_stats），完成完整重构。

## 范围
- 新增：learn_from_web、get_stats 方法
- 依赖：Part 4A、Part 4B
- 不包含：辅助类和主类核心方法

## Role
你是一位资深Python架构师，擅长大型类的单一职责重构和关注点分离。

## Context
Part 4A 已创建辅助类，Part 4B 已创建 MetaController 主类核心方法。本Part完成剩余方法。

## Output Format

### 新增代码：meta/controller.py（剩余方法部分）

```python
# 在 MetaController 类中添加以下方法


async def learn_from_web(
    self,
    game_name: str,
    max_pages: int = 5
) -> Dict[str, Any]:
    """从网页学习游戏教程"""
    if not self._initialized:
        return {
            "success": False,
            "error": "MetaController not initialized"
        }

    from ..browser.learning import WebLearningTask

    web_task = self.learning_manager.create_web_learning_task(
        actor=self.execution_manager.actor,
        perception=self.perception,
        graph_manager=self.storage.graph._graph_manager,
        memory_manager=self.memory_manager,
        llm_provider=self.execution_manager._llm_provider,
        skill_writer=SkillSelfWriter(self.execution_manager._llm_provider),
    )

    result = await web_task.run(game_name, max_pages)

    return {
        "success": result.success,
        "game_name": result.game_name,
        "tutorials_found": result.tutorials_found,
        "skills_generated": result.skills_generated,
        "skills_registered": result.skills_registered,
        "pages_visited": result.pages_visited,
        "tutorial_urls": result.tutorial_urls,
        "errors": result.errors
    }


def get_stats(self) -> Dict[str, Any]:
    """获取统计信息"""
    return {
        "current_state": self.state.state,
        "session_id": self.session_manager.session_id if self.session_manager else None,
        "initialized": self._initialized,
        "skills_registered": len(self.skill_registry.list_skills()) if self.skill_registry else 0
    }
```

## 验证标准
```bash
# 验证完整MetaController可正常工作
python -c "
from prome.meta.controller import MetaController, MetaConfig
from prome.core.storage_manager import StorageManager
from prome.core.execution_manager import ExecutionManager
from prome.core.learning_manager import LearningManager
print('All imports successful')
"

# 验证无循环导入
python -c "import prome.core; import prome.meta; print('OK')"
```

## 回滚策略
使用 git 回滚：
```bash
git checkout HEAD -- meta/controller.py
```
