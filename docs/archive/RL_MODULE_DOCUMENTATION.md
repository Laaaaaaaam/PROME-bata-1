# 强化学习模块技术文档

## 一、模块概述

本模块实现了完整的强化学习系统，包含动作选择策略、假设优先级学习、标准测试环境和可视化分析工具。

### 架构图

```
┌─────────────────────────────────────────────────────────────────────┐
│                        强化学习模块架构                               │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────────┐    ┌──────────────────┐    ┌────────────────┐│
│  │  动作选择策略     │    │  假设优先级学习   │    │   环境接口     ││
│  │  - ε-greedy      │    │  - 假设空间表示   │    │  - 多臂赌博机  ││
│  │  - Softmax       │◄──►│  - 优先级排序     │◄──►│  - 网格世界    ││
│  │  - UCB           │    │  - 冲突解决       │    │  - 上下文赌博机││
│  │  - Thompson      │    │  - 更新验证       │    │  - 假设测试    ││
│  └──────────────────┘    └──────────────────┘    └────────────────┘│
│           │                      │                      │           │
│           └──────────────────────┼──────────────────────┘           │
│                                  ▼                                   │
│                    ┌──────────────────────────┐                     │
│                    │     RL智能体集成         │                     │
│                    │  - Agent配置管理         │                     │
│                    │  - 训练流程控制          │                     │
│                    │  - 实验对比框架          │                     │
│                    └──────────────────────────┘                     │
│                                  │                                   │
│                                  ▼                                   │
│                    ┌──────────────────────────┐                     │
│                    │     可视化分析工具       │                     │
│                    │  - 学习曲线绘制          │                     │
│                    │  - 策略对比展示          │                     │
│                    │  - 指标追踪统计          │                     │
│                    └──────────────────────────┘                     │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 二、动作选择策略模块

### 2.1 策略类型

| 策略 | 描述 | 关键参数 |
|------|------|----------|
| **ε-greedy** | 以ε概率随机探索，1-ε概率选择最优 | epsilon, epsilon_decay |
| **Softmax** | 根据Q值的Boltzmann分布选择动作 | temperature, temperature_decay |
| **UCB** | 上置信界策略，考虑不确定性 | c (探索系数) |
| **Thompson Sampling** | 贝叶斯推断的概率匹配策略 | prior_alpha, prior_beta |
| **Decaying ε-greedy** | ε随时间衰减的贪婪策略 | epsilon_start, epsilon_end, decay_steps |

### 2.2 使用示例

```python
from prome.rl.action_strategies import StrategyFactory, StrategyType

# 创建策略
strategy = StrategyFactory.create(
    StrategyType.EPSILON_GREEDY,
    num_actions=10,
    epsilon=0.1
)

# 选择动作
action = strategy.select_action()

# 更新Q值
strategy.update(action, reward)

# 获取性能指标
metrics = strategy.get_metrics()
print(f"累积奖励: {metrics.cumulative_reward}")
print(f"探索率: {metrics.exploration_rate}")
```

### 2.3 性能评估指标

- **累积奖励 (Cumulative Reward)**: 所有步骤奖励之和
- **探索率 (Exploration Rate)**: 随机动作的比例
- **平均奖励 (Average Reward)**: 每步平均奖励
- **收敛速度**: 达到稳定性能所需步数

---

## 三、假设优先级学习模块

### 3.1 假设空间表示

```python
from prome.rl.hypothesis_learner import HypothesisSpace, HypothesisFeature

hypothesis = HypothesisSpace(
    hypothesis_id=uuid4(),
    features={
        "feature_1": HypothesisFeature(feature_id="feature_1", value=0.5, weight=1.0),
        "feature_2": HypothesisFeature(feature_id="feature_2", value=0.3, weight=0.8),
    },
    problem_type="action_selection",
    solution_type="optimal_action"
)
```

### 3.2 优先级计算

优先级分数由以下组件构成：

```
Priority = Base_Score + Success_Rate_Bonus + Exploration_Bonus

其中:
- Base_Score = w · φ(h) + b  (权重向量与特征向量的点积)
- Success_Rate_Bonus = 0.5 × 历史成功率
- Exploration_Bonus = β / (N + 1)  (N为同类型假设数量)
```

### 3.3 冲突解决策略

| 策略 | 描述 | 适用场景 |
|------|------|----------|
| **highest_priority** | 保留优先级最高的假设 | 矛盾冲突 |
| **merge** | 合并冲突假设的特征 | 重叠冲突 |
| **random** | 随机选择一个假设 | 不兼容冲突 |

### 3.4 使用示例

```python
from prome.rl.hypothesis_learner import HypothesisPriorityLearner

learner = HypothesisPriorityLearner(
    feature_dim=10,
    learning_rate=0.01
)

# 注册假设
hypothesis_id = learner.register_hypothesis(hypothesis)

# 更新优先级
learner.update_priority(hypothesis_id, {
    "success": True,
    "reward": 0.8,
    "feedback": {"info": "验证成功"}
})

# 获取Top-K假设
top_hypotheses = learner.get_top_k_hypotheses(k=5)
```

---

## 四、环境接口

### 4.1 标准测试环境

#### 多臂赌博机 (Multi-Armed Bandit)

```python
from prome.rl.environment import MultiArmedBandit

env = MultiArmedBandit(
    num_arms=10,        # 臂数量
    reward_std=1.0,     # 奖励标准差
    stationary=True,    # 是否平稳
    drift_rate=0.0      # 漂移率（非平稳时）
)

state = env.reset()
result = env.step(action)  # action: 0-9
```

#### 网格世界 (GridWorld)

```python
from prome.rl.environment import GridWorld

env = GridWorld(
    width=5,
    height=5,
    start_pos=(0, 0),
    goal_pos=(4, 4),
    obstacles=[(2, 2), (3, 3)],
    stochastic=False
)

# 动作: 0=右, 1=下, 2=左, 3=上
```

#### 上下文赌博机 (Contextual Bandit)

```python
from prome.rl.environment import ContextualBandit

env = ContextualBandit(
    num_actions=5,
    context_dim=10
)

# 状态是上下文向量，动作选择依赖于当前上下文
```

---

## 五、集成使用

### 5.1 RL智能体

```python
from prome.rl.integration import RLAgent, AgentConfig
from prome.rl.environment import MultiArmedBandit

# 配置智能体
config = AgentConfig(
    strategy_type="epsilon_greedy",
    strategy_params={"epsilon": 0.1},
    use_hypothesis_learning=True,
    max_episodes=1000
)

# 创建智能体
env = MultiArmedBandit(num_arms=10)
agent = RLAgent(env, config)

# 训练
result = agent.train(num_episodes=500, verbose=True)

# 查看结果
print(f"收敛episode: {result.convergence_episode}")
print(f"总时间: {result.total_time:.2f}s")
```

### 5.2 实验对比框架

```python
from prome.rl.integration import ExperimentFramework

# 定义环境
environments = {
    "bandit": MultiArmedBandit(num_arms=10),
    "hypothesis_test": HypothesisTestEnvironment(num_hypotheses=10)
}

# 定义策略
strategies = [
    ("epsilon_greedy", {"epsilon": 0.1}),
    ("softmax", {"temperature": 1.0}),
    ("ucb", {"c": 2.0}),
]

# 运行对比
framework = ExperimentFramework(environments)
results = framework.run_comparison(
    strategies=strategies,
    num_episodes=500,
    num_runs=5
)

# 分析结果
analysis = framework.analyze_results(results)
```

---

## 六、可视化工具

### 6.1 学习曲线

```python
from prome.rl.visualization import Visualizer

rewards = [0.1, 0.2, 0.15, 0.3, 0.4, ...]  # episode奖励列表
print(Visualizer.plot_learning_curve(rewards, title="训练进度"))
```

### 6.2 策略对比

```python
comparison_data = {
    "ε-greedy": rewards_eg,
    "Softmax": rewards_sm,
    "UCB": rewards_ucb
}
print(Visualizer.plot_comparison(comparison_data))
```

### 6.3 指标追踪

```python
from prome.rl.visualization import MetricsTracker

tracker = MetricsTracker()
for episode in range(100):
    # ... 训练代码 ...
    tracker.record_episode(reward, length, exploration_rate)

# 导出CSV
tracker.export_to_csv("metrics.csv")

# 检查收敛
converged, episode = tracker.check_convergence()
```

---

## 七、API参考

### 7.1 动作选择策略

| 方法 | 描述 |
|------|------|
| `select_action(state)` | 选择下一个动作 |
| `update(action, reward)` | 更新策略参数 |
| `get_metrics()` | 获取性能指标 |
| `reset()` | 重置策略状态 |
| `get_parameters()` | 获取策略参数 |
| `set_parameters(params)` | 设置策略参数 |

### 7.2 假设学习器

| 方法 | 描述 |
|------|------|
| `register_hypothesis(hypothesis)` | 注册新假设 |
| `update_priority(hid, result)` | 更新假设优先级 |
| `rank_hypotheses()` | 排序所有假设 |
| `get_top_k_hypotheses(k)` | 获取Top-K假设 |
| `resolve_conflict(cid, strategy)` | 解决冲突 |
| `get_statistics()` | 获取统计信息 |

### 7.3 环境

| 方法 | 描述 |
|------|------|
| `reset()` | 重置环境 |
| `step(action)` | 执行动作 |
| `get_info()` | 获取环境信息 |
| `get_optimal_action(state)` | 获取最优动作 |

---

## 八、文件结构

```
src/prome/rl/
├── __init__.py           # 模块导出
├── action_strategies.py  # 动作选择策略
├── hypothesis_learner.py # 假设优先级学习
├── environment.py        # 强化学习环境
├── integration.py        # 集成模块
└── visualization.py      # 可视化工具

scripts/
└── test_rl_module.py     # 完整测试套件
```

---

*文档版本: 1.0*
*最后更新: 2026-04-10*
