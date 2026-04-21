# 扩展指南

本文档提供 PROME 系统的扩展开发指南，包括如何添加新功能、新模块和新集成。

---

## 扩展概述

PROME 系统采用模块化设计，支持多种扩展方式：

1. **添加新技能**：扩展技能库
2. **添加新 LLM 提供商**：支持更多大语言模型
3. **添加新任务类型**：扩展沙盒环境
4. **添加新记忆存储**：扩展记忆系统
5. **添加新策略**：扩展强化学习模块

---

## 添加新技能

### 步骤 1：定义技能函数

```python
# src/prome/skills/primitives/custom_actions.py

from typing import Dict, Any

def custom_skill(
    param1: str,
    param2: int = 10,
    **kwargs
) -> Dict[str, Any]:
    """
    自定义技能实现
    
    Args:
        param1: 第一个参数
        param2: 第二个参数
        **kwargs: 其他参数
        
    Returns:
        结果字典
    """
    try:
        # 技能逻辑
        result = f"处理 {param1} 和 {param2}"
        
        return {
            "success": True,
            "message": "执行成功",
            "result": result
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"执行失败: {str(e)}",
            "error": str(e)
        }
```

### 步骤 2：定义技能 Schema

```python
skill_schema = {
    "name": "custom_skill",
    "description": "自定义技能描述",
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
        "description": "结果字典",
        "properties": {
            "success": {"type": "boolean"},
            "message": {"type": "string"},
            "result": {"type": "string"}
        }
    }
}
```

### 步骤 3：注册技能

```python
from src.prome.skills.registry import SkillRegistryImpl

# 初始化技能注册表
registry = SkillRegistryImpl()

# 注册技能
success = registry.register_skill(
    skill_name="custom_skill",
    skill_func=custom_skill,
    schema=skill_schema
)

if success:
    print("技能注册成功！")
```

### 步骤 4：测试技能

```python
# 执行技能
result = registry.execute(
    "custom_skill",
    param1="test",
    param2=20
)

print(f"执行结果: {result}")
```

---

## 添加新 LLM 提供商

### 步骤 1：创建提供商类

```python
# src/prome/llm/providers/custom_provider.py

from typing import Optional, Dict, Any
from src.prome.llm.provider_base import LLMProviderBase

class CustomLLMProvider(LLMProviderBase):
    """自定义 LLM 提供商"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "custom-model",
        **kwargs
    ):
        """
        初始化提供商
        
        Args:
            api_key: API 密钥
            model: 模型名称
            **kwargs: 其他参数
        """
        self.api_key = api_key
        self.model = model
        self.client = self._init_client()
    
    def _init_client(self):
        """初始化客户端"""
        # 初始化你的 LLM 客户端
        pass
    
    def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> str:
        """
        生成文本
        
        Args:
            prompt: 提示文本
            temperature: 温度参数
            max_tokens: 最大 token 数
            **kwargs: 其他参数
            
        Returns:
            生成的文本
        """
        try:
            # 调用 LLM API
            response = self.client.generate(
                prompt=prompt,
                model=self.model,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            return response.text
        except Exception as e:
            raise LLMException(f"LLM 调用失败: {str(e)}")
```

### 步骤 2：注册提供商

```python
# src/prome/llm/provider.py

def _get_provider(self):
    if "gpt" in self.model.lower():
        return self._init_openai()
    elif "glm" in self.model.lower():
        return self._init_zhiyuan()
    elif "custom" in self.model.lower():
        return self._init_custom()  # 添加自定义提供商
    else:
        raise LLMException(f"Unsupported model: {self.model}")

def _init_custom(self):
    from src.prome.llm.providers.custom_provider import CustomLLMProvider
    return CustomLLMProvider(
        api_key=self.api_key,
        model=self.model
    )
```

### 步骤 3：配置使用

```env
# .env
llm_api_key=your_custom_api_key
llm_model=custom-model
```

---

## 添加新任务类型

### 步骤 1：定义任务类型

```python
# src/prome/core/enums.py

class TaskType(Enum):
    """任务类型枚举"""
    
    SORTING = "sorting"
    NAVIGATION = "navigation"
    ASSEMBLY = "assembly"
    DATA_PROCESSING = "data_processing"
    OBJECT_MANIPULATION = "object_manipulation"
    CUSTOM = "custom"  # 添加自定义任务类型
```

### 步骤 2：实现任务环境

```python
# src/prome/sandbox/environments/custom_environment.py

from src.prome.sandbox.environment import SimulationEnvironment

class CustomEnvironment(SimulationEnvironment):
    """自定义任务环境"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(TaskType.CUSTOM, config)
        self._init_environment()
    
    def _init_environment(self):
        """初始化环境"""
        # 初始化你的环境
        pass
    
    def reset(self) -> State:
        """重置环境"""
        # 重置环境状态
        return self._create_initial_state()
    
    def step(self, action: Action) -> Tuple[State, float, bool, Dict]:
        """执行动作"""
        # 执行动作并计算奖励
        new_state = self._apply_action(action)
        reward = self._calculate_reward(action, new_state)
        done = self._is_done(new_state)
        info = self._get_info(new_state)
        
        return new_state, reward, done, info
    
    def _calculate_reward(self, action: Action, state: State) -> float:
        """计算奖励"""
        # 实现你的奖励函数
        pass
```

### 步骤 3：注册环境

```python
# src/prome/sandbox/environment_factory.py

def create_environment(task_type: TaskType, config: Optional[Dict] = None):
    """创建环境工厂"""
    if task_type == TaskType.SORTING:
        return SortingEnvironment(config)
    elif task_type == TaskType.NAVIGATION:
        return NavigationEnvironment(config)
    elif task_type == TaskType.CUSTOM:
        return CustomEnvironment(config)  # 添加自定义环境
    else:
        raise ValueError(f"Unknown task type: {task_type}")
```

---

## 添加新记忆存储

### 步骤 1：创建存储类

```python
# src/prome/memory/custom_storage.py

from typing import List, Dict, Any, Optional
from src.prome.memory.storage_base import StorageBase

class CustomStorage(StorageBase):
    """自定义记忆存储"""
    
    def __init__(self, connection_string: str):
        """初始化存储"""
        self.connection_string = connection_string
        self.client = self._init_client()
    
    def _init_client(self):
        """初始化客户端"""
        # 初始化你的存储客户端
        pass
    
    def store(self, key: str, value: Any, metadata: Optional[Dict] = None) -> bool:
        """存储数据"""
        try:
            # 实现存储逻辑
            return True
        except Exception as e:
            print(f"存储失败: {str(e)}")
            return False
    
    def retrieve(self, key: str) -> Optional[Any]:
        """检索数据"""
        try:
            # 实现检索逻辑
            return None
        except Exception as e:
            print(f"检索失败: {str(e)}")
            return None
    
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """搜索数据"""
        try:
            # 实现搜索逻辑
            return []
        except Exception as e:
            print(f"搜索失败: {str(e)}")
            return []
```

### 步骤 2：集成到记忆管理器

```python
# src/prome/memory/manager.py

class MemoryManager:
    def __init__(
        self,
        storage_type: str = "json",
        **kwargs
    ):
        if storage_type == "json":
            self.storage = JSONVectorDB(**kwargs)
        elif storage_type == "chroma":
            self.storage = ChromaVectorDB(**kwargs)
        elif storage_type == "custom":
            self.storage = CustomStorage(**kwargs)  # 添加自定义存储
        else:
            raise ValueError(f"Unknown storage type: {storage_type}")
```

---

## 添加新策略

### 步骤 1：创建策略类

```python
# src/prome/rl/strategies/custom_strategy.py

from typing import List, Dict, Optional
from src.prome.rl.action_strategies import ActionStrategy
from src.prome.core.schemas import State

class CustomStrategy(ActionStrategy):
    """自定义动作选择策略"""
    
    def __init__(self, param1: float = 0.5, param2: int = 10):
        """初始化策略"""
        self.param1 = param1
        self.param2 = param2
    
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
        # 实现你的策略逻辑
        pass
    
    def update(self, action: str, reward: float) -> None:
        """
        更新策略
        
        Args:
            action: 执行的动作
            reward: 获得的奖励
        """
        # 实现策略更新逻辑
        pass
```

### 步骤 2：使用策略

```python
from src.prome.rl.strategies.custom_strategy import CustomStrategy
from src.prome.rl.agent import RLAgent

# 创建策略
strategy = CustomStrategy(param1=0.3, param2=20)

# 创建智能体
agent = RLAgent(
    action_space=env.get_available_actions(),
    strategy=strategy
)
```

---

## 扩展最佳实践

### 1. 遵循接口规范

- 实现所有必需的方法
- 保持方法签名一致
- 正确处理异常

### 2. 添加文档

- 添加类和方法文档字符串
- 说明参数和返回值
- 提供使用示例

### 3. 编写测试

- 编写单元测试
- 测试边界情况
- 确保代码质量

### 4. 性能考虑

- 避免阻塞操作
- 使用异步处理
- 优化资源使用

---

## 相关文档

- [API 参考](api-reference.md) - API 接口文档
- [测试指南](testing-guide.md) - 测试方法说明
- [架构概述](../architecture/overview.md) - 系统架构
