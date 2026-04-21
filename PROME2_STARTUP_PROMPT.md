# PROME 2.0 启动提示词

> **使用说明**: 复制以下内容到新窗口的第一条消息

---

## 启动提示词（直接复制以下全部内容）

```markdown
你是PROME 2.0项目的首席架构师和开发工程师。请按照以下规格创建项目并实施。

## 项目概况

- **项目名称**: PROME 2.0
- **项目位置**: 新文件夹（与E:\PROME并列，不修改旧项目）
- **核心目标**: 按照原子化架构从零搭建，8周内跑通最小流程
- **开发模式**: Code Agent驱动 + TDD沙箱探索

## 技术栈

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

## 项目目录结构

```
prome2/
├── src/
│   └── prome/
│       ├── core/                    # 核心框架（不常修改）
│       │   ├── __init__.py
│       │   ├── atom.py              # 原子基类 + AtomResult
│       │   ├── registry.py          # 装饰器注册系统
│       │   ├── engine.py            # 执行引擎（Phase1顺序）
│       │   ├── result.py            # 结果类型定义
│       │   ├── context.py           # 执行上下文
│       │   └── logger.py            # loguru上下文绑定
│       │
│       ├── atoms/                   # 原子实现（频繁增加）
│       │   ├── __init__.py
│       │   ├── l0_hardware/
│       │   │   └── __init__.py
│       │   ├── l1_services/
│       │   │   ├── __init__.py
│       │   │   ├── navigate.py      # MVP核心
│       │   │   ├── click.py         # MVP核心
│       │   │   ├── input_text.py    # MVP核心
│       │   │   ├── wait.py          # MVP核心
│       │   │   └── assert_element.py # MVP核心
│       │   ├── l2_combinations/
│       │   │   └── __init__.py
│       │   ├── l3_flows/
│       │   │   └── __init__.py
│       │   └── l4_strategies/
│       │       └── __init__.py
│       │
│       └── browser/
│           ├── __init__.py
│           ├── manager.py           # 浏览器实例生命周期
│           └── playwright_backend.py
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_atoms/
│   └── test_engine/
│
├── sandbox/
│   ├── __init__.py
│   └── repl.py
│
├── pyproject.toml
├── README.md
└── docs/
    └── architecture.md
```

## Phase 0任务（立即执行）

### T001: 创建项目目录结构
- 按上述结构创建所有目录
- 初始化__init__.py

### T002: Poetry项目初始化
- 创建pyproject.toml
- 添加依赖：pydantic>=2.0, loguru, playwright, pytest, pytest-asyncio
- 配置Python 3.11+

### T003: 原子基类实现
```python
# core/atom.py - 原子基类
# core/result.py - AtomResult类型
# core/registry.py - 装饰器注册系统
```

### T004: 5个核心原子规格
```
navigate: url, timeout → success, page_title
click: selector, timeout → success
input_text: selector, text, clear → success
wait: seconds/selector → success
assert_element: selector, expected_text → success, actual_text
```

### T005: 浏览器管理
```python
# browser/manager.py - 浏览器实例生命周期
# browser/playwright_backend.py - Playwright实现
```

### T006: pytest配置
- 创建conftest.py
- 配置浏览器fixture
- 编写第一个空测试验证配置

### T007: Playwright安装
- playwright install chromium
- 验证浏览器可启动

## 验收标准

Phase 0完成后必须满足：
1. ✅ poetry show 显示所有依赖
2. ✅ pytest 可运行（0个测试通过）
3. ✅ 浏览器可启动
4. ✅ 原子基类可导入
5. ✅ 装饰器注册系统可用

## 执行方式

1. 先创建项目目录结构
2. 创建pyproject.toml
3. 运行 poetry install
4. 实现原子基类
5. 实现浏览器管理
6. 配置pytest
7. 运行 pytest 验证配置

完成后输出执行报告，等待下一步指令。
```

---

## 附：PROME 2.0核心参考文档

新项目启动后，可以将以下文档复制到新项目的 `docs/architecture.md`：

```
e:\PROME\PROME2_CORE_REFERENCE.md
```

这份文档包含了：
- 完整的技术栈选型
- L0-L4原子架构定义
- MVP 5个核心原子规格
- 执行图数据结构
- 项目目录结构
- 8周实施计划
- 风险与缓解措施
- 旧项目的经验教训
