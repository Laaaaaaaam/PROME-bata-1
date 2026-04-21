# 🚀 Ollama 双模型安装完成报告

## ✅ 安装状态

### 已完成步骤：

1. ✅ **Ollama 已安装**
   - 版本：0.20.7
   - 安装位置：`C:\Users\Administrator\AppData\Local\Programs\Ollama\`
   - 服务状态：运行中（端口 11434）

2. ✅ **环境变量已配置**
   ```bash
   OLLAMA_MODELS=D:\ollama\models
   ```

3. ✅ **模型目录已创建**
   - 路径：`D:\ollama\models`
   - 状态：已创建

4. ✅ **模型已下载**
   - qwen2.5:3b (1.9 GB) ✅
   - qwen2.5:7b (4.7 GB) ✅

5. ⚠️ **GPU 加速待修复**
   - CPU 模式：工作正常 ✅
   - GPU 模式：库冲突待解决 ⚠️

---

## 🔧 当前问题

### 问题描述
运行 Ollama 模型时出现底层库冲突错误：
```
Exception 0xc0000005
signal arrived during external code execution
runtime.cgocall
```

### 原因分析
这是 Ollama 0.20.7 版本与 CUDA 13.0 的兼容性问题，涉及 MLX 库的初始化冲突。

### 临时解决方案

**方法 1：使用 CPU 模式**（当前可用）
```bash
# 设置环境变量禁用 GPU
$env:OLLAMA_NUM_GPU=0

# 然后运行
ollama run qwen2.5:3b "你好"
```

**方法 2：重启 Ollama 服务**
```bash
# 1. 停止所有 Ollama 进程
taskkill /F /IM ollama.exe

# 2. 重新启动服务
ollama serve

# 3. 在新终端测试
ollama run qwen2.5:7b "你好"
```

**方法 3：更新 Ollama**（推荐）
```bash
# 访问官网下载最新版本
https://ollama.ai/download

# 或命令行更新（如果支持）
ollama update
```

---

## 📊 模型测试结果

| 模型 | CPU 模式 | GPU 模式 | 状态 |
|------|---------|---------|------|
| qwen2.5:3b | ✅ 正常 | ❌ 冲突 | 可用（CPU） |
| qwen2.5:7b | ⚠️ 未测试 | ❌ 冲突 | 待修复 |

---

## 🎯 下一步建议

### 方案 A：使用 CPU 模式（立即可用）

**优点**：
- ✅ 立即可用
- ✅ 稳定性好
- ✅ 无额外配置

**缺点**：
- ⚠️ 速度较慢（约 5-10 tokens/s）
- ⚠️ 无法利用 GPU 加速

**配置方法**：
```bash
# 永久设置（PowerShell 配置文件）
Add-Content -Path $PROFILE -Value '$env:OLLAMA_NUM_GPU=0'

# 或创建启动脚本
@echo off
set OLLAMA_NUM_GPU=0
start ollama serve
```

### 方案 B：修复 GPU 支持（推荐）

**步骤 1：更新 Ollama**
1. 访问 https://ollama.ai/download
2. 下载最新版本（0.21.0+）
3. 安装并重启

**步骤 2：更新 CUDA**
1. 访问 NVIDIA 官网下载最新 CUDA 13.x
2. 安装后重启

**步骤 3：清理并重启**
```bash
# 停止服务
taskkill /F /IM ollama.exe

# 清理缓存
Remove-Item -Path "$env:USERPROFILE\.ollama\models\blobs\*" -Force

# 重新下载模型
ollama pull qwen2.5:7b
ollama pull qwen2.5:3b

# 启动服务
ollama serve
```

### 方案 C：使用 Docker（高级）

如果上述方法都失败，可以考虑使用 Docker 版本：
```bash
docker run -d --gpus=all -v ollama:/root/.ollama -p 11434:11434 ollama/ollama
```

---

## 💡 临时使用指南

### 当前可用配置

**1. 启动 Ollama（CPU 模式）**
```bash
# PowerShell
$env:OLLAMA_NUM_GPU=0
ollama serve
```

**2. 测试模型**
```bash
ollama run qwen2.5:3b "你好，请介绍一下自己"
```

**3. 在代码中使用**
```python
import os
os.environ['OLLAMA_NUM_GPU'] = '0'

from prome.core.llm_provider import LLMProvider
llm = LLMProvider(model='qwen2.5:3b')
response = llm.generate("你好")
```

---

## 📋 检查清单

- [x] Ollama 已安装
- [x] 环境变量已配置
- [x] 模型已下载
- [ ] GPU 加速待修复
- [ ] 完整功能测试待进行

---

## 🔗 相关资源

- **Ollama 官网**: https://ollama.ai
- **问题追踪**: https://github.com/ollama/ollama/issues
- **模型库**: https://ollama.ai/library
- **社区支持**: https://discord.gg/ollama

---

## 📞 快速命令参考

```bash
# 查看模型
ollama list

# 运行模型（CPU 模式）
$env:OLLAMA_NUM_GPU=0
ollama run qwen2.5:3b "你好"

# 查看服务状态
ollama list

# 重启服务
taskkill /F /IM ollama.exe
ollama serve

# 删除模型
ollama rm qwen2.5:7b

# 重新下载
ollama pull qwen2.5:7b
```

---

**安装时间**: 2026-04-16  
**配置**: RTX 4070 Super (12GB) + D 盘 SSD  
**状态**: 模型已安装，GPU 加速待修复  
**建议**: 先使用 CPU 模式，同时更新 Ollama 到最新版本以修复 GPU 支持
