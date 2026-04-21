# Prompt: world_state 导入路径修复

## Role

你是一位资深Python架构师，擅长修复模块导入路径错误和依赖问题。

## Context

PROME项目位于 `e:\PROME\src\prome\`，存在错误的绝对导入 `from prome.world_state import Element`，应使用相对导入 `from ..world_state import Element`。

**问题文件清单：**

- `perception/types.py`: `from prome.world_state import Element`
- `perception/extractor.py`: `from prome.world_state import Element, ElementType, Affordance`
- `perception/fallback.py`: `from prome.world_state import Element, ElementType`
- `perception/state_builder.py`: `from prome.world_state import Element`
- `agent_app/vision/screen_analyzer.py`: `from prome.llm.provider import LLMProvider`
- `agent_app/reasoning/model_client.py`: `from prome.llm.provider import LLMProvider`
- `memory/vector_db.py`: `from prome.llm.provider import LLMProvider`

## Objective

将所有错误的 `from prome.xxx` 导入改为正确的相对导入 `from ..xxx` 或 `from ...xxx`（取决于模块层级）。

## Constraints

- 只修改导入语句，不修改业务逻辑
- 保持代码其他部分不变
- 使用 `..` 表示上级目录，`...` 表示上两级目录
- `perception/` 下的文件使用 `from ..world_state`
- `agent_app/vision/` 下的文件使用 `from ...llm`
- `memory/` 下的文件使用 `from ..llm`

## Output Format

### 修改清单

**1. perception/types.py**

- 原导入: `from prome.world_state import Element`
- 新导入: `from ..world_state import Element`

**2. perception/extractor.py**

- 原导入: `from prome.world_state import Element, ElementType, Affordance`
- 新导入: `from ..world_state import Element, ElementType, Affordance`

**3. perception/fallback.py**

- 原导入: `from prome.world_state import Element, ElementType`
- 新导入: `from ..world_state import Element, ElementType`

**4. perception/state_builder.py**

- 原导入: `from prome.world_state import Element`
- 新导入: `from ..world_state import Element`

**5. agent_app/vision/screen_analyzer.py**

- 原导入: `from prome.llm.provider import LLMProvider`
- 新导入: `from ...llm.provider import LLMProvider`

**6. agent_app/reasoning/model_client.py**

- 原导入: `from prome.llm.provider import LLMProvider`
- 新导入: `from ...llm.provider import LLMProvider`

**7. memory/vector_db.py**

- 原导入: `from prome.llm.provider import LLMProvider`
- 新导入: `from ..llm.provider import LLMProvider`

### 验证命令

```bash
# 验证所有错误导入已修复
grep -r "from prome\." e:\PROME\src\prome --include="*.py"

# 验证模块可正常导入
python -c "from prome.perception.types import Element"
python -c "from prome.perception.extractor import ElementExtractor"
```

## Examples

**层级关系示例：**

- `src/prome/perception/types.py` → `world_state` 是同级子包 → `from ..world_state`
- `src/prome/agent_app/vision/screen_analyzer.py` → `llm` 是上上级子包 → `from ...llm`

## Reasoning Steps

1. 分析每个文件的目录层级
2. 确定正确的相对导入路径
3. 执行全局搜索确认修改完整
4. 验证修改后导入仍可正常工作
