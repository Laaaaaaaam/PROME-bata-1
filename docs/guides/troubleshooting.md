# 故障排除指南

本文档提供 PROME 系统的常见问题解答、故障排除方法和错误代码解释。

---

## 常见问题

### 安装问题

#### Q1: Python 版本不兼容

**症状**: 提示 Python 版本过低

**解决方案**:
```bash
# 检查 Python 版本
python --version

# 使用 pyenv 安装 Python 3.9+
pyenv install 3.9.0
pyenv local 3.9.0
```

#### Q2: 依赖安装失败

**症状**: pip install 报错

**解决方案**:
```bash
# 升级 pip
python -m pip install --upgrade pip

# 清除缓存重新安装
pip cache purge
pip install -r requirements.txt --no-cache-dir

# 使用国内镜像
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

#### Q3: 虚拟环境激活失败

**症状**: Windows 下无法激活虚拟环境

**解决方案**:
```powershell
# 允许脚本执行
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# 重新激活
.\venv\Scripts\activate
```

---

### 配置问题

#### Q4: API Key 配置错误

**症状**: 提示"未配置 llm_api_key"

**解决方案**:
1. 检查 `.env` 文件是否存在
2. 确认 API Key 格式正确
3. 确保没有多余的空格或引号

```bash
# 验证配置
python -c "
from prome.core.config import get_settings
settings = get_settings()
print(f'API Key: {settings.llm_api_key[:10]}...')
"
```

#### Q5: 数据库连接失败

**症状**: 无法连接 Neo4j 或 Redis

**解决方案**:
```bash
# 检查服务状态
# Neo4j
neo4j status

# Redis
redis-cli ping

# 检查配置
python -c "
from prome.core.config import get_settings
settings = get_settings()
print(f'Neo4j URI: {settings.neo4j_uri}')
print(f'Redis Host: {settings.redis_host}')
"
```

---

### 运行问题

#### Q6: LLM 调用超时

**症状**: LLM API 调用超时

**解决方案**:
1. 检查网络连接
2. 验证 API Key 有效性
3. 检查 API 配额

```python
# 测试 LLM 连接
from src.prome.llm.provider import LLMProvider

provider = LLMProvider()
response = provider.generate("测试连接")
print(response)
```

#### Q7: 内存不足

**症状**: 系统提示内存不足

**解决方案**:
```python
# 清理缓存
from src.prome.llm.cache import LLMCache
cache = LLMCache()
cache.clear()

# 减少缓存大小
# 在 .env 中设置
# cache_l1_size=500
```

#### Q8: 向量数据库加载失败

**症状**: 无法加载向量数据库

**解决方案**:
```bash
# 检查文件格式
python -c "
import json
with open('data/vector_db.json', 'r') as f:
    data = json.load(f)
    print(f'Items: {len(data.get(\"items\", []))}')
"

# 重新初始化
python scripts/db_init.py
```

---

## 错误代码解释

### 错误代码表

| 错误代码 | 描述 | 解决方案 |
|----------|------|----------|
| `E001` | LLM API 调用失败 | 检查 API Key 和网络 |
| `E002` | 向量数据库错误 | 检查数据库文件 |
| `E003` | 技能执行失败 | 检查技能参数 |
| `E004` | 配置错误 | 检查 .env 文件 |
| `E005` | 内存不足 | 清理缓存或增加内存 |
| `E006` | 超时错误 | 增加超时时间 |
| `E007` | 权限错误 | 检查文件权限 |
| `E008` | 安全检查失败 | 检查代码安全性 |

### 错误处理示例

```python
from src.prome.core.exceptions import (
    LLMException,
    VectorDBException,
    SkillException,
    ConfigurationError
)

try:
    result = agent.run_inner_loop(initial_state, goal)
except LLMException as e:
    print(f"LLM 错误: {e}")
    # 检查 API Key 和网络
except VectorDBException as e:
    print(f"向量数据库错误: {e}")
    # 检查数据库文件
except SkillException as e:
    print(f"技能执行错误: {e}")
    # 检查技能参数
except ConfigurationError as e:
    print(f"配置错误: {e}")
    # 检查 .env 文件
```

---

## 故障排除流程

### 通用故障排除流程

```
┌─────────────────────────────────────────────────────────────┐
│                    故障排除流程                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   1. 识别问题                                               │
│   └── 查看错误信息                                          │
│   └── 查看日志文件                                          │
│                                                             │
│   2. 定位原因                                               │
│   └── 检查配置                                              │
│   └── 检查环境                                              │
│   └── 检查依赖                                              │
│                                                             │
│   3. 应用解决方案                                           │
│   └── 参考错误代码表                                        │
│   └── 查看常见问题                                          │
│   └── 搜索文档                                              │
│                                                             │
│   4. 验证修复                                               │
│   └── 重新运行                                              │
│   └── 检查日志                                              │
│   └── 确认功能正常                                          │
│                                                             │
│   5. 记录问题                                               │
│   └── 记录解决方案                                          │
│   └── 更新文档                                              │
│   └── 提交 Issue                                            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 日志分析

### 查看日志

```bash
# 查看实时日志
tail -f logs/prome.log

# 过滤错误
grep ERROR logs/prome.log

# 查看最近 100 行
tail -n 100 logs/prome.log

# 按时间过滤
grep "2026-04-10" logs/prome.log
```

### 日志分析工具

```python
from src.prome.core.logger import LogAnalyzer

# 初始化日志分析器
analyzer = LogAnalyzer("logs/prome.log")

# 统计错误
errors = analyzer.count_errors()
print(f"错误数量: {errors}")

# 按类型统计
error_types = analyzer.group_by_type()
for error_type, count in error_types.items():
    print(f"{error_type}: {count}")

# 按时间统计
timeline = analyzer.timeline()
for time, count in timeline.items():
    print(f"{time}: {count}")
```

---

## 性能问题

### 性能诊断

```python
from src.prome.core.monitor import PerformanceMonitor

# 初始化监控器
monitor = PerformanceMonitor()

# 开始监控
monitor.start()

# 执行任务
result = agent.run_inner_loop(initial_state, goal)

# 停止监控
monitor.stop()

# 获取性能指标
metrics = monitor.get_metrics()
print(f"执行时间: {metrics['duration']:.2f}秒")
print(f"LLM 调用次数: {metrics['llm_calls']}")
print(f"缓存命中率: {metrics['cache_hit_rate']:.2%}")
```

### 性能优化建议

1. **启用缓存**: 配置 LLM 缓存减少 API 调用
2. **批量处理**: 使用批量处理器提高吞吐量
3. **环境池**: 配置环境池减少初始化时间
4. **并行处理**: 使用多进程并行处理任务

---

## 网络问题

### 网络诊断

```bash
# 测试网络连接
ping api.openai.com

# 测试 API 连接
curl -X POST https://api.openai.com/v1/chat/completions \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "gpt-4", "messages": [{"role": "user", "content": "test"}]}'
```

### 代理配置

```env
# 配置代理
HTTP_PROXY=http://proxy.example.com:8080
HTTPS_PROXY=http://proxy.example.com:8080
NO_PROXY=localhost,127.0.0.1
```

---

## 数据库问题

### Neo4j 问题

#### 连接失败

```bash
# 检查 Neo4j 状态
neo4j status

# 启动 Neo4j
neo4j start

# 检查端口
netstat -an | grep 7687
```

#### 查询超时

```cypher
-- 增加查询超时时间
CALL dbms.setConfigValue('dbms.transaction.timeout', '60s')
```

### Redis 问题

#### 连接失败

```bash
# 检查 Redis 状态
redis-cli ping

# 启动 Redis
redis-server

# 检查端口
netstat -an | grep 6379
```

#### 内存不足

```bash
# 检查 Redis 内存使用
redis-cli info memory

# 清理 Redis
redis-cli FLUSHALL
```

---

## 安全问题

### 安全检查失败

**症状**: 技能代码安全检查失败

**解决方案**:
1. 检查代码中的禁止模式
2. 简化代码逻辑
3. 使用允许的模块替代

```python
# 检查代码安全性
from src.prome.skills.self_writer import SelfWriter

self_writer = SelfWriter()
safety_result = self_writer.check_safety(code)

if not safety_result.passed:
    print(f"安全问题: {safety_result.issues}")
```

---

## 获取帮助

### 文档资源

- [README](../../README.md) - 项目概述
- [架构概述](../architecture/overview.md) - 系统架构
- [安装指南](installation.md) - 安装步骤
- [配置指南](configuration.md) - 配置说明

### 社区支持

- **GitHub Issues**: 提交问题和建议
- **邮箱**: 2667605815@qq.com

### 提交 Issue

提交 Issue 时请包含：

1. **问题描述**: 详细描述遇到的问题
2. **环境信息**: 操作系统、Python 版本、依赖版本
3. **复现步骤**: 如何复现问题
4. **错误日志**: 相关的错误日志
5. **预期结果**: 期望的行为

---

## 相关文档

- [安装指南](installation.md) - 系统安装步骤
- [配置指南](configuration.md) - 配置参数说明
- [操作手册](operation-manual.md) - 系统使用指南
