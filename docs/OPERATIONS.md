# PROME 运维手册

## 健康检查

### 健康检查端点

```python
from prome.meta.health import HealthChecker

checker = HealthChecker(ctrl)
result = await checker.check()
```

### check() 方法返回值

| 字段 | 类型 | 说明 |
|------|------|------|
| `store` | bool | SQLite存储是否健康 |
| `loop` | bool | 主循环是否运行 |
| `chroma` | bool | ChromaDB是否健康 |
| `perception` | bool | 感知管道是否正常 |
| `healthy` | bool | 整体健康状态 |

### 健康检查实现

```python
class HealthChecker:
    async def check(self) -> Dict[str, Any]:
        results = {}
        
        async def ping_store() -> bool:
            try:
                if self.c.store._conn is None:
                    return False
                await self.c.store.get_state("test_health_check_id")
                return True
            except Exception:
                return False

        async def ping_loop() -> bool:
            try:
                return self.c.task is not None and not self.c.task.done()
            except Exception:
                return False

        async def ping_chroma() -> bool:
            try:
                stats = self.c.chroma.get_error_statistics()
                return isinstance(stats, dict)
            except Exception:
                return False

        async def ping_perception() -> bool:
            try:
                return self.c.perception is not None
            except Exception:
                return False

        check_results = await asyncio.gather(
            ping_store(),
            ping_loop(),
            ping_chroma(),
            ping_perception(),
            return_exceptions=True,
        )

        results["store"] = check_results[0] is True
        results["loop"] = check_results[1] is True
        results["chroma"] = check_results[2] is True
        results["perception"] = check_results[3] is True
        results["healthy"] = all(r is True for r in check_results[:2])

        return results
```

## 配置项

### MetaConfig 配置

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `db_path` | str | "data/world_state.db" | SQLite数据库路径 |
| `chroma_path` | str | "data/chroma_db" | ChromaDB持久化目录 |
| `env` | list[str] | ["default"] | 环境标签列表 |
| `max_loop_hz` | float | 10.0 | 最大循环频率(Hz) |
| `llm_timeout` | float | 10.0 | LLM调用超时(秒) |

### Settings 完整配置

#### LLM设置

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `llm_api_key` | str | 必填 | LLM API密钥 |
| `llm_model` | str | "glm-4.7-flash" | 文本模型名称 |
| `llm_vision_model` | str | "glm-4v-flash" | 视觉模型名称 |
| `llm_max_tokens` | int | 4096 | 最大生成token数 |
| `llm_temperature` | float | 0.7 | 采样温度 |
| `llm_enable_thinking` | bool | True | 启用思考模式 |

#### 数据库连接池设置

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `db_pool_max_connections` | int | 50 | 最大连接数 |
| `db_pool_min_connections` | int | 5 | 最小连接数 |
| `db_pool_connection_timeout` | float | 30.0 | 连接超时(秒) |
| `db_pool_idle_timeout` | float | 1800.0 | 空闲超时(秒) |
| `db_pool_max_age` | float | 7200.0 | 最大存活时间(秒) |
| `db_pool_health_check_interval` | float | 60.0 | 健康检查间隔(秒) |

#### Neo4j设置

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `neo4j_uri` | Optional[str] | None | Neo4j连接URI |
| `neo4j_username` | Optional[str] | None | 用户名 |
| `neo4j_password` | Optional[str] | None | 密码 |
| `neo4j_pool_size` | int | 20 | 连接池大小 |

#### ChromaDB设置

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `chroma_persist_directory` | str | "data/chroma_db" | 持久化目录 |
| `chroma_pool_size` | int | 10 | 连接池大小 |

#### 分布式缓存设置 (OPT-007)

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `redis_hosts` | str | "" | Redis主机列表 |
| `redis_password` | Optional[str] | None | Redis密码 |
| `cache_l1_size` | int | 1000 | L1缓存大小 |
| `cache_l1_ttl` | int | 1800 | L1缓存TTL(秒) |
| `cache_l2_ttl` | int | 3600 | L2缓存TTL(秒) |
| `cache_enable_sync` | bool | True | 启用同步 |
| `cache_enable_failover` | bool | True | 启用故障转移 |
| `cache_replication_factor` | int | 2 | 复制因子 |
| `cache_virtual_nodes` | int | 150 | 虚拟节点数 |

#### 模型量化设置 (OPT-008)

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `embedding_model` | str | "all-MiniLM-L6-v2" | 嵌入模型 |
| `use_quantized_embedding` | bool | True | 使用量化嵌入 |
| `quantization_precision` | str | "int8" | 量化精度 |
| `embedding_cache_size` | int | 1000 | 嵌入缓存大小 |
| `embedding_batch_size` | int | 32 | 批处理大小 |

#### 通用设置

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `sandbox_enabled` | bool | True | 启用沙盒 |
| `log_level` | str | "INFO" | 日志级别 |

## 日志配置

### 日志位置

日志使用Python标准logging模块，日志名称遵循以下模式：

| 模块 | Logger名称 | 说明 |
|------|-----------|------|
| health | `__name__` | 健康检查日志 |
| controller | `__name__` | 控制器日志 |
| outer_loop | `__name__` | 外层循环日志 |
| llm_provider | `__name__` | LLM提供者日志 |

### 日志级别配置

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### 特殊日志配置

```python
# 抑制第三方库日志
logging.getLogger("ppocr").setLevel(logging.ERROR)
logging.getLogger("paddle").setLevel(logging.ERROR)
```

## 常见错误

### 核心异常类

| 异常类 | 模块 | 说明 |
|--------|------|------|
| `PromeException` | core.exceptions | PROME基础异常 |
| `MemoryException` | core.exceptions | 内存操作异常 |
| `SkillException` | core.exceptions | 技能操作异常 |
| `SandboxException` | core.exceptions | 沙盒操作异常 |
| `LLMException` | core.exceptions | LLM操作异常 |
| `AsyncTaskException` | core.exceptions | 异步任务异常 |
| `TaskTimeoutException` | core.exceptions | 任务超时异常 |
| `TaskDependencyException` | core.exceptions | 任务依赖异常 |
| `ResourcePoolException` | core.exceptions | 资源池异常 |
| `TaskQueueFullException` | core.exceptions | 任务队列满异常 |
| `TaskCancelledException` | core.exceptions | 任务取消异常 |

### 世界状态异常

| 异常类 | 说明 |
|--------|------|
| `WorldStateError` | 世界状态基础异常 |
| `StateNotFoundError` | 状态未找到 |
| `EdgeNotFoundError` | 边未找到 |
| `InvalidStateIDError` | 无效状态ID |
| `DatabaseError` | 数据库错误 |
| `ConcurrentWriteError` | 并发写入错误 |

### 大脑异常

| 异常类 | 说明 |
|--------|------|
| `BrainError` | 大脑基础异常 |
| `InferenceLeakError` | 推理泄露错误（检测到推测性词汇） |
| `NoPlanError` | 无有效计划错误 |
| `ActionValidationError` | 动作验证错误 |
| `ExecutionTimeoutError` | 执行超时错误 |
| `LLMTimeoutError` | LLM超时错误 |

### 错误处理示例

```python
from prome.world_state.exceptions import StateNotFoundError, DatabaseError
from prome.brains.exceptions import NoPlanError, InferenceLeakError

try:
    state = await store.get_state(state_id)
except StateNotFoundError as e:
    logging.warning(f"State not found: {e.state_id}")
except DatabaseError as e:
    logging.error(f"Database error: {e}")

try:
    edge = await planner.select(graph, state_id)
except NoPlanError:
    logging.warning("No valid plan found, waiting...")
```

## 迁移命令

### 数据库初始化

```bash
python scripts/db_init.py
```

### 迁移UUID到Simhash

```bash
python migrate_uuid_to_simhash.py
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_world_state/

# 运行带覆盖率
pytest --cov=src/prome
```

### 性能基准测试

```bash
# OPT-006 基准测试
python scripts/opt-006-benchmark.py

# OPT-007 分布式缓存测试
python scripts/opt-007-benchmark.py

# OPT-008 量化嵌入测试
python scripts/opt-008-benchmark.py
```

## 启动和停止

### 启动Agent

```python
import asyncio
from prome.meta.controller import MetaController, MetaConfig

async def main():
    cfg = MetaConfig(
        db_path="data/world_state.db",
        chroma_path="data/chroma_db",
        env=["default"],
        max_loop_hz=10.0
    )
    ctrl = MetaController(cfg)
    await ctrl.start()
    
    # 保持运行
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        await ctrl.stop()

asyncio.run(main())
```

### 优雅停止

```python
await ctrl.stop()  # 会自动处理：
# 1. 设置shutdown事件
# 2. 等待当前任务完成（最多5秒）
# 3. 取消未完成任务
# 4. 关闭数据库连接
# 5. 更新状态机为STOPPED
```

## 监控指标

### 关键指标

| 指标 | 说明 | 阈值 |
|------|------|------|
| 感知延迟 | 从截图到状态ID生成 | P50 < 50ms |
| 状态查询 | SQLite查询时间 | < 10ms |
| 循环频率 | 主循环执行频率 | max_loop_hz |
| LLM延迟 | LLM调用时间 | < llm_timeout |

### 性能监控

```python
from prome.core.performance_monitor import PerformanceMonitor

monitor = PerformanceMonitor()
monitor.record_latency("perception", latency_ms)
stats = monitor.get_stats("perception")
# {'p50': 45.2, 'p95': 78.3, 'p99': 120.5}
```

## 故障排除

### 常见问题

1. **感知管道初始化失败**
   - 检查YOLO模型文件是否存在 (`yolov8n.pt`)
   - 检查PaddleOCR安装
   - 系统会自动降级到FallbackProcessor

2. **数据库连接失败**
   - 检查db_path路径是否可写
   - 检查SQLite是否支持WAL模式

3. **LLM调用超时**
   - 检查网络连接
   - 增加llm_timeout配置
   - 检查API密钥是否有效

4. **内存不足**
   - 减小cache_l1_size
   - 减小embedding_cache_size
   - 减小db_pool_max_connections
