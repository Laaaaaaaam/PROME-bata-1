# 🚀 双模型快速安装指南

## 📋 配置概览

**您的配置**:
- GPU: RTX 4070 Super (12GB)
- 存储：D 盘 SSD
- 模型：qwen2.5:7b + qwen2.5:3b

**模型用途**:
- **7B**: 主力模型（日常使用，性能优秀）
- **3B**: 备用模型（快速测试，简单任务）

---

## 🔧 安装步骤

### 方法 A：自动安装（推荐）

#### 步骤 1：安装 Ollama

1. 访问：https://ollama.ai/download
2. 下载 Windows 版安装包
3. 双击安装（安装位置无所谓，仅 1GB）
4. 安装完成后继续

#### 步骤 2：配置环境变量

**选项 1 - 用户环境变量（推荐）**：
```bash
# 以普通用户权限运行
python scripts/set_ollama_env.py
# 选择选项 1
```

**选项 2 - 批处理启动**：
```bash
# 创建启动脚本
python scripts/set_ollama_env.py
# 选择选项 3
# 然后双击运行：D:\ollama\start_ollama.bat
```

**选项 3 - 临时设置（快速测试）**：
```bash
# 在当前终端临时设置
python scripts/set_ollama_env.py
# 选择选项 4
# 然后立即运行安装脚本
```

#### 步骤 3：安装双模型

```bash
# 运行自动安装脚本
python scripts/install_dual_models.py
```

脚本会自动：
1. ✅ 检查 Ollama 安装
2. ✅ 检查服务运行
3. ✅ 配置模型路径
4. ✅ 下载 qwen2.5:7b（约 4GB，5-10 分钟）
5. ✅ 下载 qwen2.5:3b（约 2GB，2-5 分钟）
6. ✅ 验证安装
7. 🧪 可选：测试模型

---

### 方法 B：手动安装

#### 步骤 1：安装 Ollama
同上

#### 步骤 2：设置环境变量

**Windows 设置方法**：

1. 按 `Win + R`，输入 `sysdm.cpl`，回车
2. 点击"高级" → "环境变量"
3. 在"用户变量"或"系统变量"中点击"新建"
4. 变量名：`OLLAMA_MODELS`
5. 变量值：`D:\ollama\models`
6. 确定保存

#### 步骤 3：重启 Ollama 服务

**方法 1** - 任务管理器：
1. `Ctrl + Shift + Esc` 打开任务管理器
2. 找到 `ollama.exe`
3. 右键 → 结束任务
4. 重新运行 Ollama

**方法 2** - 命令行：
```bash
# 停止服务
taskkill /F /IM ollama.exe

# 启动服务（使用新配置）
ollama serve
```

#### 步骤 4：下载模型

```bash
# 下载主力模型
ollama pull qwen2.5:7b

# 下载备用模型
ollama pull qwen2.5:3b
```

#### 步骤 5：验证安装

```bash
# 查看已安装模型
ollama list

# 应该看到：
# NAME              ID           SIZE
# qwen2.5:7b        ...          4.7 GB
# qwen2.5:3b        ...          2.0 GB
```

---

## 🧪 测试配置

### 测试 1：检查模型

```bash
# 查看模型列表
ollama list
```

### 测试 2：运行测试脚本

```bash
python tests/test_llm_config.py
```

### 测试 3：手动测试模型

```bash
# 测试 7B 模型
ollama run qwen2.5:7b "你好，请介绍一下自己"

# 测试 3B 模型
ollama run qwen2.5:3b "你好，请介绍一下自己"
```

---

## 🎯 使用方法

### 默认使用 7B 模型

**配置文件**（`.env`）：
```bash
OLLAMA_MODEL=qwen2.5:7b
```

**代码中**：
```python
from prome.core.llm_provider import LLMProvider

llm = LLMProvider(model='qwen2.5:7b')  # 默认
```

### 切换到 3B 模型

**临时切换**：
```bash
ollama run qwen2.5:3b
```

**修改配置**：
```bash
# 编辑 .env 文件
OLLAMA_MODEL=qwen2.5:3b
```

**代码中**：
```python
llm = LLMProvider(model='qwen2.5:3b')
```

### 双模型同时使用

```python
from prome.core.llm_provider import LLMProvider

# 主力任务用 7B
llm_main = LLMProvider(model='qwen2.5:7b')
response1 = llm_main.generate("复杂任务...")

# 简单任务用 3B
llm_fast = LLMProvider(model='qwen2.5:3b')
response2 = llm_fast.generate("简单任务...")
```

---

## 📊 性能对比

| 任务类型 | 3B 耗时 | 7B 耗时 | 质量差异 |
|---------|--------|--------|---------|
| 简单问答 | ~1 秒 | ~2 秒 | 小 |
| 教程解析 | ~2 秒 | ~3 秒 | 中等 |
| 代码生成 | ~3 秒 | ~4 秒 | 明显 |
| 知识蒸馏 | ~5 秒 | ~6 秒 | 大 |

**建议**：
- 日常使用：7B（质量优先）
- 快速测试：3B（速度优先）
- 复杂任务：7B（必须）
- 简单查询：3B（足够）

---

## ⚠️ 常见问题

### Q1: 下载速度慢

**解决**：
```bash
# 使用国内镜像（如果有）
# 或等待下载完成（仅一次）
```

### Q2: 显存不足

**检查**：
```bash
nvidia-smi
```

**解决**：
- 关闭其他 GPU 应用（游戏、渲染等）
- 使用 3B 模型代替 7B
- 重启 Ollama 服务释放显存

### Q3: 模型路径不生效

**检查**：
```bash
# PowerShell
echo $env:OLLAMA_MODELS

# CMD
echo %OLLAMA_MODELS%
```

**解决**：
- 重启 Ollama 服务
- 重新登录 Windows
- 使用批处理启动

### Q4: 模型下载失败

**重试**：
```bash
ollama pull qwen2.5:7b
```

**删除后重新下载**：
```bash
ollama rm qwen2.5:7b
ollama pull qwen2.5:7b
```

---

## 📁 文件结构

安装完成后的目录结构：

```
D:\ollama\models\
├── blobs\          # 模型文件
├── manifests\      # 模型清单
└── configs\        # 配置文件

E:\PROME\
├── .env            # 环境变量配置
├── scripts\
│   ├── install_dual_models.py    # 自动安装脚本
│   └── set_ollama_env.py         # 环境变量配置工具
└── tests\
    └── test_llm_config.py        # 测试脚本
```

---

## 🎉 完成检查清单

- [ ] Ollama 已安装
- [ ] 环境变量已设置：`OLLAMA_MODELS=D:\ollama\models`
- [ ] Ollama 服务已重启
- [ ] qwen2.5:7b 已下载（~4.7GB）
- [ ] qwen2.5:3b 已下载（~2.0GB）
- [ ] `ollama list` 显示两个模型
- [ ] 测试脚本运行成功

---

## 📞 快速命令参考

```bash
# 查看模型
ollama list

# 运行模型
ollama run qwen2.5:7b "你好"

# 删除模型
ollama rm qwen2.5:3b

# 查看帮助
ollama --help

# 重启服务（任务管理器）
# 结束 ollama.exe 进程，然后重新运行

# 查看显存
nvidia-smi
```

---

## 🚀 下一步

安装完成后：

1. **测试配置**：
   ```bash
   python tests/test_llm_config.py
   ```

2. **运行真实任务**：
   ```bash
   python tests/real_simple_learning.py
   ```

3. **开始学习**：
   - 浏览网页学习教程
   - 自动生成技能代码
   - 构建知识图谱

---

**更新时间**: 2026-04-16  
**配置**: RTX 4070 Super (12GB) + D 盘 SSD  
**模型**: qwen2.5:7b + qwen2.5:3b 双模型
