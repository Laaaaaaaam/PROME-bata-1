# 操作手册

本文档提供 PROME 系统的完整操作指南，包括基本操作流程、常见功能使用方法和高级功能说明。

---

## 系统启动

### 启动核心系统

```bash
# 基本启动
python scripts/run_agent.py

# 指定配置文件
python scripts/run_agent.py --config custom.env

# 启用调试模式
python scripts/run_agent.py --debug
```

### 启动前端面板

```bash
# 启动前端
python scripts/run_frontend.py

# 指定端口
python scripts/run_frontend.py --port 8080

# 指定主机
python scripts/run_frontend.py --host 0.0.0.0
```

访问 `http://localhost:5000` 查看前端面板。

---

## 基本操作流程

### 1. 任务执行流程

```
┌─────────────────────────────────────────────────────────────┐
│                    任务执行流程                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   1. 定义任务目标                                           │
│   └── 明确任务类型和预期结果                                │
│                                                             │
│   2. 初始化系统状态                                         │
│   └── 创建初始状态对象                                      │
│   └── 设置环境参数                                          │
│                                                             │
│   3. 运行 Inner Loop                                        │
│   └── 感知环境                                              │
│   └── 推理决策                                              │
│   └── 执行动作                                              │
│                                                             │
│   4. 检查执行结果                                           │
│   └── 成功：记录经验                                        │
│   └── 失败：触发 Middle Loop                                │
│                                                             │
│   5. Middle Loop 分析（如需要）                             │
│   └── 分析失败原因                                          │
│   └── 生成改进假设                                          │
│                                                             │
│   6. Outer Loop 验证（如需要）                              │
│   └── 沙盒验证假设                                          │
│   └── 生成新技能                                            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 2. 使用 Python API

```python
from src.prome.loops.langchain_react_agent import ReactAgent
from src.prome.core.schemas import State
from datetime import datetime
from uuid import uuid4

# 初始化智能体
agent = ReactAgent("data/vector_db.json")

# 创建初始状态
initial_state = State(
    state_id=uuid4(),
    timestamp=datetime.utcnow(),
    features={"location": "实验室", "status": "待命"},
    raw_context="需要抓取红色物体"
)

# 运行任务
goal = "抓取红色立方体并分析其特征"
result = agent.run_inner_loop(initial_state, goal, max_iterations=5)

# 查看结果
print(f"执行结果: {result['message']}")
print(f"迭代次数: {result['iterations']}")
print(f"是否成功: {result['success']}")
```

---

## 常见功能使用

### 1. 使用基础技能

```python
from src.prome.skills.registry import SkillRegistryImpl

# 初始化技能注册表
registry = SkillRegistryImpl()

# 列出所有技能
skills = registry.list_skills()
print(f"可用技能: {skills}")

# 执行抓取技能
result = registry.execute(
    "mock_grab",
    target="红色立方体",
    position={"x": 1.0, "y": 2.0, "z": 3.0},
    timeout=60
)
print(f"执行结果: {result}")

# 执行分析技能
result = registry.execute(
    "mock_analyze",
    data_type="object",
    content="红色立方体",
    analysis_depth="deep"
)
print(f"分析结果: {result}")

# 执行存储技能
result = registry.execute(
    "mock_store",
    data="分析结果",
    storage_type="database"
)
print(f"存储ID: {result['storage_id']}")
```

### 2. 使用记忆系统

```python
from src.prome.memory.manager import MemoryManager

# 初始化记忆管理器
memory_manager = MemoryManager(
    context_ram_size=100,
    vector_db_path="data/vector_db.json"
)

# 存储经验
memory_manager.store_experience(
    log=execution_log,
    experience_type="success"
)

# 检索相关上下文
context = memory_manager.retrieve_relevant_context(
    query="如何抓取物体",
    top_k=5
)

print(f"相似经验: {len(context['similar_experiences'])}")
```

### 3. 使用向量数据库

```python
from src.prome.memory.json_vector_db import JSONVectorDB

# 初始化数据库
db = JSONVectorDB("data/my_vector_db.json")

# 存储数据
db.store(
    item_id="exp_001",
    content="成功抓取红色立方体",
    metadata={"type": "success", "skill": "grab"}
)

# 检索相似数据
results = db.retrieve_similar("抓取物体", top_k=3)
for result in results:
    print(f"内容: {result['content']}")
    print(f"相似度: {result['similarity']:.2%}")
```

### 4. 使用知识图谱

```python
from src.prome.memory.graph_db import KnowledgeGraph

# 初始化知识图谱
kg = KnowledgeGraph(
    uri="bolt://localhost:7687",
    username="neo4j",
    password="your_password"
)

# 添加节点
skill_node = kg.add_node(
    entity_type="SKILL",
    properties={
        "name": "optimized_grab",
        "description": "优化的抓取技能",
        "success_rate": 0.85
    }
)

# 查询
results = kg.query(
    "MATCH (s:SKILL) RETURN s.name, s.success_rate"
)
for result in results:
    print(f"技能: {result['s.name']}, 成功率: {result['s.success_rate']}")
```

---

## 高级功能

### 1. 自定义技能注册

```python
from src.prome.skills.registry import SkillRegistryImpl

# 定义自定义技能
def custom_skill(param1: str, param2: int = 10) -> Dict[str, Any]:
    """自定义技能实现"""
    return {
        "success": True,
        "message": f"处理 {param1} 和 {param2}",
        "result": f"{param1}_{param2}"
    }

# 定义 Schema
schema = {
    "name": "custom_skill",
    "description": "自定义技能示例",
    "parameters": {
        "param1": {
            "type": "string",
            "description": "第一个参数",
            "required": True
        },
        "param2": {
            "type": "integer",
            "description": "第二个参数",
            "default": 10
        }
    },
    "returns": {
        "type": "object",
        "description": "结果字典"
    }
}

# 注册技能
registry = SkillRegistryImpl()
success = registry.register_skill("custom_skill", custom_skill, schema)

if success:
    print("技能注册成功！")
    result = registry.execute("custom_skill", param1="test", param2=20)
    print(f"执行结果: {result}")
```

### 2. 强化学习训练

```python
from src.prome.rl.agent import RLAgent
from src.prome.rl.action_strategies import EpsilonGreedyStrategy
from src.prome.sandbox.environment import SimulationEnvironment
from src.prome.core.enums import TaskType

# 创建环境
env = SimulationEnvironment(task_type=TaskType.SORTING)

# 创建策略
strategy = EpsilonGreedyStrategy(
    epsilon=0.3,
    epsilon_decay=0.995,
    epsilon_min=0.01
)

# 创建智能体
agent = RLAgent(
    action_space=env.get_available_actions(),
    strategy=strategy,
    learning_rate=0.001,
    gamma=0.99
)

# 训练
training_result = agent.train(env, num_episodes=100)

print(f"训练完成！")
print(f"平均奖励: {training_result.average_reward:.2f}")
print(f"成功率: {training_result.success_rate:.2%}")
```

### 3. 批量处理

```python
from src.prome.llm.batch_processor import BatchProcessor

# 初始化批量处理器
processor = BatchProcessor(
    llm_provider=llm_provider,
    batch_size=10,
    max_workers=4
)

# 批量处理任务
tasks = [
    {"prompt": "任务1", "context": "上下文1"},
    {"prompt": "任务2", "context": "上下文2"},
    {"prompt": "任务3", "context": "上下文3"}
]

results = processor.process_batch(tasks)
for result in results:
    print(f"任务: {result['prompt']}")
    print(f"结果: {result['response']}")
```

### 4. 性能监控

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

---

## 前端面板使用

### 访问前端

1. 启动前端服务：`python scripts/run_frontend.py`
2. 打开浏览器访问：`http://localhost:5000`

### 主要功能

#### 1. 任务管理

- 创建新任务
- 查看任务列表
- 监控任务状态

#### 2. 技能管理

- 查看已注册技能
- 测试技能执行
- 查看技能评估结果

#### 3. 记忆查看

- 查看短期记忆
- 搜索向量数据库
- 浏览知识图谱

#### 4. 性能监控

- 实时性能指标
- 历史性能数据
- 资源使用情况

---

## 测试与验证

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_inner_loop.py

# 运行带覆盖率的测试
pytest --cov=src/prome

# 运行详细输出
pytest -v
```

### 性能基准测试

```bash
# 运行性能基准测试
python scripts/performance_benchmark.py

# 查看结果
cat results/benchmark_report.json
```

---

## 日志查看

### 查看实时日志

```bash
# 查看实时日志
tail -f logs/prome.log

# 过滤特定级别
tail -f logs/prome.log | grep ERROR

# 查看最近 100 行
tail -n 100 logs/prome.log
```

### 日志分析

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
```

---

## 数据备份与恢复

### 备份数据

```bash
# 备份向量数据库
cp -r data/vector_db.json backups/vector_db_$(date +%Y%m%d).json

# 备份 ChromaDB
cp -r data/chroma_db backups/chroma_db_$(date +%Y%m%d)

# 备份知识图谱（Neo4j）
# 使用 Neo4j 导出工具
```

### 恢复数据

```bash
# 恢复向量数据库
cp backups/vector_db_20260410.json data/vector_db.json

# 恢复 ChromaDB
cp -r backups/chroma_db_20260410 data/chroma_db
```

---

## 系统维护

### 清理缓存

```python
from src.prome.llm.cache import LLMCache

# 初始化缓存
cache = LLMCache()

# 清理过期缓存
cache.cleanup_expired()

# 清空所有缓存
cache.clear()
```

### 数据库维护

```bash
# 清理 ChromaDB
python -c "
from src.prome.memory.chroma_vector_db import ChromaVectorDB
db = ChromaVectorDB()
db.clear()
"

# 优化 Neo4j
# 使用 Neo4j 管理工具
```

---

## 相关文档

- [安装指南](installation.md) - 系统安装步骤
- [配置指南](configuration.md) - 配置参数说明
- [故障排除](troubleshooting.md) - 常见问题解答
