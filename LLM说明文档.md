# Prome 大模型 (LLM) 说明文档

## 文档说明

本文档汇总了 Prome 项目中使用过的所有大模型信息,包括云端模型与本地模型的部署方式、调用方法、API Key 配置等内容。

---

## 一、云端大模型

### 1. 火山引擎 (VolcEngine)

| 项目 | 内容 |
|------|------|
| **部署方式** | 云端 |
| **提供模型** | `deepseek-v3-2-251201` |
| **调用方式** | HTTP REST API (兼容 OpenAI 接口格式) |
| **API 地址** | `https://ark.cn-beijing.volces.com/api/v3/chat/completions` |
| **认证方式** | Bearer Token (API Key) |
| **API Key 格式** | `ark-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx` |
| **API Key 配置位置** | `.env` 文件中的 `VOLCENGINE_API_KEY` |
| **代码调用位置** | `src/prome/llm/provider.py` |

**调用示例**:
```python
import requests

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

payload = {
    "model": "deepseek-v3-2-251201",
    "messages": [{"role": "user", "content": "你的提示词"}],
    "max_tokens": 4096,
    "temperature": 0.7
}

response = requests.post(
    "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
    json=payload,
    headers=headers
)
```

**配置文件 (.env)**:
```bash
VOLCENGINE_API_KEY=ark-80147062-c8b7-4fb1-b0a2-759553b49ffd-1e3b4
VOLCENGINE_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
VOLCENGINE_MODEL=deepseek-v3-2-251201
```

---

### 2. 智谱 AI (ZhipuAI)

| 项目 | 内容 |
|------|------|
| **部署方式** | 云端 |
| **提供模型** | `glm-4-flash`、`glm-4.7-flash`、`glm-4v-flash`(视觉)、`glm-4`、`glm-4-plus` |
| **调用方式** | Python SDK (`zhipuai`) 或 HTTP REST API |
| **官方网站** | https://open.bigmodel.cn |
| **认证方式** | API Key |
| **API Key 配置位置** | `.env` 文件中的 `ZHIPUAI_API_KEY` 或 `ZHIPU_API_KEY` |
| **代码调用位置** | `src/prome/core/llm_provider.py`、`prome-claw/prome.config.yaml` |

**调用示例 (SDK)**:
```python
from zhipuai import ZhipuAI

client = ZhipuAI(api_key="your_zhipu_api_key_here")

response = client.chat.completions.create(
    model="glm-4-flash",
    messages=[{"role": "user", "content": "你的提示词"}],
    temperature=0.7
)

print(response.choices[0].message.content)
```

**调用示例 (REST API)**:
```python
import requests

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

payload = {
    "model": "glm-4-flash",
    "messages": [{"role": "user", "content": "你的提示词"}]
}

response = requests.post(
    "https://open.bigmodel.cn/api/paas/v4/chat/completions",
    json=payload,
    headers=headers
)
```

**配置文件 (.env)**:
```bash
ZHIPUAI_API_KEY=your_zhipu_api_key_here
```

---

### 3. OpenAI

| 项目 | 内容 |
|------|------|
| **部署方式** | 云端 |
| **提供模型** | `gpt-3.5-turbo`、`gpt-4` 等 |
| **调用方式** | Python SDK (`openai`) 或 HTTP REST API |
| **官方网站** | https://platform.openai.com |
| **认证方式** | API Key |
| **API Key 配置位置** | `.env` 文件中的 `OPENAI_API_KEY` |
| **代码调用位置** | `src/prome/core/llm_provider.py` |

**调用示例 (SDK)**:
```python
from openai import OpenAI

client = OpenAI(api_key="sk-your_openai_api_key_here")

response = client.chat.completions.create(
    model="gpt-3.5-turbo",
    messages=[{"role": "user", "content": "你的提示词"}],
    temperature=0.7
)

print(response.choices[0].message.content)
```

**配置文件 (.env)**:
```bash
OPENAI_API_KEY=sk-your_openai_api_key_here
```

---

## 二、本地大模型 (Ollama)

### 1. Ollama 服务

| 项目 | 内容 |
|------|------|
| **部署方式** | 本地 (Ollama 服务运行在 localhost:11434) |
| **服务地址** | `http://localhost:11434` |
| **模型存储路径** | `D:\ollama\models` |
| **调用方式** | OpenAI 兼容接口 (`/v1/chat/completions`) 或 Ollama 原生接口 (`/api/embeddings`) |
| **认证方式** | **不需要真实 API Key** (代码中使用占位符 `api_key='ollama'`) |
| **代码调用位置** | `src/prome/core/llm_provider.py`、`src/prome/llm/provider.py` |

**已使用模型列表**:

| 模型名称 | 用途 | 参数规模 |
|----------|------|----------|
| `qwen3.5:4b` | 主决策模型、日常任务 | 4B |
| `qwen3.5:9b` | 代码生成、复杂任务 | 9B |
| `qwen3-vl:8b` | 视觉模型 | 8B |
| `deepseek-r1:8b` | 深度思考模型 | 8B |
| `qwen2.5:7b` | 旧版默认模型 | 7B |
| `nomic-embed-text` | Embedding 模型 | - |

**调用示例 (OpenAI 兼容接口)**:
```python
from openai import OpenAI

client = OpenAI(
    base_url='http://localhost:11434/v1',
    api_key='ollama'  # Ollama 不需要真实 API Key
)

response = client.chat.completions.create(
    model="qwen3.5:4b",
    messages=[{"role": "user", "content": "你的提示词"}],
    temperature=0.7,
    timeout=120
)

print(response.choices[0].message.content)
```

**调用示例 (Embedding)**:
```python
import requests

response = requests.post(
    "http://localhost:11434/api/embeddings",
    json={
        "model": "nomic-embed-text",
        "prompt": "需要嵌入的文本"
    },
    timeout=30
)

result = response.json()
embedding = result["embedding"]
```

**配置文件 (.env)**:
```bash
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3.5:4b
OLLAMA_MODELS=D:\ollama\models
```

---

## 三、API Key 汇总表

| 模型 | 是否云端 | 需要 API Key | 环境变量名 | 配置位置 | 备注 |
|------|----------|--------------|------------|----------|------|
| 火山引擎 DeepSeek V3 | 是 | 是 | `VOLCENGINE_API_KEY` | `.env`, `src/prome/core/config.py` | 当前默认主模型 |
| 智谱AI GLM系列 | 是 | 是 | `ZHIPUAI_API_KEY` | `.env` | 支持视觉模型 |
| OpenAI GPT系列 | 是 | 是 | `OPENAI_API_KEY` | `.env` | 备选云端模型 |
| Ollama 系列 | 否 | 否 | - | `.env` (仅配置 URL) | 本地部署,不需要 Key |

---

## 四、多模型路由配置

项目支持多模型协作与自动路由,根据不同任务类型选择不同模型:

### 1. 默认路由策略 (当前配置)

| 任务类型 | 使用模型 | 来源 |
|----------|----------|------|
| 默认任务 | `deepseek-v3-2-251201` | 火山引擎 |
| 视觉任务 | 待配置 | - |
| 深度思考 | `deepseek-v3-2-251201` | 火山引擎 |
| 代码生成 | `deepseek-v3-2-251201` | 火山引擎 |
| Embedding | `nomic-embed-text` | Ollama 本地 |

### 2. 历史路由配置 (存档)

| 任务类型 | 模型 | 来源 |
|----------|------|------|
| 主决策 | `qwen3.5:4b` | Ollama 本地 |
| 视觉 | `qwen3-vl:8b` | Ollama 本地 |
| 深度思考 | `deepseek-r1:8b` | Ollama 本地 |
| 代码生成 | `qwen3.5:9b` | Ollama 本地 |

---

## 五、故障切换机制

项目实现了故障切换 (Failover) 功能:

### 1. 优先级配置 (prome-claw/prome.config.yaml)

```yaml
llm:
  profiles:
    - provider: zhipu
      model: glm-4-flash
      priority: 0  # 最高优先级
    - provider: zhipu
      model: glm-4.7-flash
      priority: 1  # 次优先级
  failover_enabled: true
  health_check_interval_seconds: 30.0
```

### 2. 代码实现 (src/prome/core/llm_provider.py)

```python
def switch_to_cloud(self, provider: str = 'zhipu', api_key: str = None):
    """切换到云端 LLM"""
    if provider == 'zhipu':
        return CloudLLMProvider(provider='zhipu', api_key=api_key)
    elif provider == 'openai':
        return CloudLLMProvider(provider='openai', api_key=api_key)
```

---

## 六、安全注意事项

1. **API Key 存储**: 所有 API Key 应存储在 `.env` 文件中,该文件已在 `.gitignore` 中排除,不会被提交到版本控制
2. **敏感字段脱敏**: 在日志和事件处理中,`api_key` 等敏感字段会被自动脱敏为 `***`
3. **本地模型优势**: Ollama 本地部署不需要 API Key,适合开发和测试阶段
4. **生产环境建议**: 使用配置中心 (如 Consul、etcd) 管理密钥,避免硬编码

---

## 七、相关配置文件路径

| 文件 | 说明 |
|------|------|
| `.env` | 环境变量配置 (API Key、服务地址等) |
| `src/prome/core/config.py` | Pydantic Settings 配置类 |
| `src/prome/llm/provider.py` | 当前主 LLM Provider (火山引擎) |
| `src/prome/core/llm_provider.py` | 旧版 LLM Provider (Ollama + 云端切换) |
| `prome-claw/prome.config.yaml` | Prome-Claw 配置文件 (含故障切换) |
| `scripts/configure_llm.py` | LLM 配置脚本 |

---

## 八、快速开始

### 使用本地 Ollama

```bash
# 1. 安装 Ollama
# 2. 下载模型
ollama pull qwen3.5:4b
ollama pull nomic-embed-text

# 3. 启动服务
ollama serve

# 4. 项目会自动使用本地模型 (不需要 API Key)
```

### 使用云端火山引擎

```bash
# 在 .env 文件中配置
VOLCENGINE_API_KEY=ark-your_api_key_here
```

### 使用云端智谱 AI

```bash
# 在 .env 文件中配置
ZHIPUAI_API_KEY=your_zhipu_api_key_here
```

### 安装云端 SDK (可选)

```bash
pip install zhipuai  # 智谱 AI SDK
pip install openai   # OpenAI SDK
```
