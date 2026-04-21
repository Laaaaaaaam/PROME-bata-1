# Outer Loop 模块技术文档

## 功能概述

Outer Loop（外环）是 PROME 系统的进化层，负责验证创新想法，生成新技能，实现系统扩容。它模拟了人类的创新和进化过程，实现小时/天级的智能跃迁。

### 核心特性

- **沙盒验证**：在虚拟环境中验证假设和想法
- **强化学习**：使用 RL 算法优化策略
- **技能生成**：自动生成新技能代码
- **安全检查**：多层安全机制确保代码安全
- **技能评估**：多维度评估新技能质量
- **动态注册**：自动注册验证通过的技能

---

## 核心组件

### 1. Outer Loop

**文件路径**: `src/prome/loops/outer.py`

**功能描述**: Outer Loop 主模块，负责协调沙盒验证、技能生成和注册流程。

### 2. Simulation Environment

**文件路径**: `src/prome/sandbox/environment.py`

**功能描述**: 模拟器环境，支持多种任务类型的状态转换和奖励计算。

### 3. Self-Writer

**文件路径**: `src/prome/skills/self_writer.py`

**功能描述**: 技能自我写入模块，负责代码生成、安全检查和动态注册。

### 4. Skill Evaluator

**文件路径**: `src/prome/skills/evaluator.py`

**功能描述**: 技能评估器，多维度评估技能质量并提供注册建议。

### 5. RL Module

**文件路径**: `src/prome/rl/`

**功能描述**: 强化学习模块，提供多种动作选择策略和假设优先级学习。

---

## 接口说明

### OuterLoop 类

```python
class OuterLoop:
    """
    Outer Loop 实现
    
    负责验证假设、生成技能和系统进化
    """
    
    def __init__(
        self,
        sandbox: SimulationEnvironment,
        skill_registry: SkillRegistryImpl,
        llm_provider: LLMProvider,
        success_threshold: float = 0.7,
        max_sim_trials: int = 3
    ):
        """
        初始化 Outer Loop
        
        Args:
            sandbox: 模拟器环境
            skill_registry: 技能注册表
            llm_provider: LLM 提供商
            success_threshold: 成功阈值
            max_sim_trials: 最大模拟试验次数
        """
        pass
    
    def validate_hypotheses(
        self,
        hypotheses: List[Hypothesis]
    ) -> OuterLoopResult:
        """
        验证假设列表
        
        Args:
            hypotheses: 假设列表
            
        Returns:
            Outer Loop 结果
        """
        pass
    
    def validate_single_hypothesis(
        self,
        hypothesis: Hypothesis
    ) -> HypothesisValidationResult:
        """
        验证单个假设
        
        Args:
            hypothesis: 假设对象
            
        Returns:
            验证结果
        """
        pass
    
    def generate_skill_from_hypothesis(
        self,
        hypothesis: Hypothesis,
        validation_result: HypothesisValidationResult
    ) -> Optional[Skill]:
        """
        从假设生成技能
        
        Args:
            hypothesis: 假设对象
            validation_result: 验证结果
            
        Returns:
            生成的技能（如果成功）
        """
        pass
    
    def evaluate_and_register_skill(
        self,
        skill: Skill
    ) -> SkillRegistrationResult:
        """
        评估并注册技能
        
        Args:
            skill: 技能对象
            
        Returns:
            注册结果
        """
        pass
```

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
```

### SelfWriter 类

```python
class SelfWriter:
    """
    技能自我写入模块
    
    负责代码生成、安全检查和动态注册
    """
    
    def __init__(
        self,
        llm_provider: LLMProvider,
        allowed_modules: Optional[Set[str]] = None
    ):
        """
        初始化自我写入模块
        
        Args:
            llm_provider: LLM 提供商
            allowed_modules: 允许导入的模块列表
        """
        pass
    
    def generate_skill_code(
        self,
        hypothesis: Hypothesis,
        validation_result: HypothesisValidationResult
    ) -> str:
        """
        生成技能代码
        
        Args:
            hypothesis: 假设对象
            validation_result: 验证结果
            
        Returns:
            生成的代码字符串
        """
        pass
    
    def check_safety(self, code: str) -> SafetyCheckResult:
        """
        检查代码安全性
        
        Args:
            code: 代码字符串
            
        Returns:
            安全检查结果
        """
        pass
    
    def generate_schema(
        self,
        code: str,
        description: str
    ) -> Dict[str, Any]:
        """
        生成技能 Schema
        
        Args:
            code: 代码字符串
            description: 技能描述
            
        Returns:
            Schema 字典
        """
        pass
    
    def register_skill(
        self,
        skill_name: str,
        code: str,
        schema: Dict[str, Any]
    ) -> bool:
        """
        注册技能
        
        Args:
            skill_name: 技能名称
            code: 代码字符串
            schema: Schema 字典
            
        Returns:
            是否成功
        """
        pass
```

### SkillEvaluator 类

```python
class SkillEvaluator:
    """
    技能评估器
    
    多维度评估技能质量
    """
    
    def __init__(
        self,
        weights: Optional[Dict[str, float]] = None
    ):
        """
        初始化评估器
        
        Args:
            weights: 各维度权重
        """
        self.default_weights = {
            'success_rate': 0.3,
            'efficiency': 0.2,
            'safety': 0.3,
            'readability': 0.1,
            'reusability': 0.1
        }
    
    def evaluate(
        self,
        skill: Skill,
        test_cases: Optional[List[Dict]] = None
    ) -> EvaluationResult:
        """
        评估技能
        
        Args:
            skill: 技能对象
            test_cases: 测试用例列表
            
        Returns:
            评估结果
        """
        pass
    
    def determine_grade(self, score: float) -> str:
        """
        判定等级
        
        Args:
            score: 总分
            
        Returns:
            等级字符串
        """
        pass
    
    def get_registration_advice(
        self,
        evaluation: EvaluationResult
    ) -> str:
        """
        获取注册建议
        
        Args:
            evaluation: 评估结果
            
        Returns:
            建议字符串
        """
        pass
```

---

## 参数定义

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

### Skill 数据结构

```python
class Skill(BaseModel):
    """技能数据结构"""
    
    skill_id: UUID                      # 技能唯一标识
    name: str                           # 技能名称
    code: str                           # 代码字符串
    schema: Dict[str, Any]              # Schema 定义
    description: str                    # 描述
    created_at: datetime                # 创建时间
    evaluation: Optional[EvaluationResult] = None  # 评估结果
```

### EvaluationResult 数据结构

```python
class EvaluationResult(BaseModel):
    """评估结果数据结构"""
    
    skill_id: UUID                      # 技能 ID
    scores: Dict[str, float]            # 各维度分数
    total_score: float                  # 总分
    grade: str                          # 等级
    test_results: List[Dict]            # 测试结果
    issues: List[str]                   # 问题列表
    recommendations: List[str]          # 改进建议
```

### 配置参数

| 参数名 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `success_threshold` | float | `0.7` | 成功阈值 |
| `max_sim_trials` | int | `3` | 最大模拟试验次数 |
| `max_code_length` | int | `5000` | 最大代码长度 |
| `execution_timeout` | int | `5` | 执行超时（秒） |
| `allowed_modules` | Set[str] | `{'math', 'random', 'time'}` | 允许导入的模块 |

---

## 使用示例

### 示例 1：验证假设

```python
from src.prome.loops.outer import OuterLoop
from src.prome.sandbox.environment import SimulationEnvironment
from src.prome.skills.registry import SkillRegistryImpl
from src.prome.llm.provider import LLMProvider
from src.prome.core.schemas import Hypothesis
from uuid import uuid4
from datetime import datetime

# 初始化组件
sandbox = SimulationEnvironment(task_type=TaskType.OBJECT_MANIPULATION)
skill_registry = SkillRegistryImpl()
llm_provider = LLMProvider()

outer_loop = OuterLoop(
    sandbox=sandbox,
    skill_registry=skill_registry,
    llm_provider=llm_provider,
    success_threshold=0.7,
    max_sim_trials=3
)

# 创建假设
hypotheses = [
    Hypothesis(
        hypothesis_id=uuid4(),
        problem_description="抓取超时问题",
        proposed_solution="增加超时时间并优化抓取路径",
        priority=0.85,
        status="pending",
        created_at=datetime.utcnow()
    )
]

# 验证假设
result = outer_loop.validate_hypotheses(hypotheses)

print(f"验证的假设数: {result.validated_count}")
print(f"生成的技能数: {result.skills_generated}")
print(f"注册的技能数: {result.skills_registered}")
```

### 示例 2：使用模拟环境

```python
from src.prome.sandbox.environment import SimulationEnvironment
from src.prome.core.schemas import Action

# 创建环境
env = SimulationEnvironment(task_type=TaskType.SORTING)

# 重置环境
state = env.reset()
print(f"初始状态: {state.features}")

# 执行动作
action = Action(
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

### 示例 3：技能生成与注册

```python
from src.prome.skills.self_writer import SelfWriter

# 初始化自我写入模块
self_writer = SelfWriter(
    llm_provider=llm_provider,
    allowed_modules={'math', 'random', 'time', 'json'}
)

# 生成技能代码
code = self_writer.generate_skill_code(
    hypothesis=hypothesis,
    validation_result=validation_result
)

# 安全检查
safety_result = self_writer.check_safety(code)
if not safety_result.passed:
    print(f"安全问题: {safety_result.issues}")
else:
    # 生成 Schema
    schema = self_writer.generate_schema(code, "优化的抓取技能")
    
    # 注册技能
    success = self_writer.register_skill(
        skill_name="optimized_grab",
        code=code,
        schema=schema
    )
    
    if success:
        print("技能注册成功！")
```

### 示例 4：技能评估

```python
from src.prome.skills.evaluator import SkillEvaluator

# 初始化评估器
evaluator = SkillEvaluator(
    weights={
        'success_rate': 0.4,
        'efficiency': 0.3,
        'safety': 0.2,
        'readability': 0.05,
        'reusability': 0.05
    }
)

# 评估技能
evaluation = evaluator.evaluate(
    skill=skill,
    test_cases=[
        {"target": "红色立方体", "expected": "success"},
        {"target": "蓝色球体", "expected": "success"}
    ]
)

print(f"总分: {evaluation.total_score:.2f}")
print(f"等级: {evaluation.grade}")
print(f"建议: {evaluator.get_registration_advice(evaluation)}")

# 查看各维度分数
for dimension, score in evaluation.scores.items():
    print(f"{dimension}: {score:.2f}")
```

---

## 技能评估标准

### 评估维度

| 维度 | 权重 | 说明 | 评估方法 |
|------|------|------|----------|
| **success_rate** | 0.3 | 成功率 | 测试用例通过率 |
| **efficiency** | 0.2 | 效率 | 执行时间和资源消耗 |
| **safety** | 0.3 | 安全性 | 安全检查通过率 |
| **readability** | 0.1 | 可读性 | 代码质量评分 |
| **reusability** | 0.1 | 可复用性 | 通用性评分 |

### 等级判定

| 等级 | 分数范围 | 描述 | 注册建议 |
|------|----------|------|----------|
| **EXCELLENT** | 0.9-1.0 | 优秀 | 立即注册 |
| **GOOD** | 0.8-0.9 | 良好 | 建议注册 |
| **ACCEPTABLE** | 0.7-0.8 | 可接受 | 可注册 |
| **POOR** | 0.5-0.7 | 较差 | 不建议注册 |
| **FAILED** | <0.5 | 失败 | 拒绝注册 |

---

## 安全机制

### 多层安全检查

```
┌─────────────────────────────────────────────────────────────┐
│                    安全检查流程                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   Layer 1: AST 静态分析                                    │
│   └── 检查导入语句                                          │
│   └── 检查危险函数调用                                      │
│   └── 检查魔术方法                                          │
│                                                             │
│   Layer 2: 代码长度限制                                     │
│   └── 最大 5000 字符                                        │
│   └── 防止代码注入攻击                                      │
│                                                             │
│   Layer 3: 受限执行环境                                     │
│   └── 白名单模块                                            │
│   └── 受限 __builtins__                                     │
│   └── 超时控制                                              │
│                                                             │
│   Layer 4: 资源限制                                         │
│   └── CPU 时间限制                                          │
│   └── 内存使用限制                                          │
│   └── 文件系统隔离                                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 允许的模块

```python
ALLOWED_MODULES = {
    'math',        # 数学运算
    'random',      # 随机数
    'time',        # 时间
    'datetime',    # 日期时间
    'json',        # JSON 处理
    're',          # 正则表达式
    'collections'  # 集合类型
}
```

### 禁止的操作

```python
FORBIDDEN_PATTERNS = [
    r'__import__',           # 动态导入
    r'eval\s*\(',            # eval 函数
    r'exec\s*\(',            # exec 函数
    r'compile\s*\(',         # compile 函数
    r'open\s*\(',            # 文件操作
    r'os\.',                 # OS 模块
    r'sys\.',                # Sys 模块
    r'subprocess\.',         # 子进程
    r'import\s+os',          # 导入 OS
    r'from\s+os\s+import',   # 从 OS 导入
]
```

---

## 工作流程

### 完整 Outer Loop 流程

```
┌─────────────────────────────────────────────────────────────┐
│                    Outer Loop 执行流程                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   1. 接收假设                                               │
│   └── 从 Middle Loop 获取                                   │
│   └── 按优先级排序                                          │
│                                                             │
│   2. 沙盒环境搭建                                           │
│   └── 解析假设内容                                          │
│   └── 创建测试场景                                          │
│   └── 初始化模拟器                                          │
│                                                             │
│   3. 强化学习训练                                           │
│   └── 初始化 RL 智能体                                      │
│   └── 高频试错训练                                          │
│   └── 收集最优策略                                          │
│                                                             │
│   4. 技能生成                                               │
│   └── 调用 LLM 生成代码                                     │
│   └── 进行安全检查                                          │
│   └── 生成 Schema                                           │
│                                                             │
│   5. 技能评估                                               │
│   └── 多维度评估                                            │
│   └── 判定等级                                              │
│   └── 生成改进建议                                          │
│                                                             │
│   6. 技能注册                                               │
│   └── 检查注册阈值                                          │
│   └── 动态注册到技能库                                      │
│   └── 更新知识图谱                                          │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 性能指标

| 指标 | 目标值 | 实际值 |
|------|--------|--------|
| 沙盒初始化时间 | <1秒 | <1秒 |
| RL 训练时间 | <10分钟 | 5-10分钟 |
| 技能生成时间 | <5秒 | 2-5秒 |
| 安全检查时间 | <100ms | <100ms |
| 技能评估时间 | <1秒 | <1秒 |

---

## 注意事项

### 1. 沙盒环境配置

- 确保物理引擎正确安装
- 配置合理的资源限制
- 监控模拟器性能

### 2. RL 训练参数

- 合理设置探索率和衰减策略
- 监控训练收敛情况
- 避免过拟合

### 3. 安全检查

- 始终启用多层安全检查
- 定期更新禁止模式列表
- 监控异常执行行为

### 4. 技能注册

- 设置合理的注册阈值
- 定期清理低质量技能
- 维护技能版本管理

---

## 故障排除

### 问题 1：沙盒环境初始化失败

**解决方案**:
1. 检查物理引擎依赖
2. 验证环境配置参数
3. 查看日志获取详细错误

### 问题 2：RL 训练不收敛

**解决方案**:
1. 调整学习率和探索率
2. 增加训练回合数
3. 检查奖励函数设计

### 问题 3：技能安全检查失败

**解决方案**:
1. 检查代码中的禁止模式
2. 简化代码逻辑
3. 使用允许的模块替代

---

## 相关文档

- [三环系统详解](../architecture/three-loop-system.md) - Outer Loop 在三环中的位置
- [Middle Loop 模块](middle-loop.md) - 前置的分析层
- [沙盒环境](sandbox.md) - 模拟器详细说明
- [技能库](skill-library.md) - 技能管理详细说明
- [强化学习模块](rl-module.md) - RL 详细说明
