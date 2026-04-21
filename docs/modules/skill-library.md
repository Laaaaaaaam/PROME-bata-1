# 技能库技术文档

## 功能概述

技能库是 PROME 的核心基础模块之一，负责技能的注册、执行、生成和评估。它提供了完整的技能生命周期管理，包括基础技能集、技能自我写入和技能评估器。

### 核心特性

- **基础技能集**：提供 5 个模拟动作函数
- **动态注册**：支持运行时注册新技能
- **技能生成**：自动生成新技能代码
- **安全检查**：多层安全机制确保代码安全
- **技能评估**：多维度评估技能质量
- **版本管理**：支持技能版本控制

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    技能库架构                                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ┌─────────────────────────────────────────────────────┐   │
│   │              Skill Registry (技能注册表)             │   │
│   └─────────────────────────────────────────────────────┘   │
│                            │                                │
│         ┌──────────────────┼──────────────────┐            │
│         │                  │                  │             │
│         ▼                  ▼                  ▼             │
│   ┌──────────┐      ┌──────────┐      ┌──────────┐        │
│   │Primitives│      │Self-Writer│      │Evaluator │        │
│   │          │      │          │      │          │        │
│   │ 基础技能  │      │ 技能生成  │      │ 技能评估  │        │
│   └──────────┘      └──────────┘      └──────────┘        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 核心组件

### 1. Skill Registry（技能注册表）

**文件路径**: `src/prome/skills/registry.py`

**功能描述**: 管理所有已注册的技能，提供技能查询和执行接口。

### 2. Primitives（基础技能集）

**文件路径**: `src/prome/skills/primitives/mock_actions.py`

**功能描述**: 提供 5 个模拟动作函数，用于测试和演示。

### 3. Self-Writer（技能自我写入）

**文件路径**: `src/prome/skills/self_writer.py`

**功能描述**: 自动生成新技能代码，进行安全检查，动态注册技能。

### 4. Skill Evaluator（技能评估器）

**文件路径**: `src/prome/skills/evaluator.py`

**功能描述**: 多维度评估技能质量，提供注册建议。

---

## 接口说明

### SkillRegistryImpl 类

```python
class SkillRegistryImpl:
    """
    技能注册表实现
    
    管理所有已注册的技能
    """
    
    def __init__(self):
        """初始化技能注册表"""
        self._skills: Dict[str, Skill] = {}
        self._initialize_primitives()
    
    def register_skill(
        self,
        skill_name: str,
        skill_func: Callable,
        schema: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        注册技能
        
        Args:
            skill_name: 技能名称
            skill_func: 技能函数
            schema: 技能 Schema
            
        Returns:
            是否成功
        """
        pass
    
    def unregister_skill(self, skill_name: str) -> bool:
        """
        注销技能
        
        Args:
            skill_name: 技能名称
            
        Returns:
            是否成功
        """
        pass
    
    def get_skill(self, skill_name: str) -> Optional[Skill]:
        """
        获取技能
        
        Args:
            skill_name: 技能名称
            
        Returns:
            技能对象
        """
        pass
    
    def execute(
        self,
        skill_name: str,
        **kwargs
    ) -> Any:
        """
        执行技能
        
        Args:
            skill_name: 技能名称
            **kwargs: 技能参数
            
        Returns:
            执行结果
        """
        pass
    
    def list_skills(self) -> List[str]:
        """
        列出所有技能
        
        Returns:
            技能名称列表
        """
        pass
    
    def get_skill_schema(self, skill_name: str) -> Optional[Dict[str, Any]]:
        """
        获取技能 Schema
        
        Args:
            skill_name: 技能名称
            
        Returns:
            Schema 字典
        """
        pass
```

### 基础技能 API

#### mock_grab（模拟抓取）

```python
def mock_grab(
    target: str,
    position: Optional[Dict[str, float]] = None,
    timeout: int = 30
) -> Dict[str, Any]:
    """
    模拟抓取功能
    
    Args:
        target: 目标物体名称
        position: 位置坐标 {"x": 0, "y": 0, "z": 0}
        timeout: 超时时间（秒）
        
    Returns:
        结果字典，包含：
        - success: 是否成功
        - message: 结果消息
        - target: 目标物体
        - position: 实际位置
    """
    pass
```

#### mock_analyze（模拟分析）

```python
def mock_analyze(
    data_type: str,
    content: str,
    analysis_depth: str = "standard"
) -> Dict[str, Any]:
    """
    模拟分析功能
    
    Args:
        data_type: 数据类型
        content: 分析内容
        analysis_depth: 分析深度（quick/standard/deep）
        
    Returns:
        结果字典，包含：
        - success: 是否成功
        - analysis: 分析结果
        - confidence: 置信度
    """
    pass
```

#### mock_store（模拟存储）

```python
def mock_store(
    data: str,
    storage_type: str = "database",
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    模拟存储功能
    
    Args:
        data: 待存储数据
        storage_type: 存储类型（database/file/cache）
        metadata: 元数据
        
    Returns:
        结果字典，包含：
        - success: 是否成功
        - storage_id: 存储 ID
        - timestamp: 时间戳
    """
    pass
```

#### mock_move（模拟移动）

```python
def mock_move(
    target: str,
    destination: Dict[str, float],
    speed: float = 1.0
) -> Dict[str, Any]:
    """
    模拟移动功能
    
    Args:
        target: 目标物体
        destination: 目标位置 {"x": 0, "y": 0, "z": 0}
        speed: 移动速度
        
    Returns:
        结果字典，包含：
        - success: 是否成功
        - message: 结果消息
        - duration: 移动时间
    """
    pass
```

#### mock_observe（模拟观察）

```python
def mock_observe(
    observation_type: str = "environment",
    focus: Optional[str] = None
) -> Dict[str, Any]:
    """
    模拟观察功能
    
    Args:
        observation_type: 观察类型（environment/object/status）
        focus: 关注焦点
        
    Returns:
        结果字典，包含：
        - success: 是否成功
        - observations: 观察结果列表
        - timestamp: 时间戳
    """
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
        pass
    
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

### Skill 数据结构

```python
class Skill(BaseModel):
    """技能数据结构"""
    
    skill_id: UUID                      # 技能唯一标识
    name: str                           # 技能名称
    description: str                    # 描述
    function: Callable                  # 技能函数
    schema: Dict[str, Any]              # Schema 定义
    version: str = "1.0.0"              # 版本号
    created_at: datetime                # 创建时间
    evaluation: Optional[EvaluationResult] = None
```

### SafetyCheckResult 数据结构

```python
class SafetyCheckResult(BaseModel):
    """安全检查结果"""
    
    passed: bool                        # 是否通过
    issues: List[str]                   # 问题列表
    warnings: List[str]                 # 警告列表
    risk_level: str                     # 风险级别
```

### 配置参数

| 参数名 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `max_code_length` | int | `5000` | 最大代码长度 |
| `execution_timeout` | int | `5` | 执行超时（秒） |
| `allowed_modules` | Set[str] | `{'math', 'random', 'time'}` | 允许导入的模块 |
| `success_threshold` | float | `0.7` | 成功阈值 |

---

## 使用示例

### 示例 1：使用基础技能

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
print(f"执行结果: {result['message']}")

# 执行分析技能
result = registry.execute(
    "mock_analyze",
    data_type="object",
    content="红色立方体",
    analysis_depth="deep"
)
print(f"分析置信度: {result['analysis']['confidence']}")

# 获取技能 Schema
schema = registry.get_skill_schema("mock_grab")
print(f"参数: {schema['parameters']}")
```

### 示例 2：注册自定义技能

```python
from src.prome.skills.registry import SkillRegistryImpl

# 初始化
registry = SkillRegistryImpl()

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
success = registry.register_skill("custom_skill", custom_skill, schema)
if success:
    print("技能注册成功！")
    
    # 执行技能
    result = registry.execute("custom_skill", param1="test", param2=20)
    print(f"执行结果: {result}")
```

### 示例 3：技能生成与注册

```python
from src.prome.skills.self_writer import SelfWriter
from src.prome.llm.provider import LLMProvider

# 初始化
llm_provider = LLMProvider()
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

# 定义测试用例
test_cases = [
    {"target": "红色立方体", "expected": "success"},
    {"target": "蓝色球体", "expected": "success"},
    {"target": "绿色圆柱", "expected": "success"}
]

# 评估技能
evaluation = evaluator.evaluate(
    skill=skill,
    test_cases=test_cases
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
]
```

---

## 性能指标

| 指标 | 目标值 | 实际值 |
|------|--------|--------|
| 技能注册延迟 | <100ms | <100ms |
| 技能执行延迟 | <1秒 | <1秒 |
| 安全检查延迟 | <100ms | <100ms |
| 技能评估延迟 | <1秒 | <1秒 |

---

## 注意事项

### 1. 技能命名规范

- 使用小写字母和下划线
- 避免使用保留关键字
- 名称应具有描述性

### 2. Schema 定义

- 必须包含所有参数说明
- 指定参数类型和默认值
- 提供返回值说明

### 3. 安全检查

- 始终启用多层安全检查
- 定期更新禁止模式列表
- 监控异常执行行为

### 4. 性能优化

- 缓存常用技能
- 批量执行技能
- 异步技能执行

---

## 相关文档

- [架构概述](../architecture/overview.md) - 技能库在架构中的位置
- [Outer Loop 模块](outer-loop.md) - 技能生成和验证
- [沙盒环境](sandbox.md) - 技能测试环境
