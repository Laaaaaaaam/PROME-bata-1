# PROME 2.0 核心参考文档

> **创建时间**: 2026-04-19
> **来源**: DCALL第12-24轮探讨收敛成果
> **用途**: 新项目实施参考

---

## 一、技术栈确定

```
Python版本： 3.11+
包管理：      poetry
测试框架：    pytest + fixture隔离
异步框架：    asyncio（Phase1顺序执行）
浏览器引擎：  playwright
数据校验：    pydantic v2
日志系统：    loguru + 上下文绑定
原子注册：    装饰器 @register("name")
错误处理：    声明式error_policy策略
执行图：      Phase1 Python类 → Phase2 YAML解析
```

---

## 二、原子架构核心定义

### L0-L4五层架构

```
L0 硬件原子（直接操作硬件）：
  ├── mouse_click, mouse_move, mouse_drag
  ├── keyboard_type, keyboard_press
  ├── screen_capture, wait_duration
  └── clipboard_get, clipboard_set

L1 服务原子（调用外部服务）：
  ├── element_find, element_find_all
  ├── element_get_attribute, element_get_text
  ├── ocr_detect
  └── memory_store, memory_retrieve, log_event

L2 组合原子（由L0+L1组合）：
  ├── click_element, fill_form
  ├── wait_for_element, scroll_to_element
  └── find_and_click, find_and_type

L3 流程原子（业务意图）：
  ├── login, logout
  ├── submit_form
  └── handle_error_dialog

L4 策略原子（决策逻辑）：
  ├── retry_on_failure
  └── fallback_to_alternative
```

### 原子基类接口

```python
from abc import ABC, abstractmethod
from pydantic import BaseModel
from typing import Any, Dict, Optional

class AtomResult(BaseModel):
    success: bool
    data: Dict[str, Any] = {}
    error: Optional[str] = None
    retry_count: int = 0

class Atom(ABC):
    @property
    @abstractmethod
    def name(self) -> str: pass
    
    async def execute(self, **kwargs) -> AtomResult:
        pass
```

### 声明式错误策略

```python
class NavigateAtom(Atom):
    name = "navigate"
    error_policy = {
        "timeout": "retry(3)",
        "network_error": "abort",
    }
    
    async def execute(self, url: str, timeout: int = 30) -> AtomResult:
        pass
```

---

## 三、MVP 5个核心原子

| 原子名 | 输入 | 输出 | 错误策略 |
|--------|------|------|----------|
| navigate | url, timeout | success, page_title | timeout→retry(3) |
| click | selector, timeout | success | element_not_found→retry(3) |
| input_text | selector, text, clear | success | element_not_found→retry(3) |
| wait | seconds/selector | success | timeout→fallback |
| assert_element | selector, expected_text | success, actual_text | assertion_failed→abort |

---

## 四、执行图数据结构

```python
from enum import Enum
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

class NodeType(Enum):
    ATOM = "atom"
    SEQUENCE = "sequence"
    PARALLEL = "parallel"
    CONDITIONAL = "conditional"
    LOOP = "loop"
    RETRY = "retry"

class ExecutionGraphNode(BaseModel):
    node_id: str
    node_type: NodeType
    atom_name: Optional[str] = None
    params: Dict[str, Any] = Field(default_factory=dict)
    children: List[str] = Field(default_factory=list)

class ExecutionGraph(BaseModel):
    graph_id: str
    name: str
    root_node_id: str
    nodes: Dict[str, ExecutionGraphNode]
```

### 数据流变量引用

```yaml
# 语法：${node_id.output} 或 ${node_id.output.field}
nodes:
  capture_1:
    atom_name: screen_capture
    output_var: "screenshot"
  ocr_1:
    atom_name: ocr_detect
    params:
      image: "${capture_1.output}"
```

---

## 五、项目目录结构

```
prome2/
├── src/prome/
│   ├── core/              # 核心框架
│   │   ├── atom.py
│   │   ├── registry.py
│   │   ├── engine.py
│   │   ├── result.py
│   │   ├── context.py
│   │   └── logger.py
│   ├── atoms/             # 原子实现
│   │   ├── l0_hardware/
│   │   ├── l1_services/
│   │   ├── l2_combinations/
│   │   ├── l3_flows/
│   │   └── l4_strategies/
│   └── browser/           # 浏览器管理
│       ├── manager.py
│       └── playwright_backend.py
├── tests/
├── sandbox/
├── pyproject.toml
└── README.md
```

---

## 六、实施计划（8周MVP）

```
Week 1:  项目骨架 + 5个核心原子
Week 2:  最小流程测试通过
Week 3-4: 执行引擎 + 错误处理
Week 5-6: 扩展到15个原子
Week 7-8: 决策点验证（Go/No-Go）
```

### Week 8决策点

```
跑通 → 继续实现MVP 40原子 + YAML解析
未跑通 → 分析原因，调整架构
```

---

## 七、风险与缓解

| 风险 | 概率 | 影响 | 缓解措施 |
|------|------|------|----------|
| Playwright环境配置失败 | 中 | 高 | 提前验证，备选Selenium |
| 原子粒度过细/过粗 | 中 | 中 | Week 4评审，可调整 |
| 执行图引擎过度设计 | 高 | 中 | Phase 1只实现顺序执行 |
| 8周内无法跑通 | 中 | 高 | 每周验证点，及时调整 |

---

## 八、经验教训（来自旧项目）

### 必须避免的坑

1. **循环依赖**：模块间不要互相导入，用事件总线通信
2. **过度抽象**：MVP阶段不需要插件系统/版本管理
3. **配置混乱**：统一用pyproject.toml管理依赖
4. **测试滞后**：原子实现后立即写测试，不要后补
5. **日志不可追溯**：每条日志必须绑定graph_id/node_id

### 可复用的经验

1. LLM配置：使用多模型路由（文本/视觉/思考/代码）
2. 异步模式：asyncio.get_running_loop() 替代 get_event_loop()
3. 浏览器自动化：Playwright的自动等待机制减少flaky测试
4. 开发流程：沙箱探索 → 固化测试 → 正式实现
