# 🔧 LLM 配置完成指南

## ✅ 配置状态

**当前模式**: 本地 Ollama（保留云端切换能力）  
**配置文件**: 已创建  
**测试脚本**: 已创建  
**Ollama 状态**: 待安装

---

## 📋 已完成的工作

### 1. ✅ 创建 LLM Provider 文件

**位置**: [`src/prome/core/llm_provider.py`](file:///e:/PROME/src/prome/core/llm_provider.py)

**功能**:
- ✅ 支持本地 Ollama
- ✅ 支持云端智谱 AI
- ✅ 支持云端 OpenAI
- ✅ 一键切换功能

**使用示例**:
```python
from prome.core.llm_provider import LLMProvider

# 使用本地 LLM
llm = LLMProvider(model='qwen2.5:7b')
response = llm.generate("你好")

# 切换到云端
cloud_llm = llm.switch_to_cloud(provider='zhipu', api_key='your_key')
response = cloud_llm.generate("你好")
```

### 2. ✅ 创建环境变量模板

**位置**: [`.env`](file:///e:/PROME/.env)

**内容**:
```bash
# 本地 LLM
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:7b

# 云端 LLM（可选）
ZHIPUAI_API_KEY=your_zhipu_api_key_here
OPENAI_API_KEY=sk-your_openai_api_key_here
```

### 3. ✅ 创建测试脚本

**位置**: [`tests/test_llm_config.py`](file:///e:/PROME/tests/test_llm_config.py)

**运行测试**:
```bash
python tests/test_llm_config.py
```

---

## 🚀 下一步：安装 Ollama

### 步骤 1: 下载 Ollama（5 分钟）

1. **访问官网**: https://ollama.ai
2. **点击下载**: Windows 版本
3. **安装**: 双击安装包，按提示完成

### 步骤 2: 下载模型（10-30 分钟）

```bash
# 打开 PowerShell 或 CMD
ollama pull qwen2.5:7b
```

**说明**:
- 模型大小：~4.7GB
- 下载时间：取决于网速
- 其他模型：
  - `ollama pull qwen2.5:3b`（轻量版，~2GB）
  - `ollama pull qwen2.5:14b`（高性能版，~8GB）

### 步骤 3: 启动服务

```bash
# Ollama 会自动启动服务
# 如果没有启动，手动运行：
ollama serve
```

### 步骤 4: 测试运行

```bash
# 测试模型
ollama run qwen2.5:7b

# 输入测试问题
你好
```

### 步骤 5: 运行项目测试

```bash
python tests/test_llm_config.py
```

---

## 🔄 如何在本地和云端之间切换

### 方式 1: 代码中切换

```python
from prome.core.llm_provider import LLMProvider

# 1. 使用本地 LLM
llm = LLMProvider(model='qwen2.5:7b')
print(f"当前模式：{llm.mode}")  # local

# 2. 切换到云端
cloud_llm = llm.switch_to_cloud(provider='zhipu', api_key='your_api_key')
print(f"切换后模式：{cloud_llm.mode}")  # cloud

# 3. 切换回本地
local_llm = cloud_llm.switch_to_local(model='qwen2.5:7b')
print(f"切换回本地：{local_llm.mode}")  # local
```

### 方式 2: 使用便捷函数

```python
from prome.core.llm_provider import get_llm

# 使用本地
llm = get_llm(mode='local', model='qwen2.5:7b')

# 使用云端
llm = get_llm(mode='cloud', provider='zhipu', api_key='your_key')
```

### 方式 3: 修改配置文件

编辑 `.env` 文件:
```bash
# 本地模式
USE_LOCAL_LLM=true
OLLAMA_MODEL=qwen2.5:7b

# 云端模式
USE_LOCAL_LLM=false
CLOUD_PROVIDER=zhipu
ZHIPUAI_API_KEY=your_key
```

---

## 📊 本地 vs 云端 对比

| 特性 | 本地（Ollama） | 云端（智谱） |
|------|---------------|------------|
| **成本** | 免费 | ¥0.002/千 tokens |
| **速度** | ~2-3 秒/问 | ~1-2 秒/问 |
| **质量** | 优秀 | 非常好 |
| **隐私** | 完全私密 | 数据传输 |
| **网络** | 无需 | 需要 |
| **GPU** | 需要 | 不需要 |

---

## ⚙️ 高级配置

### 1. 修改默认模型

编辑 `src/prome/core/llm_provider.py`:
```python
class LLMProvider:
    def __init__(self, model: str = 'qwen2.5:7b'):  # 修改这里
        self.model = model
```

### 2. 修改 Ollama 地址

编辑 `.env`:
```bash
OLLAMA_BASE_URL=http://192.168.1.100:11434  # 远程服务器
```

### 3. 添加超时设置

编辑 `llm_provider.py`:
```python
def generate(self, prompt: str, timeout: int = 120):
    response = self.client.chat.completions.create(
        ...
        timeout=timeout  # 超时时间（秒）
    )
```

---

## 🐛 常见问题

### Q1: Ollama 安装后找不到命令

**解决**:
```bash
# 重启终端或添加环境变量
# Ollama 默认安装到：C:\Users\用户名\AppData\Local\Programs\Ollama
```

### Q2: 模型下载太慢

**解决**:
- 使用国内镜像
- 或选择更小的模型：`ollama pull qwen2.5:3b`

### Q3: 切换云端失败

**解决**:
```python
# 确保安装了云 SDK
pip install zhipuai  # 智谱
pip install openai   # OpenAI

# 设置环境变量
$env:ZHIPUAI_API_KEY="your_key"
```

### Q4: 显存不足

**解决**:
- 使用更小的模型：`qwen2.5:3b`
- 关闭其他 GPU 应用
- 使用云端

---

## ✅ 配置检查清单

- [ ] Ollama 已安装
- [ ] 模型已下载（`ollama pull qwen2.5:7b`）
- [ ] Ollama 服务正在运行
- [ ] LLM Provider 文件已创建
- [ ] .env 文件已配置
- [ ] 测试脚本可运行
- [ ] 本地模式测试通过
- [ ] （可选）云端 API Key 已配置

---

## 📚 参考资源

- **Ollama 官网**: https://ollama.ai
- **Qwen2.5 模型**: https://ollama.ai/library/qwen2.5
- **智谱 AI**: https://open.bigmodel.cn
- **OpenAI**: https://platform.openai.com

---

## 🎯 快速开始

```bash
# 1. 安装 Ollama
# 访问 https://ollama.ai 下载

# 2. 下载模型
ollama pull qwen2.5:7b

# 3. 启动服务（通常自动启动）
ollama serve

# 4. 运行测试
python tests/test_llm_config.py

# 5. 开始使用
python tests/real_simple_learning.py
```

---

**配置时间**: 2026-04-15  
**模式**: 本地 Ollama（保留云端切换）  
**状态**: ✅ 配置完成，待安装 Ollama
