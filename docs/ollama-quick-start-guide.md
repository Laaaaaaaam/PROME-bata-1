# 🚀 Ollama 快速使用指南

## ✅ 已安装模型

| 模型 | 大小 | 用途 | 推荐场景 |
|------|------|------|---------|
| **qwen3.5:4b** | 3.4 GB | 主力模型 | 日常使用、快速响应 |
| **qwen3.5:9b** | 6.6 GB | 高性能 | 复杂任务、高质量输出 |
| **qwen3-vl:8b** | 6.1 GB | 视觉多模态 | 图像理解、OCR |
| **deepseek-r1:8b** | 5.2 GB | 深度思考 | 数学推理、逻辑分析 |

---

## 📝 使用方法

### 方法 1：使用完整路径（推荐）

```bash
# 日常使用（4B 模型）
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" run qwen3.5:4b "你好"

# 高质量任务（9B 模型）
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" run qwen3.5:9b "帮我分析..."

# 视觉任务（VL 模型）
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" run qwen3-vl:8b "描述图片"

# 深度推理（R1 模型）
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" run deepseek-r1:8b "请推理..."
```

### 方法 2：使用快速启动脚本

```bash
# 运行交互式聊天脚本
scripts\ollama-chat.bat
```

脚本会提示您选择模型，然后可以连续对话。

### 方法 3：添加环境变量（永久方便）

**步骤**：
1. 按 `Win + R`，输入 `sysdm.cpl`
2. 点击"高级" → "环境变量"
3. 在"系统变量"中找到 `Path`
4. 点击"编辑" → "新建"
5. 添加：`C:\Users\Administrator\AppData\Local\Programs\Ollama\`
6. 确定保存
7. **重启终端**

之后就可以直接使用：
```bash
ollama run qwen3.5:4b "你好"
```

---

## 💡 实用示例

### 1. 日常问答
```bash
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" run qwen3.5:4b "Python 中如何读取 JSON 文件？"
```

### 2. 代码生成
```bash
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" run qwen3.5:4b "帮我写一个 Python 函数，计算两个数的和"
```

### 3. 复杂分析
```bash
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" run qwen3.5:9b "请分析这个项目的项目结构，并给出优化建议"
```

### 4. 图像理解
```bash
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" run qwen3-vl:8b "描述这张图片" --image path\to\image.jpg
```

### 5. 数学推理
```bash
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" run deepseek-r1:8b "请证明勾股定理"
```

---

## 🎯 模型选择建议

### 使用 qwen3.5:4b 当：
- ✅ 需要快速响应
- ✅ 日常对话和简单任务
- ✅ 代码编写和调试
- ✅ 显存紧张时

### 使用 qwen3.5:9b 当：
- ✅ 复杂问题分析
- ✅ 需要高质量输出
- ✅ 专业领域知识
- ✅ 长文本生成

### 使用 qwen3-vl:8b 当：
- ✅ 需要理解图片内容
- ✅ OCR 文字识别
- ✅ 图表分析
- ✅ 视觉问答

### 使用 deepseek-r1:8b 当：
- ✅ 数学问题求解
- ✅ 逻辑推理
- ✅ 复杂计算
- ✅ 需要深度思考

---

## ⚙️ 常用命令

```bash
# 查看已安装模型
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" list

# 查看模型详情
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" show qwen3.5:4b

# 删除模型
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" rm qwen3.5:9b

# 停止服务
taskkill /F /IM ollama.exe

# 重启服务
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" serve

# 查看显存使用
nvidia-smi
```

---

## 📊 性能参考

### 生成速度（RTX 4070 Super）

| 模型 | 速度 | 首 token 延迟 |
|------|------|-------------|
| qwen3.5:4b | ~30-40 t/s | ~0.5s |
| qwen3.5:9b | ~20-30 t/s | ~0.8s |
| qwen3-vl:8b | ~25-35 t/s | ~1.0s |
| deepseek-r1:8b | ~25-35 t/s | ~0.8s |

### 显存占用

| 模型 | 空闲时 | 运行时 |
|------|--------|--------|
| qwen3.5:4b | ~6GB | ~7-8GB |
| qwen3.5:9b | ~10GB | ~11-12GB |
| qwen3-vl:8b | ~8GB | ~9-10GB |
| deepseek-r1:8b | ~8GB | ~9-10GB |

---

## 🔧 故障排除

### 问题 1：无法识别 ollama 命令
**解决**：使用完整路径或添加环境变量（见上方）

### 问题 2：模型加载失败
**解决**：
```bash
# 重启服务
taskkill /F /IM ollama.exe
& "C:\Users\$env:USERNAME\AppData\Local\Programs\Ollama\ollama.exe" serve
```

### 问题 3：显存不足
**解决**：
- 关闭其他 GPU 应用
- 使用更小的模型（qwen3.5:4b）
- 重启 Ollama 服务释放显存

### 问题 4：响应慢
**解决**：
- 切换到更小的模型
- 检查 GPU 占用：`nvidia-smi`
- 确保使用 GPU 而非 CPU

---

## 📞 快速参考卡片

```
┌─────────────────────────────────────────────────────┐
│  模型选择快速参考                                    │
├─────────────────────────────────────────────────────┤
│  快速日常：ollama run qwen3.5:4b "问题"            │
│  高质量：ollama run qwen3.5:9b "问题"              │
│  看图：ollama run qwen3-vl:8b "描述" --image xxx   │
│  推理：ollama run deepseek-r1:8b "证明"            │
└─────────────────────────────────────────────────────┘
```

---

**配置时间**: 2026-04-16  
**GPU**: RTX 4070 Super (12GB)  
**模型**: 4 个模型已安装并验证可用  
**状态**: ✅ 完全配置完成
