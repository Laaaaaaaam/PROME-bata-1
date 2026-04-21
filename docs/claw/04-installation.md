# 安装部署指南

> **版本**: v1.0.0 | **更新日期**: 2026-04-11

---

## 1. 环境要求

### 1.1 系统要求

| 项目 | 最低要求 | 推荐配置 |
|------|----------|----------|
| 操作系统 | Windows 10 / macOS 10.15 / Ubuntu 18.04 | Windows 11 / macOS 13 / Ubuntu 22.04 |
| Python | 3.9+ | 3.11+ |
| 内存 | 4GB | 8GB+ |
| 磁盘 | 2GB | 10GB+ |
| CPU | 2核 | 4核+ |

### 1.2 依赖服务

| 服务 | 用途 | 必需 | 默认配置 |
|------|------|------|----------|
| ZhipuAI API | LLM 服务 | ✅ 是 | api_key 配置 |
| ChromaDB | 向量数据库 | ⚪ 可选 | 本地模式 |
| Neo4j | 知识图谱 | ⚪ 可选 | bolt://localhost:7687 |
| Redis | 分布式缓存 | ⚪ 可选 | localhost:6379 |

---

## 2. 安装步骤

### 2.1 方式一：pip 安装（推荐）

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/macOS
# 或
.\venv\Scripts\activate  # Windows

# 安装 PromeClaw
pip install -e ./prome-claw

# 验证安装
prome-claw --version
```

### 2.2 方式二：从源码安装

```bash
# 克隆仓库
git clone https://github.com/your-org/promeclaw.git
cd promeclaw

# 安装依赖
pip install -r prome-claw/requirements.txt

# 开发模式安装
pip install -e ./prome-claw
```

### 2.3 验证安装

```bash
# 检查版本
prome-claw --version

# 运行健康检查
prome-claw doctor

# 预期输出
✓ Python version: 3.11.x
✓ Dependencies installed
✓ Configuration valid
✓ LLM API accessible
```

---

## 3. 配置步骤

### 3.1 初始化配置

```bash
# 交互式初始化
prome-claw init

# 或手动创建配置文件
cp prome-claw/prome.config.yaml ./prome.config.yaml
cp .env.example .env
```

### 3.2 环境变量配置

**文件路径**: `.env`

```bash
# LLM settings
llm_api_key=your_zhipu_api_key_here
llm_model=glm-4.7-flash
llm_vision_model=glm-4v-flash
llm_max_tokens=4096
llm_temperature=0.7

# Memory settings (可选)
# neo4j_uri=bolt://localhost:7687
# neo4j_username=neo4j
# neo4j_password=your_neo4j_password

# Cache settings (可选)
# redis_hosts=localhost:6379
cache_l1_size=1000
cache_l1_ttl=1800

# General settings
log_level=INFO
```

### 3.3 YAML 配置文件

**文件路径**: `prome.config.yaml`

```yaml
# ==================== Engine ====================
engine:
  max_inner_iterations: 10
  inner_timeout_seconds: 60
  middle_similarity_threshold: 0.7
  middle_max_hypotheses: 10
  outer_success_threshold: 0.7
  outer_max_sim_trials: 3
  enable_parallel: true
  max_concurrent_tasks: 4

# ==================== Scheduler ====================
scheduler:
  policy: priority
  max_concurrent: 4
  retry_delay_seconds: 1.0
  max_retries: 3
  circuit_breaker:
    enabled: true
    threshold: 5
    reset_seconds: 60.0
  rate_limit:
    per_second: 100.0

# ==================== LLM Proxy ====================
llm:
  profiles:
    - provider: zhipu
      model: glm-4-flash
      auth_method: api_key
      api_key: ${ZHIPU_API_KEY}
      priority: 0
      max_tokens: 2000
      temperature: 0.7
  failover_enabled: true
  cache:
    enabled: true
    l1_maxsize: 1000
    l1_ttl_seconds: 1800

# ==================== Memory ====================
memory:
  context_ram:
    max_size: 100
  vector_db:
    backend: chroma
    persist_directory: data/chroma_db
    embedding_model: all-MiniLM-L6-v2
  graph_db:
    backend: networkx  # 或 neo4j

# ==================== Vision ====================
vision:
  model: glm-4v-flash
  max_tokens: 4096
  temperature: 0.3
  timeout_seconds: 30
  cache:
    enabled: true
    ttl_seconds: 3600
    max_size: 100

# ==================== Monitor ====================
monitor:
  backend: noop  # noop | prometheus | file_log
  prometheus:
    port: 9090
```

---

## 4. 可选服务配置

### 4.1 Neo4j 配置

```bash
# Docker 启动 Neo4j
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password123 \
  neo4j:5.0

# 更新 .env
neo4j_uri=bolt://localhost:7687
neo4j_username=neo4j
neo4j_password=password123
```

### 4.2 Redis 配置

```bash
# Docker 启动 Redis
docker run -d \
  --name redis \
  -p 6379:6379 \
  redis:7.0

# 更新 .env
redis_hosts=localhost:6379
```

### 4.3 Prometheus 配置

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'promeclaw'
    static_configs:
      - targets: ['localhost:9090']
```

```bash
# 启动 Prometheus
docker run -d \
  --name prometheus \
  -p 9091:9090 \
  -v ./prometheus.yml:/etc/prometheus/prometheus.yml \
  prom/prometheus

# 更新 prome.config.yaml
monitor:
  backend: prometheus
  prometheus:
    port: 9090
```

---

## 5. 启动服务

### 5.1 开发模式

```bash
# 启动服务（前台）
prome-claw server start

# 启动服务（后台）
prome-claw server start --daemon

# 查看日志
tail -f logs/prome-claw.log
```

### 5.2 生产模式

```bash
# 使用 systemd (Linux)
sudo cp scripts/promeclaw.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable promeclaw
sudo systemctl start promeclaw

# 使用 launchd (macOS)
cp scripts/com.promeclaw.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.promeclaw.plist
```

### 5.3 Docker 部署

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY prome-claw /app/prome-claw
RUN pip install -e ./prome-claw

EXPOSE 8000 9090

CMD ["prome-claw", "server", "start"]
```

```bash
# 构建镜像
docker build -t promeclaw:latest .

# 运行容器
docker run -d \
  --name promeclaw \
  -p 8000:8000 -p 9090:9090 \
  -v $(pwd)/data:/app/data \
  -e ZHIPU_API_KEY=your_key \
  promeclaw:latest
```

---

## 6. 验证部署

### 6.1 健康检查

```bash
# CLI 检查
prome-claw doctor

# 预期输出
✓ Python version: 3.11.x
✓ Dependencies installed
✓ Configuration valid
✓ LLM API accessible
✓ Memory system initialized
✓ Vision module ready
```

### 6.2 功能测试

```bash
# 测试 LLM 调用
prome-claw intelligent run --task "你好，请自我介绍"

# 测试视觉功能
prome-claw vision capture --full --prompt "描述这张图片"

# 测试浏览器自动化
prome-claw browser run --script test_script.json
```

### 6.3 性能验证

```bash
# 运行性能基准
python -m prome_claw.benchmark

# 预期输出
Inner Loop P99: < 1s ✓
Memory RAM P99: < 10ms ✓
Vector DB P99: < 100ms ✓
LLM Cache Hit: > 60% ✓
```

---

## 7. 常见安装问题

### 7.1 依赖安装失败

```bash
# 问题：chromadb 安装失败
# 解决：安装构建工具
# Ubuntu/Debian
sudo apt-get install build-essential

# macOS
xcode-select --install

# Windows
# 安装 Visual Studio Build Tools
```

### 7.2 权限问题

```bash
# 问题：Permission denied
# 解决：使用虚拟环境或用户安装
pip install --user -e ./prome-claw
```

### 7.3 API 连接问题

```bash
# 问题：LLM API 连接失败
# 解决：检查网络和 API Key
curl -H "Authorization: Bearer $ZHIPU_API_KEY" \
  https://open.bigmodel.cn/api/paas/v4/models
```

---

## 8. 卸载

```bash
# 卸载包
pip uninstall prome-claw

# 清理数据（可选）
rm -rf data/
rm -rf logs/

# 清理配置（可选）
rm prome.config.yaml .env
```
