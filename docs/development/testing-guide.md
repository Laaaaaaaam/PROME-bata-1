# 测试指南

本文档提供 PROME 系统的测试方法和最佳实践，包括单元测试、集成测试和性能测试。

---

## 测试概述

PROME 系统采用多层次测试策略：

1. **单元测试**：测试单个函数和类
2. **集成测试**：测试模块间交互
3. **端到端测试**：测试完整流程
4. **性能测试**：测试系统性能

---

## 测试环境设置

### 安装测试依赖

```bash
# 安装测试依赖
pip install pytest pytest-cov pytest-asyncio

# 或使用 Poetry
poetry install --with dev
```

### 配置 pytest

创建 `pytest.ini` 文件：

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --cov=src/prome --cov-report=html --cov-report=term
```

---

## 单元测试

### 测试结构

```
tests/
├── unit/
│   ├── test_schemas.py
│   ├── test_config.py
│   ├── test_logger.py
│   └── test_exceptions.py
├── integration/
│   ├── test_inner_loop.py
│   ├── test_middle_loop.py
│   └── test_outer_loop.py
└── e2e/
    └── test_full_flow.py
```

### 测试示例

#### 测试数据结构

```python
# tests/unit/test_schemas.py

import pytest
from datetime import datetime
from uuid import uuid4
from src.prome.core.schemas import State, Action

class TestState:
    """State 数据结构测试"""
    
    def test_state_creation(self):
        """测试状态创建"""
        state = State(
            state_id=uuid4(),
            timestamp=datetime.utcnow(),
            features={"location": "实验室"},
            raw_context="测试状态"
        )
        
        assert state.state_id is not None
        assert state.timestamp is not None
        assert state.features["location"] == "实验室"
    
    def test_state_with_metadata(self):
        """测试带元数据的状态"""
        state = State(
            state_id=uuid4(),
            timestamp=datetime.utcnow(),
            features={},
            raw_context="测试",
            metadata={"key": "value"}
        )
        
        assert state.metadata["key"] == "value"

class TestAction:
    """Action 数据结构测试"""
    
    def test_action_creation(self):
        """测试动作创建"""
        action = Action(
            action_id=uuid4(),
            skill_name="mock_grab",
            parameters={"target": "红色立方体"},
            expected_outcome="成功抓取"
        )
        
        assert action.skill_name == "mock_grab"
        assert action.parameters["target"] == "红色立方体"
```

#### 测试技能

```python
# tests/unit/test_skills.py

import pytest
from src.prome.skills.registry import SkillRegistryImpl

class TestSkillRegistry:
    """技能注册表测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.registry = SkillRegistryImpl()
    
    def test_list_skills(self):
        """测试列出技能"""
        skills = self.registry.list_skills()
        
        assert "mock_grab" in skills
        assert "mock_analyze" in skills
        assert "mock_store" in skills
    
    def test_execute_skill(self):
        """测试执行技能"""
        result = self.registry.execute(
            "mock_grab",
            target="红色立方体"
        )
        
        assert result["success"] is True
        assert "message" in result
    
    def test_register_custom_skill(self):
        """测试注册自定义技能"""
        def custom_skill(param: str) -> Dict[str, Any]:
            return {"success": True, "result": param}
        
        success = self.registry.register_skill(
            "custom_skill",
            custom_skill
        )
        
        assert success is True
        assert "custom_skill" in self.registry.list_skills()
    
    def test_execute_nonexistent_skill(self):
        """测试执行不存在的技能"""
        with pytest.raises(Exception):
            self.registry.execute("nonexistent_skill")
```

#### 测试向量数据库

```python
# tests/unit/test_vector_db.py

import pytest
import tempfile
import os
from src.prome.memory.json_vector_db import JSONVectorDB

class TestJSONVectorDB:
    """JSON 向量数据库测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
        self.db = JSONVectorDB(self.temp_file.name)
    
    def teardown_method(self):
        """测试后清理"""
        os.unlink(self.temp_file.name)
    
    def test_store_and_retrieve(self):
        """测试存储和检索"""
        self.db.store(
            item_id="test_001",
            content="测试内容",
            metadata={"type": "test"}
        )
        
        results = self.db.retrieve_similar("测试", top_k=1)
        
        assert len(results) > 0
        assert results[0]["content"] == "测试内容"
    
    def test_retrieve_similar(self):
        """测试相似性检索"""
        self.db.store("item_1", "红色立方体")
        self.db.store("item_2", "蓝色球体")
        self.db.store("item_3", "红色球体")
        
        results = self.db.retrieve_similar("红色", top_k=2)
        
        assert len(results) <= 2
```

---

## 集成测试

### 测试 Inner Loop

```python
# tests/integration/test_inner_loop.py

import pytest
from src.prome.loops.langchain_react_agent import ReactAgent
from src.prome.core.schemas import State
from datetime import datetime
from uuid import uuid4

class TestInnerLoop:
    """Inner Loop 集成测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.agent = ReactAgent("data/test_vector_db.json")
    
    def test_run_inner_loop_success(self):
        """测试成功执行"""
        initial_state = State(
            state_id=uuid4(),
            timestamp=datetime.utcnow(),
            features={"status": "ready"},
            raw_context="测试任务"
        )
        
        result = self.agent.run_inner_loop(
            initial_state=initial_state,
            goal="测试目标",
            max_iterations=3
        )
        
        assert "success" in result
        assert "message" in result
        assert "iterations" in result
```

### 测试 Middle Loop

```python
# tests/integration/test_middle_loop.py

import pytest
from src.prome.loops.enhanced_middle_loop import EnhancedMiddleLoop
from src.prome.memory.chroma_vector_db import ChromaVectorDB
from src.prome.llm.provider import LLMProvider

class TestMiddleLoop:
    """Middle Loop 集成测试"""
    
    def setup_method(self):
        """测试前设置"""
        self.vector_db = ChromaVectorDB("data/test_chroma_db")
        self.llm_provider = LLMProvider()
        self.middle_loop = EnhancedMiddleLoop(
            self.vector_db,
            self.llm_provider
        )
    
    def test_analyze_failure(self):
        """测试失败分析"""
        error_log = create_error_log()
        
        hypotheses, analysis = self.middle_loop.analyze_failure(error_log)
        
        assert len(hypotheses) > 0
        assert "similar_errors" in analysis
```

---

## 端到端测试

### 测试完整流程

```python
# tests/e2e/test_full_flow.py

import pytest
from src.prome.loops.orchestrator import ThreeLoopOrchestrator
from src.prome.core.schemas import Task

class TestFullFlow:
    """端到端测试"""
    
    def test_complete_task(self):
        """测试完整任务流程"""
        orchestrator = ThreeLoopOrchestrator()
        
        task = Task(
            description="抓取红色立方体",
            goal="成功抓取并分析"
        )
        
        result = orchestrator.run(task)
        
        assert result.success is True
        assert result.inner_result is not None
```

---

## 性能测试

### 基准测试

```python
# tests/performance/test_benchmark.py

import pytest
import time
from src.prome.loops.langchain_react_agent import ReactAgent

class TestPerformance:
    """性能测试"""
    
    def test_inner_loop_performance(self):
        """测试 Inner Loop 性能"""
        agent = ReactAgent("data/vector_db.json")
        
        start_time = time.time()
        
        for _ in range(10):
            result = agent.run_inner_loop(
                initial_state=create_test_state(),
                goal="测试目标",
                max_iterations=3
            )
        
        end_time = time.time()
        duration = end_time - start_time
        
        assert duration < 30  # 10次执行应在30秒内完成
```

### 负载测试

```python
# tests/performance/test_load.py

import pytest
from concurrent.futures import ThreadPoolExecutor
from src.prome.skills.registry import SkillRegistryImpl

class TestLoad:
    """负载测试"""
    
    def test_concurrent_skill_execution(self):
        """测试并发技能执行"""
        registry = SkillRegistryImpl()
        
        def execute_skill(i):
            return registry.execute("mock_grab", target=f"物体{i}")
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            results = list(executor.map(execute_skill, range(100)))
        
        success_count = sum(1 for r in results if r["success"])
        
        assert success_count >= 95  # 成功率应 >= 95%
```

---

## 测试覆盖率

### 运行覆盖率测试

```bash
# 运行测试并生成覆盖率报告
pytest --cov=src/prome --cov-report=html --cov-report=term

# 查看覆盖率报告
open htmlcov/index.html
```

### 覆盖率目标

| 模块 | 目标覆盖率 |
|------|------------|
| 核心模块 | >= 90% |
| 业务逻辑 | >= 80% |
| 工具函数 | >= 70% |
| 总体 | >= 80% |

---

## 测试最佳实践

### 1. 测试命名

```python
# 好的命名
def test_state_creation_with_valid_data():
    pass

def test_skill_execution_fails_with_invalid_parameters():
    pass

# 不好的命名
def test_state():
    pass

def test_skill_1():
    pass
```

### 2. 测试隔离

```python
class TestExample:
    """测试隔离示例"""
    
    def setup_method(self):
        """每个测试前执行"""
        self.resource = create_resource()
    
    def teardown_method(self):
        """每个测试后执行"""
        self.resource.cleanup()
    
    def test_case_1(self):
        """测试用例 1"""
        pass
    
    def test_case_2(self):
        """测试用例 2"""
        pass
```

### 3. 使用 Fixtures

```python
# conftest.py

import pytest
from src.prome.skills.registry import SkillRegistryImpl

@pytest.fixture
def skill_registry():
    """技能注册表 fixture"""
    return SkillRegistryImpl()

@pytest.fixture
def test_state():
    """测试状态 fixture"""
    from src.prome.core.schemas import State
    from datetime import datetime
    from uuid import uuid4
    
    return State(
        state_id=uuid4(),
        timestamp=datetime.utcnow(),
        features={},
        raw_context="测试"
    )

# 使用 fixture
def test_with_fixtures(skill_registry, test_state):
    """使用 fixture 的测试"""
    assert skill_registry is not None
    assert test_state is not None
```

### 4. 参数化测试

```python
@pytest.mark.parametrize("input,expected", [
    ("红色", "红色"),
    ("蓝色", "蓝色"),
    ("绿色", "绿色"),
])
def test_parameterized(input, expected):
    """参数化测试"""
    result = process_color(input)
    assert result == expected
```

---

## 持续集成

### GitHub Actions 配置

```yaml
# .github/workflows/test.yml

name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: 3.9
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-cov
    
    - name: Run tests
      run: |
        pytest --cov=src/prome --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v2
```

---

## 相关文档

- [API 参考](api-reference.md) - API 接口文档
- [扩展指南](extension-guide.md) - 扩展开发指南
- [架构概述](../architecture/overview.md) - 系统架构
