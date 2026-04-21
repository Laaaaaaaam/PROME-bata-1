# 沙盒环境技术文档

## 功能概述

沙盒环境是 PROME 的核心基础模块之一，提供安全的模拟环境用于验证假设、测试技能和训练强化学习模型。它模拟了真实世界的物理规律和任务场景，支持高频试错和策略优化。

### 核心特性

- **多任务支持**：支持 5 种任务类型
- **物理模拟**：与真实世界物理规律一致
- **状态管理**：完整的状态转换机制
- **奖励计算**：智能奖励函数设计
- **可视化**：支持环境可视化渲染
- **安全隔离**：沙盒与真实环境隔离

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    沙盒环境架构                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌─────────────────────────────────────────────────────┐   │
│   │           Simulation Environment (模拟环境)          │   │
│   └─────────────────────────────────────────────────────┘   │
│                            │                                │
│         ┌──────────────────┼──────────────────┐            │
│         │                  │                  │             │
│         ▼                  ▼                  ▼             │
│   ┌──────────┐      ┌──────────┐      ┌──────────┐        │
│   │Environment│      │Simulator │      │Physics   │        │
│   │ Manager  │      │ Engine   │      │ Engine   │        │
│   │          │      │          │      │          │        │
│   │ 环境管理  │      │ 模拟引擎  │      │ 物理引擎  │        │
│   └──────────┘      └──────────┘      └──────────┘        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 核心组件

### 1. Simulation Environment

**文件路径**: `src/prome/sandbox/environment.py`

**功能描述**: 模拟器环境，支持多种任务类型的状态转换和奖励计算。

### 2. Simulator Engine

**文件路径**: `src/prome/sandbox/simulator.py`

**功能描述**: 沙盒模拟器，管理模拟环境的生命周期。

### 3. Physics Engine

**文件路径**: `src/prome/sandbox/physics_engine.py`

**功能描述**: 物理引擎，模拟真实世界的物理规律。

---

## 接口说明

### SimulationEnvironment 类

```python
class SimulationEnvironment:
    """
    模拟器环境
    
    支持多种任务类型的状态转换和奖励计算
    """
    
    def __init__(
        self,
        task_type: TaskType,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化模拟环境
        
        Args:
            task_type: 任务类型
            config: 环境配置
        """
        pass
    
    def reset(self) -> State:
        """
        重置环境
        
        Returns:
            初始状态
        """
        pass
    
    def step(self, action: Action) -> Tuple[State, float, bool, Dict]:
        """
        执行动作
        
        Args:
            action: 动作对象
            
        Returns:
            元组，包含：
            - 新状态
            - 奖励值
            - 是否结束
            - 额外信息
        """
        pass
    
    def get_available_actions(self) -> List[str]:
        """
        获取可用动作列表
        
        Returns:
            动作名称列表
        """
        pass
    
    def render(self) -> None:
        """渲染环境（可视化）"""
        pass
    
    def close(self) -> None:
        """关闭环境"""
        pass
    
    def get_state(self) -> State:
        """
        获取当前状态
        
        Returns:
            当前状态对象
        """
        pass
    
    def set_state(self, state: State) -> None:
        """
        设置状态
        
        Args:
            state: 状态对象
        """
        pass
```

### TaskType 枚举

```python
class TaskType(Enum):
    """任务类型枚举"""
    
    SORTING = "sorting"                    # 排序任务
    NAVIGATION = "navigation"              # 导航任务
    ASSEMBLY = "assembly"                  # 组装任务
    DATA_PROCESSING = "data_processing"    # 数据处理
    OBJECT_MANIPULATION = "object_manipulation"  # 物体操作
```

### Simulator 类

```python
class Simulator:
    """
    沙盒模拟器
    
    管理模拟环境的生命周期
    """
    
    def __init__(
        self,
        task_type: TaskType,
        max_episodes: int = 1000,
        max_steps_per_episode: int = 100
    ):
        """
        初始化模拟器
        
        Args:
            task_type: 任务类型
            max_episodes: 最大回合数
            max_steps_per_episode: 每回合最大步数
        """
        pass
    
    def run_episode(
        self,
        agent: Any,
        episode_num: int
    ) -> EpisodeResult:
        """
        运行一个回合
        
        Args:
            agent: 智能体
            episode_num: 回合编号
            
        Returns:
            回合结果
        """
        pass
    
    def train(
        self,
        agent: Any,
        num_episodes: int
    ) -> TrainingResult:
        """
        训练智能体
        
        Args:
            agent: 智能体
            num_episodes: 训练回合数
            
        Returns:
            训练结果
        """
        pass
    
    def evaluate(
        self,
        agent: Any,
        num_episodes: int = 10
    ) -> EvaluationResult:
        """
        评估智能体
        
        Args:
            agent: 智能体
            num_episodes: 评估回合数
            
        Returns:
            评估结果
        """
        pass
```

---

## 参数定义

### State 数据结构

```python
class State(BaseModel):
    """系统状态数据结构"""
    
    state_id: UUID                    # 状态唯一标识
    timestamp: datetime               # 时间戳
    features: Dict[str, Any]          # 状态特征
    raw_context: str                  # 原始上下文描述
    metadata: Optional[Dict] = None   # 额外元数据
```

### Action 数据结构

```python
class Action(BaseModel):
    """动作数据结构"""
    
    action_id: UUID                   # 动作唯一标识
    skill_name: str                   # 技能名称
    parameters: Dict[str, Any]        # 动作参数
    expected_outcome: str             # 预期结果
    reasoning: Optional[str] = None   # 推理过程
```

### EpisodeResult 数据结构

```python
class EpisodeResult(BaseModel):
    """回合结果数据结构"""
    
    episode_num: int                  # 回合编号
    total_reward: float               # 总奖励
    steps: int                        # 步数
    success: bool                     # 是否成功
    actions: List[Action]             # 动作列表
    states: List[State]               # 状态列表
    rewards: List[float]              # 奖励列表
```

### 配置参数

| 参数名 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `max_episodes` | int | `1000` | 最大回合数 |
| `max_steps_per_episode` | int | `100` | 每回合最大步数 |
| `render_mode` | str | `None` | 渲染模式 |
| `random_seed` | int | `None` | 随机种子 |
| `time_scale` | float | `1.0` | 时间缩放因子 |

---

## 使用示例

### 示例 1：创建和使用环境

```python
from src.prome.sandbox.environment import SimulationEnvironment
from src.prome.core.schemas import Action
from src.prome.core.enums import TaskType
from uuid import uuid4

# 创建环境
env = SimulationEnvironment(
    task_type=TaskType.SORTING,
    config={
        "num_objects": 5,
        "object_types": ["cube", "sphere", "cylinder"],
        "colors": ["red", "blue", "green"]
    }
)

# 重置环境
state = env.reset()
print(f"初始状态: {state.features}")

# 执行动作
action = Action(
    action_id=uuid4(),
    skill_name="mock_grab",
    parameters={"target": "红色立方体"}
)

new_state, reward, done, info = env.step(action)

print(f"奖励: {reward}")
print(f"是否结束: {done}")
print(f"信息: {info}")

# 关闭环境
env.close()
```

### 示例 2：运行完整回合

```python
from src.prome.sandbox.environment import SimulationEnvironment
from src.prome.core.enums import TaskType

# 创建环境
env = SimulationEnvironment(task_type=TaskType.NAVIGATION)

# 重置环境
state = env.reset()
total_reward = 0
steps = 0

# 运行回合
while True:
    # 选择动作（这里使用随机动作）
    available_actions = env.get_available_actions()
    import random
    action_name = random.choice(available_actions)
    
    # 执行动作
    action = Action(
        action_id=uuid4(),
        skill_name=action_name,
        parameters={}
    )
    
    state, reward, done, info = env.step(action)
    total_reward += reward
    steps += 1
    
    if done:
        break

print(f"回合结束！")
print(f"总奖励: {total_reward}")
print(f"步数: {steps}")
```

### 示例 3：使用模拟器训练

```python
from src.prome.sandbox.simulator import Simulator
from src.prome.rl.agent import RLAgent
from src.prome.core.enums import TaskType

# 创建模拟器
simulator = Simulator(
    task_type=TaskType.OBJECT_MANIPULATION,
    max_episodes=100,
    max_steps_per_episode=50
)

# 创建智能体
agent = RLAgent(
    action_space=simulator.env.get_available_actions(),
    learning_rate=0.001,
    gamma=0.99
)

# 训练
training_result = simulator.train(agent, num_episodes=100)

print(f"训练完成！")
print(f"平均奖励: {training_result.average_reward}")
print(f"成功率: {training_result.success_rate}")

# 评估
evaluation_result = simulator.evaluate(agent, num_episodes=10)

print(f"评估完成！")
print(f"平均奖励: {evaluation_result.average_reward}")
print(f"成功率: {evaluation_result.success_rate}")
```

### 示例 4：环境可视化

```python
from src.prome.sandbox.environment import SimulationEnvironment
from src.prome.core.enums import TaskType

# 创建环境并启用渲染
env = SimulationEnvironment(
    task_type=TaskType.ASSEMBLY,
    config={"render_mode": "human"}
)

# 重置环境
state = env.reset()

# 执行动作并渲染
for _ in range(10):
    action = select_action(state)
    state, reward, done, info = env.step(action)
    env.render()
    
    if done:
        break

env.close()
```

---

## 任务类型详解

### 1. SORTING（排序任务）

**目标**：将物体按指定规则排序

**状态特征**：
- 物体位置列表
- 物体类型列表
- 目标顺序

**奖励函数**：
- 正确排序：+1.0
- 部分正确：+0.1 * 正确数量
- 错误操作：-0.1

### 2. NAVIGATION（导航任务）

**目标**：从起点导航到终点

**状态特征**：
- 当前位置
- 目标位置
- 障碍物列表

**奖励函数**：
- 到达终点：+1.0
- 每步接近：+0.01
- 碰撞障碍：-0.5

### 3. ASSEMBLY（组装任务）

**目标**：将零件组装成目标结构

**状态特征**：
- 零件位置列表
- 零件类型列表
- 目标结构

**奖励函数**：
- 完成组装：+1.0
- 正确连接：+0.2
- 错误连接：-0.1

### 4. DATA_PROCESSING（数据处理）

**目标**：处理数据达到目标状态

**状态特征**：
- 当前数据状态
- 目标数据状态
- 可用操作列表

**奖励函数**：
- 达到目标：+1.0
- 数据改善：+0.1
- 数据恶化：-0.1

### 5. OBJECT_MANIPULATION（物体操作）

**目标**：操作物体达到目标状态

**状态特征**：
- 物体位置
- 物体状态
- 目标状态

**奖励函数**：
- 达到目标：+1.0
- 状态改善：+0.1
- 状态恶化：-0.1

---

## 奖励函数设计

### 奖励函数原则

1. **稀疏奖励**：主要奖励在任务完成时给予
2. **密集奖励**：提供中间过程的引导信号
3. **惩罚机制**：对错误行为施加惩罚
4. **奖励缩放**：确保奖励值在合理范围

### 奖励函数示例

```python
def calculate_reward(
    state: State,
    action: Action,
    next_state: State,
    done: bool,
    task_type: TaskType
) -> float:
    """
    计算奖励
    
    Args:
        state: 当前状态
        action: 执行的动作
        next_state: 新状态
        done: 是否结束
        task_type: 任务类型
        
    Returns:
        奖励值
    """
    reward = 0.0
    
    if task_type == TaskType.SORTING:
        if done and is_correctly_sorted(next_state):
            reward += 1.0
        else:
            reward += count_correct_positions(next_state) * 0.1
    
    elif task_type == TaskType.NAVIGATION:
        if done and reached_goal(next_state):
            reward += 1.0
        else:
            distance_improvement = calculate_distance_improvement(state, next_state)
            reward += distance_improvement * 0.01
    
    return reward
```

---

## 性能优化

### 环境池复用

```python
class EnvironmentPool:
    """环境池，支持环境复用"""
    
    def __init__(self, max_size: int = 10):
        self.pool = []
        self.max_size = max_size
    
    def acquire(self, task_type: TaskType) -> SimulationEnvironment:
        """获取环境"""
        pass
    
    def release(self, env: SimulationEnvironment) -> None:
        """释放环境"""
        pass
```

### 并行环境

```python
from multiprocessing import Pool

def run_parallel_episodes(num_workers: int = 4):
    """并行运行多个回合"""
    with Pool(num_workers) as pool:
        results = pool.map(run_episode, range(num_workers))
    return results
```

---

## 注意事项

### 1. 环境初始化

- 确保配置参数正确
- 检查资源是否充足
- 设置合理的随机种子

### 2. 状态管理

- 避免状态对象过大
- 定期清理历史状态
- 实施状态序列化

### 3. 奖励设计

- 确保奖励函数合理
- 避免奖励稀疏问题
- 平衡探索和利用

### 4. 性能监控

- 监控环境执行时间
- 监控内存使用
- 优化瓶颈操作

---

## 性能指标

| 指标 | 目标值 | 实际值 |
|------|--------|--------|
| 环境初始化时间 | <1秒 | <1秒 |
| 状态转换延迟 | <10ms | <10ms |
| 奖励计算延迟 | <5ms | <5ms |
| 渲染延迟 | <50ms | <50ms |

---

## 相关文档

- [架构概述](../architecture/overview.md) - 沙盒在架构中的位置
- [Outer Loop 模块](outer-loop.md) - 使用沙盒验证假设
- [强化学习模块](rl-module.md) - RL 训练详细说明
- [技能库](skill-library.md) - 技能测试
