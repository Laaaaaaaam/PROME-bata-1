# LLM 配置统一性检查报告

## 当前配置位置分析

### ✅ 已统一的配置

#### 1. 核心配置源
**位置**: `src/prome/core/config.py`

所有 LLM 相关配置都统一在 `Settings` 类中：

```python
class Settings(BaseSettings):
    # LLM settings
    llm_api_key: Optional[str] = None  # Ollama 不需要
    llm_model: str = "qwen3.5:4b"  # 主决策模型（Ollama）
    llm_vision_model: str = "qwen3-vl:8b"  # 视觉模型（Ollama）
    llm_thinking_model: str = "deepseek-r1:8b"  # 深度思考模型（Ollama）
    llm_code_model: str = "qwen3.5:9b"  # 代码生成模型（Ollama）
    llm_max_tokens: int = 4096
    llm_temperature: float = 0.7
    llm_enable_thinking: bool = True
    
    # Ollama settings
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:4b"
```

#### 2. 配置使用位置

所有模块都通过 `from ..core.config import settings` 统一导入：

- ✅ `src/prome/llm/provider.py` - 主 LLM Provider
- ✅ `src/prome/llm/provider_optimized.py` - 优化版 LLM Provider
- ✅ `src/prome/memory/vector_db.py` - 向量数据库
- ✅ `src/prome/memory/graph_db.py` - 图数据库
- ✅ `src/prome/database/neo4j_pool.py` - Neo4j 连接池
- ✅ `src/prome/loops/langchain_react_agent.py` - LangChain 代理

### ⚠️ 需要注意的配置

#### 1. Agent App 独立配置
**位置**: `src/prome/agent_app/core/config.py`

这是一个**独立的配置系统**，用于 agent_app 模块：

```python
@dataclass
class LLMConfig:
    model: str = "glm-4-plus"  # 默认使用云端模型
    vision_model: str = "glm-4v-plus"
    api_key: str = ""
    max_tokens: int = 4096
    temperature: float = 0.7
```

**问题**: 
- 与核心配置的默认值不同（核心是 Ollama，这里是云端）
- 使用 dataclass 而非 pydantic BaseSettings
- 有自己的配置文件 `prome_agent_config.json`

#### 2. 统一配置包装器
**位置**: `src/prome/core/unified_config.py`

`UnifiedConfig` 类包装了 `Settings` 和 `AgentConfig`：

```python
class UnifiedConfig:
    def get(self, key: str, default: Any = None) -> Any:
        # 查找顺序:
        # 1. 缓存
        # 2. Settings (Pydantic)
        # 3. AgentConfig (dataclass)
        # 4. 环境变量
        # 5. 默认值
```

#### 3. 配置脚本
**位置**: `scripts/configure_llm.py`

这是一个配置生成脚本，会创建：
- `src/prome/core/llm_provider.py` (旧版本，已废弃)
- `.env` 模板

## 配置流向图

```
.env (环境变量)
    ↓
Settings (pydantic BaseSettings)
    ↓           ↘
UnifiedConfig   LLMProvider
    ↓
AgentConfig (可选)
```

## 问题总结

### ❌ 配置不统一的问题

1. **双配置系统并存**
   - 核心配置：`src/prome/core/config.py` (Settings)
   - Agent 配置：`src/prome/agent_app/core/config.py` (AgentConfig)
   - 两者默认值不同，可能导致混淆

2. **旧配置文件残留**
   - `scripts/configure_llm.py` 创建的 `llm_provider.py` 已过时
   - 应该使用 `src/prome/llm/provider.py`

3. **配置加载顺序不明确**
   - `UnifiedConfig` 可以加载多个配置源
   - 但没有明确的优先级文档

### ✅ 配置统一的优势

1. **单一事实来源**
   - 所有核心模块都使用 `src/prome/core/config.py`
   - 通过环境变量 `.env` 配置

2. **类型安全**
   - 使用 pydantic BaseSettings
   - 自动验证和类型转换

3. **灵活扩展**
   - UnifiedConfig 支持多配置源
   - 支持热更新和变更通知

## 建议

### 短期建议

1. **统一默认值**
   ```python
   # 在 agent_app/config.py 中
   @dataclass
   class LLMConfig:
       model: str = "qwen3.5:4b"  # 与核心配置一致
       vision_model: str = "qwen3-vl:8b"
   ```

2. **清理旧文件**
   ```bash
   # 删除过时的配置生成脚本
   rm scripts/configure_llm.py
   ```

3. **添加配置文档**
   创建 `docs/CONFIGURATION.md` 说明：
   - 配置优先级
   - 所有配置项列表
   - 如何切换 LLM

### 长期建议

1. **合并配置系统**
   - 将 AgentConfig 合并到 Settings
   - 统一使用 pydantic BaseSettings

2. **配置验证**
   - 启动时验证配置一致性
   - 添加配置健康检查

3. **配置管理工具**
   - 创建 CLI 工具管理配置
   - 支持配置导出/导入

## 配置使用示例

### 推荐方式（使用核心配置）

```python
from prome.core.config import settings
from prome.llm.provider import LLMProvider

# LLMProvider 自动使用 settings 中的配置
llm = LLMProvider()

# 或使用 UnifiedConfig
from prome.core.unified_config import get_unified_config

config = get_unified_config()
model = config.get("llm_model")
```

### 不推荐方式

```python
# ❌ 不要直接创建 LLMConfig
from prome.agent_app.core.config import LLMConfig
config = LLMConfig()  # 可能与核心配置不一致

# ❌ 不要使用旧版 llm_provider
from prome.core.llm_provider import LLMProvider  # 已废弃
```

## 配置检查清单

- [x] 核心配置统一在 `src/prome/core/config.py`
- [x] 所有模块通过 `settings` 导入配置
- [x] 支持环境变量覆盖
- [ ] AgentConfig 与核心配置默认值一致
- [ ] 删除过时的配置脚本
- [ ] 添加完整的配置文档

## 相关文件

- 核心配置：`src/prome/core/config.py`
- 统一配置：`src/prome/core/unified_config.py`
- Agent 配置：`src/prome/agent_app/core/config.py`
- LLM Provider: `src/prome/llm/provider.py`
- 环境变量：`.env`

## 结论

**配置基本统一，但存在双配置系统并存的问题。**

核心模块已经统一使用 `src/prome/core/config.py`，但 `agent_app` 模块有独立的配置系统。建议：
1. 统一两个配置系统的默认值
2. 清理过时的配置脚本
3. 添加完整的配置文档
