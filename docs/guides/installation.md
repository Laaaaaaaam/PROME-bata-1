# 安装指南

本文档提供 PROME 系统的详细安装步骤，包括环境要求、依赖安装和系统配置。

---

## 环境要求

### 硬件要求

| 组件 | 最低要求 | 推荐配置 |
|------|----------|----------|
| **CPU** | 2核 | 4核+ |
| **内存** | 4GB | 8GB+ |
| **存储** | 5GB | 10GB+ |
| **网络** | 稳定网络连接 | 高速网络 |

### 软件要求

| 软件 | 版本要求 | 说明 |
|------|----------|------|
| **Python** | 3.9+ | 核心运行环境 |
| **pip** | 21.0+ | 包管理器 |
| **Git** | 2.0+ | 版本控制 |
| **操作系统** | Windows/Linux/macOS | 跨平台支持 |

### 可选依赖

| 软件 | 用途 | 说明 |
|------|------|------|
| **Neo4j** | 知识图谱存储 | 4.0+ |
| **Redis** | 缓存服务 | 6.0+ |
| **Docker** | 容器化部署 | 20.0+ |

---

## 安装步骤

### 步骤 1：克隆项目

```bash
# 使用 HTTPS
git clone https://github.com/your-username/PROME.git

# 或使用 SSH
git clone git@github.com:your-username/PROME.git

# 进入项目目录
cd PROME
```

### 步骤 2：创建虚拟环境

#### 使用 venv（推荐）

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

#### 使用 conda

```bash
# 创建 conda 环境
conda create -n prome python=3.9

# 激活环境
conda activate prome
```

### 步骤 3：安装依赖

#### 使用 pip

```bash
# 安装核心依赖
pip install -r requirements.txt

# 或使用 Poetry（推荐）
poetry install
```

#### 安装额外依赖

```bash
# 智谱 AI 支持
pip install zhipuai

# Pinecone 向量数据库
pip install pinecone-client

# Neo4j 图数据库
pip install neo4j

# Redis 缓存
pip install redis
```

### 步骤 4：配置环境变量

创建 `.env` 文件：

```bash
# 复制示例配置
cp .env.example .env

# 编辑配置文件
# Windows
notepad .env

# Linux/macOS
nano .env
```

#### 配置示例

```env
# LLM 配置（必填）
llm_api_key=your_api_key_here
llm_model=glm-4

# 或使用 OpenAI
# llm_api_key=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# llm_model=gpt-4

# Pinecone 配置（可选）
pinecone_api_key=your_pinecone_api_key_here
pinecone_environment=your_pinecone_environment_here

# Neo4j 配置（可选）
neo4j_uri=bolt://localhost:7687
neo4j_username=neo4j
neo4j_password=your_neo4j_password_here

# Redis 配置（可选）
redis_host=localhost
redis_port=6379
redis_password=your_redis_password_here

# 缓存配置
cache_l1_size=1000
cache_l1_ttl=1800
cache_l2_ttl=3600

# 环境池配置
pool_max_size=10
pool_idle_timeout=1800
pool_max_age=7200
```

### 步骤 5：初始化数据库（可选）

如果使用 ChromaDB 或 Neo4j：

```bash
# 初始化数据库
python scripts/db_init.py
```

### 步骤 6：验证安装

```bash
# 运行测试
pytest

# 或运行简单测试
python -c "from prome.core.config import get_settings; print(get_settings())"
```

---

## 快速开始

### 启动核心系统

```bash
python scripts/run_agent.py
```

### 启动前端面板

```bash
python scripts/run_frontend.py
```

访问 `http://localhost:5000` 查看前端面板。

---

## 安装验证

### 检查 Python 版本

```bash
python --version
# 应输出: Python 3.9.x 或更高
```

### 检查依赖安装

```bash
# 检查核心依赖
python -c "import pydantic; print(f'Pydantic: {pydantic.__version__}')"
python -c "import chromadb; print(f'ChromaDB: {chromadb.__version__}')"

# 检查可选依赖
python -c "import zhipuai; print('智谱 AI: 已安装')" 2>/dev/null || echo "智谱 AI: 未安装"
python -c "import neo4j; print('Neo4j: 已安装')" 2>/dev/null || echo "Neo4j: 未安装"
```

### 检查配置

```bash
# 验证环境变量
python -c "
from prome.core.config import get_settings
settings = get_settings()
print(f'LLM Model: {settings.llm_model}')
print(f'API Key: {settings.llm_api_key[:10]}...')
"
```

---

## 常见安装问题

### 问题 1：Python 版本不兼容

**症状**: 提示 Python 版本过低

**解决方案**:
```bash
# 使用 pyenv 安装 Python 3.9+
pyenv install 3.9.0
pyenv local 3.9.0
```

### 问题 2：依赖安装失败

**症状**: pip install 报错

**解决方案**:
```bash
# 升级 pip
python -m pip install --upgrade pip

# 清除缓存重新安装
pip cache purge
pip install -r requirements.txt --no-cache-dir
```

### 问题 3：虚拟环境激活失败

**症状**: Windows 下无法激活虚拟环境

**解决方案**:
```powershell
# 允许脚本执行
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# 重新激活
.\venv\Scripts\activate
```

### 问题 4：API Key 配置错误

**症状**: 提示"未配置 llm_api_key"

**解决方案**:
1. 检查 `.env` 文件是否存在
2. 确认 API Key 格式正确
3. 确保没有多余的空格或引号

---

## Docker 安装（可选）

### 使用 Docker Compose

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### Dockerfile 示例

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "scripts/run_agent.py"]
```

---

## 开发环境设置

### 安装开发依赖

```bash
# 安装开发工具
pip install -r requirements-dev.txt

# 或使用 Poetry
poetry install --with dev
```

### 配置 pre-commit

```bash
# 安装 pre-commit
pip install pre-commit

# 安装 hooks
pre-commit install
```

### 配置 IDE

#### VS Code

创建 `.vscode/settings.json`：

```json
{
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": true,
  "python.formatting.provider": "black",
  "editor.formatOnSave": true
}
```

#### PyCharm

1. 设置 Python 解释器为虚拟环境
2. 启用代码检查工具
3. 配置代码格式化工具

---

## 卸载

### 删除虚拟环境

```bash
# 退出虚拟环境
deactivate

# 删除虚拟环境目录
rm -rf venv  # Linux/macOS
rmdir /s venv  # Windows
```

### 删除项目

```bash
# 删除项目目录
cd ..
rm -rf PROME  # Linux/macOS
rmdir /s PROME  # Windows
```

---

## 下一步

- [配置指南](configuration.md) - 详细配置参数说明
- [操作手册](operation-manual.md) - 系统使用指南
- [故障排除](troubleshooting.md) - 常见问题解答

---

## 相关文档

- [README](../../README.md) - 项目概述
- [架构概述](../architecture/overview.md) - 系统架构
