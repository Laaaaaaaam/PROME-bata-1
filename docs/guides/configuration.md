# 配置指南

本文档详细说明 PROME 系统的所有配置项，包括参数含义、默认值、取值范围和配置示例。

---

## 配置文件

PROME 使用 `.env` 文件进行配置管理，支持环境变量覆盖。

### 配置文件位置

```
PROME/
├── .env                # 主配置文件
├── .env.example        # 配置示例
└── .env.local          # 本地配置（可选，优先级更高）
```

---

## 核心配置

### LLM 配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `llm_api_key` | string | - | **必填**，LLM API 密钥 |
| `llm_model` | string | `glm-4` | LLM 模型名称 |
| `llm_temperature` | float | `0.7` | 生成温度（0-1） |
| `llm_max_tokens` | int | `2000` | 最大生成 token 数 |

#### 配置示例

```env
# 使用智谱 AI（国内免费）
llm_api_key=your_zhiyuan_api_key_here
llm_model=glm-4
llm_temperature=0.7
llm_max_tokens=2000

# 或使用 OpenAI
# llm_api_key=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
# llm_model=gpt-4
# llm_temperature=0.7
# llm_max_tokens=2000
```

#### 支持的模型

| 提供商 | 模型名称 | 说明 |
|--------|----------|------|
| **智谱 AI** | `glm-4` | 推荐，国内免费 |
| **智谱 AI** | `glm-3-turbo` | 快速响应 |
| **OpenAI** | `gpt-4` | 高质量 |
| **OpenAI** | `gpt-3.5-turbo` | 经济实惠 |

---

## 数据库配置

### Pinecone 配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `pinecone_api_key` | string | - | Pinecone API 密钥 |
| `pinecone_environment` | string | - | Pinecone 环境 |
| `pinecone_index_name` | string | `prome` | 索引名称 |

#### 配置示例

```env
pinecone_api_key=your_pinecone_api_key_here
pinecone_environment=us-west1-gcp
pinecone_index_name=prome
```

### Neo4j 配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `neo4j_uri` | string | `bolt://localhost:7687` | Neo4j URI |
| `neo4j_username` | string | `neo4j` | 用户名 |
| `neo4j_password` | string | - | 密码 |
| `neo4j_database` | string | `neo4j` | 数据库名称 |

#### 配置示例

```env
neo4j_uri=bolt://localhost:7687
neo4j_username=neo4j
neo4j_password=your_neo4j_password_here
neo4j_database=neo4j
```

### Redis 配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `redis_host` | string | `localhost` | Redis 主机 |
| `redis_port` | int | `6379` | Redis 端口 |
| `redis_password` | string | - | Redis 密码 |
| `redis_db` | int | `0` | 数据库编号 |

#### 配置示例

```env
redis_host=localhost
redis_port=6379
redis_password=your_redis_password_here
redis_db=0
```

---

## 缓存配置

### L1 缓存配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `cache_l1_size` | int | `1000` | L1 缓存大小 |
| `cache_l1_ttl` | int | `1800` | L1 缓存 TTL（秒） |

### L2 缓存配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `cache_l2_ttl` | int | `3600` | L2 缓存 TTL（秒） |
| `cache_l2_backend` | string | `redis` | L2 缓存后端 |

#### 配置示例

```env
# L1 缓存（内存）
cache_l1_size=1000
cache_l1_ttl=1800

# L2 缓存（Redis）
cache_l2_ttl=3600
cache_l2_backend=redis
```

---

## 环境池配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `pool_max_size` | int | `10` | 池最大实例数 |
| `pool_idle_timeout` | int | `1800` | 空闲超时（秒） |
| `pool_max_age` | int | `7200` | 最大存活时间（秒） |
| `pool_cleanup_interval` | int | `300` | 清理间隔（秒） |

#### 配置示例

```env
pool_max_size=10
pool_idle_timeout=1800
pool_max_age=7200
pool_cleanup_interval=300
```

---

## 日志配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `log_level` | string | `INFO` | 日志级别 |
| `log_file` | string | `logs/prome.log` | 日志文件路径 |
| `log_max_size` | int | `10485760` | 日志文件最大大小（字节） |
| `log_backup_count` | int | `5` | 日志备份数量 |

#### 日志级别

| 级别 | 说明 |
|------|------|
| `DEBUG` | 调试信息 |
| `INFO` | 一般信息 |
| `WARNING` | 警告信息 |
| `ERROR` | 错误信息 |
| `CRITICAL` | 严重错误 |

#### 配置示例

```env
log_level=INFO
log_file=logs/prome.log
log_max_size=10485760
log_backup_count=5
```

---

## 三环配置

### Inner Loop 配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `inner_loop_max_iterations` | int | `10` | 最大迭代次数 |
| `inner_loop_timeout` | int | `60` | 超时时间（秒） |

### Middle Loop 配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `middle_loop_similarity_threshold` | float | `0.7` | 相似度阈值 |
| `middle_loop_max_hypotheses` | int | `10` | 最大假设数量 |

### Outer Loop 配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `outer_loop_success_threshold` | float | `0.7` | 成功阈值 |
| `outer_loop_max_sim_trials` | int | `3` | 最大模拟试验次数 |

#### 配置示例

```env
# Inner Loop
inner_loop_max_iterations=10
inner_loop_timeout=60

# Middle Loop
middle_loop_similarity_threshold=0.7
middle_loop_max_hypotheses=10

# Outer Loop
outer_loop_success_threshold=0.7
outer_loop_max_sim_trials=3
```

---

## 技能库配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `skill_max_code_length` | int | `5000` | 最大代码长度 |
| `skill_execution_timeout` | int | `5` | 执行超时（秒） |
| `skill_registration_threshold` | float | `0.7` | 注册阈值 |

#### 配置示例

```env
skill_max_code_length=5000
skill_execution_timeout=5
skill_registration_threshold=0.7
```

---

## 安全配置

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `security_allowed_modules` | string | `math,random,time` | 允许导入的模块 |
| `security_forbidden_patterns` | string | - | 禁止的模式 |

#### 配置示例

```env
security_allowed_modules=math,random,time,datetime,json,re,collections
```

---

## 完整配置示例

```env
# ==================== LLM 配置 ====================
llm_api_key=your_api_key_here
llm_model=glm-4
llm_temperature=0.7
llm_max_tokens=2000

# ==================== 数据库配置 ====================
# Pinecone
pinecone_api_key=your_pinecone_api_key_here
pinecone_environment=us-west1-gcp
pinecone_index_name=prome

# Neo4j
neo4j_uri=bolt://localhost:7687
neo4j_username=neo4j
neo4j_password=your_neo4j_password_here
neo4j_database=neo4j

# Redis
redis_host=localhost
redis_port=6379
redis_password=your_redis_password_here
redis_db=0

# ==================== 缓存配置 ====================
cache_l1_size=1000
cache_l1_ttl=1800
cache_l2_ttl=3600
cache_l2_backend=redis

# ==================== 环境池配置 ====================
pool_max_size=10
pool_idle_timeout=1800
pool_max_age=7200
pool_cleanup_interval=300

# ==================== 日志配置 ====================
log_level=INFO
log_file=logs/prome.log
log_max_size=10485760
log_backup_count=5

# ==================== 三环配置 ====================
# Inner Loop
inner_loop_max_iterations=10
inner_loop_timeout=60

# Middle Loop
middle_loop_similarity_threshold=0.7
middle_loop_max_hypotheses=10

# Outer Loop
outer_loop_success_threshold=0.7
outer_loop_max_sim_trials=3

# ==================== 技能库配置 ====================
skill_max_code_length=5000
skill_execution_timeout=5
skill_registration_threshold=0.7

# ==================== 安全配置 ====================
security_allowed_modules=math,random,time,datetime,json,re,collections
```

---

## 配置验证

### 验证配置

```python
from prome.core.config import get_settings

settings = get_settings()

print(f"LLM Model: {settings.llm_model}")
print(f"LLM API Key: {settings.llm_api_key[:10]}...")
print(f"Cache L1 Size: {settings.cache_l1_size}")
print(f"Pool Max Size: {settings.pool_max_size}")
```

### 配置检查脚本

```bash
python -c "
from prome.core.config import get_settings
from prome.core.exceptions import ConfigurationError

try:
    settings = get_settings()
    if not settings.llm_api_key:
        raise ConfigurationError('llm_api_key is required')
    print('✓ Configuration is valid')
except Exception as e:
    print(f'✗ Configuration error: {e}')
"
```

---

## 配置最佳实践

### 1. 安全性

- 不要将 `.env` 文件提交到版本控制
- 使用环境变量管理敏感信息
- 定期轮换 API 密钥

### 2. 性能优化

- 根据硬件配置调整缓存大小
- 合理设置环境池大小
- 优化日志级别

### 3. 环境隔离

- 使用不同的配置文件区分环境
- 开发环境使用本地数据库
- 生产环境使用云端服务

---

## 相关文档

- [安装指南](installation.md) - 系统安装步骤
- [操作手册](operation-manual.md) - 系统使用指南
- [故障排除](troubleshooting.md) - 常见问题解答
