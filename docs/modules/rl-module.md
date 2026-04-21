# 强化学习模块技术文档

## 功能概述

强化学习模块是 PROME 的核心组件之一，负责在沙盒环境中进行高频试错和策略优化。它提供了多种动作选择策略、假设优先级学习和可视化工具，支持智能体的持续学习和进化。

### 核心特性

- **多种策略**：支持贪婪、ε-贪婪、UCB、汤普森采样等策略
- **假设学习**：基于历史表现学习假设优先级
- **环境集成**：与沙盒环境无缝集成
- **可视化工具**：训练过程和结果可视化
- **性能优化**：支持并行训练和经验回放

***

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    强化学习模块架构                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌─────────────────────────────────────────────────────┐   │
│   │              RL Agent (强化学习智能体)                │   │
│   └─────────────────────────────────────────────────────┘   │
│                            │                                │
│         ┌──────────────────┼──────────────────┐             │
│         │                  │                  │             │
│         ▼                  ▼                  ▼             │
│   ┌──────────┐      ┌──────────┐      ┌──────────┐          │
│   │ Action   │      │Hypothesis│      │Training  │          │
│   │Strategies│      │ Learner  │      │ Manager  │          │
│   │          │      │          │      │          │          │
│   │ 动作策略   │     │ 假设学习  │       │ 训练管理  │         │
│   └──────────┘      └──────────┘      └──────────┘          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

***

## 核心组件

### 1. Action Strategies（动作选择策略）

**文件路径**: `src/prome/rl/action_strategies.py`

**功能描述**: 提供多种动作选择策略，平衡探索和利用。

### 2. Hypothesis Learner（假设优先级学习）

**文件路径**: `src/prome/rl/hypothesis_learner.py`

**功能描述**: 基于历史表现学习假设优先级，优化假设选择。

### 3. RL Environment（强化学习环境）

**文件路径**: `src/prome/rl/environment.py`

**功能描述**: 封装沙盒环境，提供 RL 标准接口。

### 4. Visualization（可视化工具）

**文件路径**: `src/prome/rl/visualization.py`

**功能描述**: 提供训练过程和结果的可视化工具。

***

## 接口说明

### ActionStrategy 基类

```python
class ActionStrategy(ABC):
    """
    动作选择策略基类
    
    定义动作选择接口
    """
    
    @abstractmethod
    def select_action(
        self,
        state: State,
        available_actions: List[str],
        q_values: Optional[Dict[str, float]] = None
    ) -> str:
        """
        选择动作
        
        Args:
            state: 当前状态
            available_actions: 可用动作列表
            q_values: Q 值字典（可选）
            
        Returns:
            选择的动作名称
        """
        pass
    
    @abstractmethod
    def update(self, action: str, reward: float) -> None:
        """
        更新策略
        
        Args:
            action: 执行的动作
            reward: 获得的奖励
        """
        pass
```

### GreedyStrategy 类

```python
class GreedyStrategy(ActionStrategy):
    """
    贪婪策略
    
    始终选择当前最优动作
    """
    
    def select_action(
        self,
        state: State,
        available_actions: List[str],
        q_values: Optional[Dict[str, float]] = None
    ) -> str:
        """
        选择最优动作
        
        Args:
            state: 当前状态
            available_actions: 可用动作列表
            q_values: Q 值字典
            
        Returns:
            Q 值最高的动作
        """
        if q_values is None:
            return random.choice(available_actions)
        
        return max(available_actions, key=lambda a: q_values.get(a, 0))
```

### EpsilonGreedyStrategy 类

```python
class EpsilonGreedyStrategy(ActionStrategy):
    """
    ε-贪婪策略
    
    以 ε 概率随机探索，以 1-ε 概率利用
    """
    
    def __init__(
        self,
        epsilon: float = 0.1,
        epsilon_decay: float = 0.995,
        epsilon_min: float = 0.01
    ):
        """
        初始化 ε-贪婪策略
        
        Args:
            epsilon: 初始探索率
            epsilon_decay: 探索率衰减
            epsilon_min: 最小探索率
        """
        pass
    
    def select_action(
        self,
        state: State,
        available_actions: List[str],
        q_values: Optional[Dict[str, float]] = None
    ) -> str:
        """
        选择动作
        
        Args:
            state: 当前状态
            available_actions: 可用动作列表
            q_values: Q 值字典
            
        Returns:
            选择的动作
        """
        if random.random() < self.epsilon:
            return random.choice(available_actions)
        else:
            return self._greedy_select(available_actions, q_values)
```

### UCBStrategy 类

```python
class UCBStrategy(ActionStrategy):
    """
    UCB（Upper Confidence Bound）策略
    
    基于置信区间上界选择动作
    """
    
    def __init__(self, c: float = 2.0):
        """
        初始化 UCB 策略
        
        Args:
            c: 探索参数
        """
        pass
    
    def select_action(
        self,
        state: State,
        available_actions: List[str],
        q_values: Optional[Dict[str, float]] = None
    ) -> str:
        """
        选择动作
        
        Args:
            state: 当前状态
            available_actions: 可用动作列表
            q_values: Q 值字典
            
        Returns:
            UCB 值最高的动作
        """
        pass
```

### ThompsonSamplingStrategy 类

```python
class ThompsonSamplingStrategy(ActionStrategy):
    """
    汤普森采样策略
    
    基于贝叶斯推断的动作选择
    """
    
    def __init__(self, alpha: float = 1.0, beta: float = 1.0):
        """
        初始化汤普森采样
        
        Args:
            alpha: Beta 分布的 α 参数
            beta: Beta 分布的 β 参数
        """
        pass
    
    def select_action(
        self,
        state: State,
        available_actions: List[str],
        q_values: Optional[Dict[str, float]] = None
    ) -> str:
        """
        选择动作
        
        Args:
            state: 当前状态
            available_actions: 可用动作列表
            q_values: Q 值字典
            
        Returns:
            采样的动作
        """
        pass
```

### HypothesisLearner 类

```python
class HypothesisLearner:
    """
    假设优先级学习器
    
    基于历史表现学习假设优先级
    """
    
    def __init__(
        self,
        learning_rate: float = 0.1,
        discount_factor: float = 0.95
    ):
        """
        初始化假设学习器
        
        Args:
            learning_rate: 学习率
            discount_factor: 折扣因子
        """
        pass
    
    def update_priority(
        self,
        hypothesis: Hypothesis,
        success: bool,
        reward: float
    ) -> None:
        """
        更新假设优先级
        
        Args:
            hypothesis: 假设对象
            success: 是否成功
            reward: 奖励值
        """
        pass
    
    def get_top_hypotheses(
        self,
        hypotheses: List[Hypothesis],
        top_k: int = 5
    ) -> List[Hypothesis]:
        """
        获取优先级最高的假设
        
        Args:
            hypotheses: 假设列表
            top_k: 返回数量
            
        Returns:
            排序后的假设列表
        """
        pass
    
    def learn_from_history(
        self,
        history: List[Dict[str, Any]]
    ) -> None:
        """
        从历史数据学习
        
        Args:
            history: 历史记录列表
        """
        pass
```

### RLAgent 类

```python
class RLAgent:
    """
    强化学习智能体
    
    集成策略选择和环境交互
    """
    
    def __init__(
        self,
        action_space: List[str],
        strategy: ActionStrategy,
        learning_rate: float = 0.001,
        gamma: float = 0.99
    ):
        """
        初始化智能体
        
        Args:
            action_space: 动作空间
            strategy: 动作选择策略
            learning_rate: 学习率
            gamma: 折扣因子
        """
        pass
    
    def select_action(self, state: State) -> str:
        """
        选择动作
        
        Args:
            state: 当前状态
            
        Returns:
            选择的动作
        """
        pass
    
    def update(
        self,
        state: State,
        action: str,
        reward: float,
        next_state: State,
        done: bool
    ) -> None:
        """
        更新 Q 值
        
        Args:
            state: 当前状态
            action: 执行的动作
            reward: 获得的奖励
            next_state: 新状态
            done: 是否结束
        """
        pass
    
    def train(
        self,
        env: SimulationEnvironment,
        num_episodes: int
    ) -> TrainingResult:
        """
        训练智能体
        
        Args:
            env: 模拟环境
            num_episodes: 训练回合数
            
        Returns:
            训练结果
        """
        pass
```

***

## 参数定义

### 策略参数

| 策略        | 参数              | 默认值     | 说明        |
| --------- | --------------- | ------- | --------- |
| **ε-贪婪**  | `epsilon`       | `0.1`   | 探索率       |
| **ε-贪婪**  | `epsilon_decay` | `0.995` | 探索率衰减     |
| **ε-贪婪**  | `epsilon_min`   | `0.01`  | 最小探索率     |
| **UCB**   | `c`             | `2.0`   | 探索参数      |
| **汤普森采样** | `alpha`         | `1.0`   | Beta 分布 α |
| **汤普森采样** | `beta`          | `1.0`   | Beta 分布 β |

### 训练参数

| 参数                   | 类型    | 默认值     | 说明        |
| -------------------- | ----- | ------- | --------- |
| `learning_rate`      | float | `0.001` | 学习率       |
| `gamma`              | float | `0.99`  | 折扣因子      |
| `batch_size`         | int   | `32`    | 批量大小      |
| `buffer_size`        | int   | `10000` | 经验回放缓冲区大小 |
| `target_update_freq` | int   | `100`   | 目标网络更新频率  |

***

## 使用示例

### 示例 1：使用不同策略

```python
from src.prome.rl.action_strategies import (
    GreedyStrategy,
    EpsilonGreedyStrategy,
    UCBStrategy,
    ThompsonSamplingStrategy
)
from src.prome.core.schemas import State

# 创建状态
state = State(
    state_id=uuid4(),
    timestamp=datetime.utcnow(),
    features={"position": [0, 0]},
    raw_context="测试状态"
)

available_actions = ["grab", "move", "analyze"]

# 贪婪策略
greedy = GreedyStrategy()
action = greedy.select_action(state, available_actions, q_values)
print(f"贪婪策略选择: {action}")

# ε-贪婪策略
epsilon_greedy = EpsilonGreedyStrategy(epsilon=0.2)
action = epsilon_greedy.select_action(state, available_actions, q_values)
print(f"ε-贪婪策略选择: {action}")

# UCB 策略
ucb = UCBStrategy(c=2.0)
action = ucb.select_action(state, available_actions, q_values)
print(f"UCB 策略选择: {action}")

# 汤普森采样
thompson = ThompsonSamplingStrategy()
action = thompson.select_action(state, available_actions, q_values)
print(f"汤普森采样选择: {action}")
```

### 示例 2：训练智能体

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
print(f"最终探索率: {strategy.epsilon:.4f}")
```

### 示例 3：假设优先级学习

```python
from src.prome.rl.hypothesis_learner import HypothesisLearner
from src.prome.core.schemas import Hypothesis

# 创建学习器
learner = HypothesisLearner(
    learning_rate=0.1,
    discount_factor=0.95
)

# 创建假设列表
hypotheses = [
    Hypothesis(
        hypothesis_id=uuid4(),
        problem_description="问题1",
        proposed_solution="方案1",
        priority=0.5
    ),
    Hypothesis(
        hypothesis_id=uuid4(),
        problem_description="问题2",
        proposed_solution="方案2",
        priority=0.5
    )
]

# 更新优先级
learner.update_priority(hypotheses[0], success=True, reward=1.0)
learner.update_priority(hypotheses[1], success=False, reward=0.0)

# 获取优先级最高的假设
top_hypotheses = learner.get_top_hypotheses(hypotheses, top_k=1)
print(f"最高优先级假设: {top_hypotheses[0].problem_description}")
print(f"优先级: {top_hypotheses[0].priority:.2f}")
```

### 示例 4：可视化训练过程

```python
from src.prome.rl.visualization import RLVisualizer

# 创建可视化工具
visualizer = RLVisualizer()

# 绘制训练曲线
visualizer.plot_training_curve(
    rewards=training_result.episode_rewards,
    title="训练奖励曲线",
    save_path="results/training_curve.png"
)

# 绘制策略分布
visualizer.plot_action_distribution(
    action_counts=training_result.action_counts,
    title="动作分布",
    save_path="results/action_distribution.png"
)

# 绘制学习进度
visualizer.plot_learning_progress(
    metrics={
        "reward": training_result.episode_rewards,
        "success_rate": training_result.success_rates,
        "epsilon": training_result.epsilons
    },
    title="学习进度",
    save_path="results/learning_progress.png"
)
```

***

## 策略对比

### 策略特性对比

| 策略        | 探索能力 | 利用能力 | 适用场景   |
| --------- | ---- | ---- | ------ |
| **贪婪**    | 低    | 高    | 已知最优策略 |
| **ε-贪婪**  | 中    | 中    | 通用场景   |
| **UCB**   | 高    | 中    | 不确定性高  |
| **汤普森采样** | 高    | 高    | 贝叶斯优化  |

### 策略选择建议

```
┌─────────────────────────────────────────────────────────────┐
│                    策略选择决策树                            │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   是否已知最优策略？                                        │
│   ├── 是 → 贪婪策略                                        │
│   └── 否                                                   │
│       ├── 是否需要快速收敛？                                │
│       │   ├── 是 → ε-贪婪策略（小 ε）                      │
│       │   └── 否                                           │
│       │       ├── 是否有不确定性？                          │
│       │       │   ├── 是 → UCB 策略                        │
│       │       │   └── 否 → 汤普森采样                      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

***

## 性能优化

### 经验回放

```python
class ExperienceReplay:
    """经验回放缓冲区"""
    
    def __init__(self, buffer_size: int = 10000):
        self.buffer = deque(maxlen=buffer_size)
    
    def add(self, experience: Tuple) -> None:
        """添加经验"""
        self.buffer.append(experience)
    
    def sample(self, batch_size: int) -> List[Tuple]:
        """采样经验"""
        return random.sample(self.buffer, batch_size)
```

### 并行训练

```python
from multiprocessing import Pool

def parallel_train(num_workers: int = 4):
    """并行训练多个智能体"""
    with Pool(num_workers) as pool:
        results = pool.map(train_agent, range(num_workers))
    return results
```

***

## 注意事项

### 1. 探索与利用平衡

- 合理设置探索率
- 使用探索率衰减策略
- 监控探索效率

### 2. 奖励函数设计

- 确保奖励函数合理
- 避免奖励稀疏问题
- 平衡短期和长期奖励

### 3. 超参数调优

- 使用网格搜索或贝叶斯优化
- 监控训练过程
- 避免过拟合

### 4. 性能监控

- 监控训练收敛速度
- 监控策略稳定性
- 监控资源使用

***

## 性能指标

| 指标     | 目标值   | 实际值     |
| ------ | ----- | ------- |
| 训练收敛时间 | <10分钟 | 5-10分钟  |
| 平均奖励   | >0.8  | 0.7-0.9 |
| 成功率    | >80%  | 75-90%  |
| 策略稳定性  | 高     | 高       |

***

## 相关文档

- [架构概述](../architecture/overview.md) - RL 模块在架构中的位置
- [Outer Loop 模块](outer-loop.md) - RL 在 Outer Loop 中的应用
- [沙盒环境](sandbox.md) - RL 训练环境
- [实验报告](../experiments/rl-experiments.md) - RL 实验结果

