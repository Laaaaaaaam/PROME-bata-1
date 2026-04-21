# 实验脚本模块集成综合计划方案

## 📋 文档分析概要

| 项目 | 内容 |
|------|------|
| 文档来源 | 实验脚本模块利用率分析报告 |
| 文档类型 | 技术优化方案 |
| 分析时间 | 2026-04-16 |
| 核心问题 | 实验脚本仅利用 1.35% 的系统模块，140+ 个模块未使用 |
| 目标利用率 | 60%+ |

---

## 🔍 关键发现

### F001: 感知系统完全未使用
- **类别**: 功能集成
- **严重程度**: 高
- **描述**: PerceptionPipeline、PaddleOCREngine、YOLODetector 等 10 个感知模块完全未使用
- **影响范围**: 无法真实识别页面内容，步骤 7 使用硬编码模拟内容
- **证据**: 实验脚本第 294 行："💡 提示：实际需要 OCR 提取页面文字，这里使用模拟内容"

### F002: 三脑架构未使用
- **类别**: 架构规范
- **严重程度**: 中
- **描述**: Actor、Planner、Archivist 等 7 个模块未使用，直接使用 pyautogui
- **影响范围**: 缺少重试机制、动作质量评分、状态转换追踪
- **证据**: 实验脚本使用 `pyautogui.click()` 而非 Actor.execute()

### F003: 记忆系统未集成
- **类别**: 数据存储
- **严重程度**: 中
- **描述**: MemoryManager、ContextRAM、VectorDB 等 11 个模块未使用
- **影响范围**: 学习结果未持久化，无法检索相似经验
- **证据**: 实验脚本无记忆存储代码

### F004: 世界状态图未使用
- **类别**: 状态管理
- **严重程度**: 中
- **描述**: GraphManager、StateNode、ActionEdge 等 7 个模块未使用
- **影响范围**: 浏览状态未记录，无法进行状态相似度匹配
- **证据**: WebBrowserController 预留了 perception 参数但未使用

### F005: 知识蒸馏未触发
- **类别**: 知识提炼
- **严重程度**: 低
- **描述**: DistillationEngine 等 5 个模块未使用
- **影响范围**: 收集的知识未提炼为技能
- **证据**: WebLearningTask 预留 distillation_engine 但未调用

### F006: 技能系统未注册
- **类别**: 技能管理
- **严重程度**: 中
- **描述**: SkillRegistry、SkillExecutor 等 12 个模块未使用
- **影响范围**: 生成的技能代码未注册到系统
- **证据**: SkillGenerator 生成代码后未调用 SkillRegistry

---

## 📊 执行方案

### 总体策略

采用**分阶段渐进式集成**策略，从核心感知能力开始，逐步扩展到完整系统协作。

```
总任务数：28 个
预计总工作量：15-20 人天
阶段数：4 个阶段
预期模块利用率：从 1.35% 提升到 60%+
```

---

### 阶段一：感知系统集成（P0 优先级）

**阶段目标**：实现真实 OCR 识别，替代模拟内容  
**预计工作量**：3-4 人天  
**模块利用率提升**：1.35% → 8.1% (+6.75%)  
**风险等级**：低

#### T001: 初始化 PerceptionPipeline

| 属性 | 内容 |
|------|------|
| **优先级** | P0 |
| **推荐执行人** | 核心开发工程师 |
| **技能要求** | Python 异步编程、感知系统熟悉 |
| **执行方式** | 手动编码 |
| **前置依赖** | 无 |
| **工作量估算** | 0.5 人天 |
| **风险等级** | 低 |

**执行步骤**:
1. 在实验脚本中添加 PerceptionPipeline 导入
2. 创建 perception 实例并设置环境
3. 调用 warmup() 进行异步预热
4. 处理预热失败的降级情况

**代码示例**:
```python
from prome.perception.pipeline import PerceptionPipeline

async def test_real_browser_learning():
    # 初始化感知系统
    perception = PerceptionPipeline()
    perception.set_env(["browser", "web_learning"])
    await perception.warmup()
    
    # 使用 OCR 提取内容
    frame = await perception.process()
```

**验证方式**: 运行 warmup() 无报错，日志显示"PerceptionPipeline warmup completed"

---

#### T002: 实现 OCR 内容提取

| 属性 | 内容 |
|------|------|
| **优先级** | P0 |
| **推荐执行人** | 核心开发工程师 |
| **技能要求** | OCR 集成、元素提取 |
| **执行方式** | 手动编码 |
| **前置依赖** | T001 |
| **工作量估算** | 1 人天 |
| **风险等级** | 低 |

**执行步骤**:
1. 调用 perception.process() 获取 FrameResult
2. 遍历 frame.elements 提取文字内容
3. 合并多个元素的文本
4. 替代步骤 7 的硬编码内容

**代码示例**:
```python
# 截屏并提取内容
frame = await perception.process()
texts = []
for element in frame.elements:
    if hasattr(element, 'name') and element.name:
        texts.append(element.name)

page_content = "\n".join(texts)

# 使用 LLM 分析真实内容
prompt = f"分析以下网页内容：{page_content}"
response = llm.generate(prompt)
```

**验证方式**: 
- 截屏后能输出页面文字内容
- 不再是硬编码的"杀戮尖塔 2 是一款卡牌构建类 Roguelike 游戏..."

---

#### T003: 集成 UnifiedPerceptionSystem

| 属性 | 内容 |
|------|------|
| **优先级** | P1 |
| **推荐执行人** | 高级开发工程师 |
| **技能要求** | 统一感知系统、多模式切换 |
| **执行方式** | 手动编码 |
| **前置依赖** | T002 |
| **工作量估算** | 1 人天 |
| **风险等级** | 中 |

**执行步骤**:
1. 使用 UnifiedPerceptionSystem 替代直接 PerceptionPipeline
2. 支持多种感知模式切换（YOLO_OCR、LLM、HYBRID）
3. 封装为统一的 perceive() 接口

**代码示例**:
```python
from prome.core.unified_perception import UnifiedPerceptionSystem, PerceptionMode

perception = UnifiedPerceptionSystem(mode=PerceptionMode.YOLO_OCR)
await perception.warmup()

# 统一感知接口
result = await perception.perceive()
if result.has_elements():
    print(f"识别到{len(result.elements)}个元素")
```

**验证方式**: 可切换不同感知模式并获取结果

---

#### T004: 替换 pyautogui 截屏

| 属性 | 内容 |
|------|------|
| **优先级** | P1 |
| **推荐执行人** | 开发工程师 |
| **技能要求** | 屏幕捕获、性能优化 |
| **执行方式** | 手动编码 |
| **前置依赖** | T001 |
| **工作量估算** | 0.5 人天 |
| **风险等级** | 低 |

**执行步骤**:
1. 使用 ScreenCapture (mss) 替代 pyautogui.screenshot()
2. 支持区域截屏
3. 提升截屏性能（从 100ms 降到 30ms）

**验证方式**: 截屏速度提升，日志显示性能数据

---

#### T005: 实现智能元素定位

| 属性 | 内容 |
|------|------|
| **优先级** | P2 |
| **推荐执行人** | 高级开发工程师 |
| **技能要求** | YOLO 检测、元素定位 |
| **执行方式** | 手动编码 |
| **前置依赖** | T003 |
| **工作量估算** | 1 人天 |
| **风险等级** | 中 |

**执行步骤**:
1. 使用 YOLODetector 识别 UI 元素
2. 提取元素位置和类型
3. 支持按文字内容查找元素

**验证方式**: 能定位到页面按钮、链接等元素

---

### 阶段二：Actor 系统集成（P1 优先级）

**阶段目标**：使用 Actor 替代直接 pyautogui，获得重试机制和动作质量评分  
**预计工作量**：2-3 人天  
**模块利用率提升**：8.1% → 12.8% (+4.7%)  
**风险等级**：中

#### T006: 初始化 Actor 系统

| 属性 | 内容 |
|------|------|
| **优先级** | P1 |
| **推荐执行人** | 核心开发工程师 |
| **技能要求** | 三脑架构、动作执行 |
| **执行方式** | 手动编码 |
| **前置依赖** | 无 |
| **工作量估算** | 0.5 人天 |
| **风险等级** | 低 |

**执行步骤**:
1. 导入 Actor 和 MouseAdapter
2. 创建 mouse 和 actor 实例
3. 测试基本动作执行

**代码示例**:
```python
from prome.brains.actor import Actor
from prome.brains.mouse_adapter import MouseAdapter

mouse = MouseAdapter()
actor = Actor(mouse)

# 执行点击
edge = ActionEdge(
    from_state_id="state_123",
    to_state_id=None,
    action={"type": "click", "x": 100, "y": 200}
)
result = await actor.execute(edge)
print(f"执行结果：{result.success}")
```

**验证方式**: actor.execute() 成功执行点击动作

---

#### T007: 替换浏览器启动逻辑

| 属性 | 内容 |
|------|------|
| **优先级** | P1 |
| **推荐执行人** | 开发工程师 |
| **技能要求** | 进程管理、动作编排 |
| **执行方式** | 手动编码 |
| **前置依赖** | T006 |
| **工作量估算** | 0.5 人天 |
| **风险等级** | 低 |

**执行步骤**:
1. 保留 subprocess 启动浏览器（更可靠）
2. 使用 Actor 进行后续键鼠操作
3. 移除 pyautogui 依赖

**验证方式**: 浏览器启动成功率保持 99%+

---

#### T008: 实现智能点击元素

| 属性 | 内容 |
|------|------|
| **优先级** | P2 |
| **推荐执行人** | 高级开发工程师 |
| **技能要求** | 元素识别、动作规划 |
| **执行方式** | 手动编码 |
| **前置依赖** | T005, T006 |
| **工作量估算** | 1 人天 |
| **风险等级** | 中 |

**执行步骤**:
1. 使用 perception 识别页面元素
2. 查找匹配的元素（如"开始游戏"按钮）
3. 计算点击位置
4. 使用 Actor 执行点击

**代码示例**:
```python
# 识别元素
frame = await perception.process()

# 查找按钮
for element in frame.elements:
    if "开始" in element.name:
        pos = element.position
        x = pos[0] + pos[2] // 2
        y = pos[1] + pos[3] // 2
        
        # 执行点击
        edge = ActionEdge(
            from_state_id=current_state_id,
            to_state_id=None,
            action={"type": "click", "x": x, "y": y}
        )
        result = await actor.execute(edge)
```

**验证方式**: 能自动找到并点击页面按钮

---

#### T009: 实现滚动页面

| 属性 | 内容 |
|------|------|
| **优先级** | P2 |
| **推荐执行人** | 开发工程师 |
| **技能要求** | 动作序列 |
| **执行方式** | 手动编码 |
| **前置依赖** | T006 |
| **工作量估算** | 0.5 人天 |
| **风险等级** | 低 |

**执行步骤**:
1. 使用 Actor 执行 PageDown 键
2. 或使用鼠标滚轮动作
3. 支持多次滚动

**验证方式**: 页面能正常滚动浏览内容

---

#### T010: 添加重试机制

| 属性 | 内容 |
|------|------|
| **优先级** | P1 |
| **推荐执行人** | 高级开发工程师 |
| **技能要求** | 错误处理、重试策略 |
| **执行方式** | 手动编码 |
| **前置依赖** | T006 |
| **工作量估算** | 0.5 人天 |
| **风险等级** | 低 |

**执行步骤**:
1. 利用 Actor 内置的 MAX_RETRY=3 机制
2. 记录每次重试的执行时间
3. 计算动作质量评分（AQS）

**验证方式**: 失败动作自动重试，日志显示 retry_count

---

### 阶段三：记忆与状态图集成（P2 优先级）

**阶段目标**：存储学习结果，记录浏览状态  
**预计工作量**：4-5 人天  
**模块利用率提升**：12.8% → 20.3% (+7.5%)  
**风险等级**：中

#### T011: 初始化 MemoryManager

| 属性 | 内容 |
|------|------|
| **优先级** | P2 |
| **推荐执行人** | 核心开发工程师 |
| **技能要求** | 记忆系统、向量数据库 |
| **执行方式** | 手动编码 |
| **前置依赖** | 无 |
| **工作量估算** | 1 人天 |
| **风险等级** | 中 |

**执行步骤**:
1. 导入 MemoryManager
2. 初始化 ContextRAM、VectorDB、GraphDB
3. 配置 ChromaDB 连接

**代码示例**:
```python
from prome.memory.manager import MemoryManager

memory = MemoryManager()

# 存储学习结果
log = ExecutionLog(
    log_id=uuid4().hex,
    pre_state=None,
    action={"type": "web_learning", "game": "Slay the Spire 2"},
    post_state=None,
    success=True,
    timestamp=datetime.utcnow()
)
memory.store_log(log)
```

**验证方式**: 日志成功存储，可检索

---

#### T012: 初始化 GraphManager

| 属性 | 内容 |
|------|------|
| **优先级** | P2 |
| **推荐执行人** | 核心开发工程师 |
| **技能要求** | 图数据库、状态管理 |
| **执行方式** | 手动编码 |
| **前置依赖** | 无 |
| **工作量估算** | 1 人天 |
| **风险等级** | 中 |

**执行步骤**:
1. 导入 GraphManager
2. 初始化 SQLiteStore
3. 创建状态节点和边

**代码示例**:
```python
from prome.world_state.graph_manager import GraphManager
from prome.world_state.state_node import Element, ElementType

graph = GraphManager()
await graph.init()

# 添加状态
elements = [
    Element(
        type=ElementType.TEXT,
        name="页面标题",
        position=(0, 0, 800, 60),
        affordances=[]
    )
]
state = await graph.add_state(elements, env=["browser"])
```

**验证方式**: 状态节点成功创建，可查询邻居状态

---

#### T013: 记录浏览状态

| 属性 | 内容 |
|------|------|
| **优先级** | P2 |
| **推荐执行人** | 高级开发工程师 |
| **技能要求** | 状态追踪、SimHash |
| **执行方式** | 手动编码 |
| **前置依赖** | T012 |
| **工作量估算** | 1 人天 |
| **风险等级** | 中 |

**执行步骤**:
1. 每次截屏后提取元素
2. 计算状态 ID（SimHash）
3. 添加到 GraphManager
4. 记录状态转换边

**验证方式**: 浏览历史可追溯，状态相似度可计算

---

#### T014: 存储学习结果

| 属性 | 内容 |
|------|------|
| **优先级** | P2 |
| **推荐执行人** | 开发工程师 |
| **技能要求** | 记忆存储 |
| **执行方式** | 手动编码 |
| **前置依赖** | T011 |
| **工作量估算** | 0.5 人天 |
| **风险等级** | 低 |

**执行步骤**:
1. 创建 ExecutionLog
2. 包含学习到的教程内容
3. 存储到 MemoryManager

**验证方式**: 可检索历史学习记录

---

#### T015: 实现相似性检索

| 属性 | 内容 |
|------|------|
| **优先级** | P3 |
| **推荐执行人** | 高级开发工程师 |
| **技能要求** | 向量检索、相似度计算 |
| **执行方式** | 手动编码 |
| **前置依赖** | T011 |
| **工作量估算** | 1 人天 |
| **风险等级** | 中 |

**执行步骤**:
1. 使用 VectorDB 检索相似状态
2. 基于 SimHash 计算相似度
3. 返回最相关的历史经验

**验证方式**: 输入当前状态，返回相似历史状态

---

### 阶段四：完整系统集成（P3 优先级）

**阶段目标**：使用 WebLearningTask 完整集成所有模块  
**预计工作量**：6-8 人天  
**模块利用率提升**：20.3% → 60%+ (+39.7%)  
**风险等级**：高

#### T016: 初始化 DistillationEngine

| 属性 | 内容 |
|------|------|
| **优先级** | P3 |
| **推荐执行人** | 架构师/高级开发 |
| **技能要求** | 知识蒸馏、四级提炼 |
| **执行方式** | 手动编码 |
| **前置依赖** | T011, T012 |
| **工作量估算** | 1.5 人天 |
| **风险等级** | 高 |

**执行步骤**:
1. 导入 DistillationEngine
2. 初始化 L0L1、L1L2、L2L3 蒸馏器
3. 订阅 EventBus 事件

**代码示例**:
```python
from prome.distillation.engine import DistillationEngine
from prome.core.event_bus import UnifiedEventBus

bus = UnifiedEventBus()
distillation = DistillationEngine(
    bus=bus,
    store=memory,
    chroma=vector_db,
    graph=graph_manager,
    llm=llm
)
```

**验证方式**: 蒸馏引擎成功订阅事件

---

#### T017: 触发知识蒸馏

| 属性 | 内容 |
|------|------|
| **优先级** | P3 |
| **推荐执行人** | 高级开发工程师 |
| **技能要求** | 知识提炼 |
| **执行方式** | 手动编码 |
| **前置依赖** | T016 |
| **工作量估算** | 1.5 人天 |
| **风险等级** | 高 |

**执行步骤**:
1. 学习完成后发布 GAME_SESSION_END 事件
2. 触发 L0→L1 蒸馏（状态→技能）
3. 触发 L1→L2 蒸馏（技能→模式）
4. 触发 L2→L3 蒸馏（模式→原理）

**验证方式**: 蒸馏日志显示成功完成四级提炼

---

#### T018: 集成 SkillRegistry

| 属性 | 内容 |
|------|------|
| **优先级** | P2 |
| **推荐执行人** | 高级开发工程师 |
| **技能要求** | 技能管理 |
| **执行方式** | 手动编码 |
| **前置依赖** | T011 |
| **工作量估算** | 1 人天 |
| **风险等级** | 中 |

**执行步骤**:
1. 导入 SkillRegistry
2. 注册生成的技能代码
3. 支持技能检索和执行

**验证方式**: 技能成功注册，可通过名称调用

---

#### T019: 使用 WebLearningTask

| 属性 | 内容 |
|------|------|
| **优先级** | P3 |
| **推荐执行人** | 架构师 |
| **技能要求** | 完整任务编排 |
| **执行方式** | 手动编码 |
| **前置依赖** | T001-T018 |
| **工作量估算** | 2 人天 |
| **风险等级** | 高 |

**执行步骤**:
1. 导入 WebLearningTask（系统已实现的完整任务）
2. 传入所有必需组件（actor, perception, memory, graph, distillation）
3. 调用 run() 执行完整学习任务

**代码示例**:
```python
from prome.tasks.web_learning_task import WebLearningTask

task = WebLearningTask(
    actor=actor,
    perception=perception,
    graph_manager=graph,
    memory_manager=memory,
    llm_provider=llm,
    skill_writer=skill_writer,
    distillation_engine=distillation
)

result = await task.run(
    game_name="Slay the Spire 2",
    start_url="https://example.com/guide"
)
```

**验证方式**: 完整执行网页学习任务，输出学习报告

---

#### T020: 集成 EventBus

| 属性 | 内容 |
|------|------|
| **优先级** | P2 |
| **推荐执行人** | 高级开发工程师 |
| **技能要求** | 事件驱动架构 |
| **执行方式** | 手动编码 |
| **前置依赖** | 无 |
| **工作量估算** | 1 人天 |
| **风险等级** | 中 |

**执行步骤**:
1. 创建 UnifiedEventBus
2. 发布关键事件（STATE_EXPLORED、GAME_SESSION_END）
3. 订阅事件触发蒸馏

**验证方式**: 事件成功发布和订阅

---

#### T021-T028: 其他模块集成（预留）

包括：
- T021: 集成 PerformanceMonitor（性能监控）
- T022: 集成 ExplorationTracker（探索追踪）
- T023: 集成 LearningManager（学习管理）
- T024: 集成 ExecutionManager（执行管理）
- T025: 集成 ResourcePool（资源池）
- T026: 集成 TaskQueue（任务队列）
- T027: 集成 InnerLoop（内循环）
- T028: 集成 MiddleLoop（中循环）

---

## 📅 执行顺序

| 顺序 | 任务 ID | 任务名称 | 优先级 | 排序原因 |
|------|--------|----------|--------|----------|
| 1 | T001 | 初始化 PerceptionPipeline | P0 | 基础依赖，感知系统核心 |
| 2 | T002 | 实现 OCR 内容提取 | P0 | 替代模拟内容，核心功能 |
| 3 | T003 | 集成 UnifiedPerceptionSystem | P1 | 统一感知接口 |
| 4 | T004 | 替换 pyautogui 截屏 | P1 | 性能优化 |
| 5 | T005 | 实现智能元素定位 | P2 | 增强感知能力 |
| 6 | T006 | 初始化 Actor 系统 | P1 | 动作执行核心 |
| 7 | T007 | 替换浏览器启动逻辑 | P1 | 保持可靠性 |
| 8 | T008 | 实现智能点击元素 | P2 | 感知 + 动作协作 |
| 9 | T009 | 实现滚动页面 | P2 | 基本浏览能力 |
| 10 | T010 | 添加重试机制 | P1 | 提升稳定性 |
| 11 | T011 | 初始化 MemoryManager | P2 | 记忆存储核心 |
| 12 | T012 | 初始化 GraphManager | P2 | 状态图核心 |
| 13 | T013 | 记录浏览状态 | P2 | 状态追踪 |
| 14 | T014 | 存储学习结果 | P2 | 知识持久化 |
| 15 | T015 | 实现相似性检索 | P3 | 高级功能 |
| 16 | T016 | 初始化 DistillationEngine | P3 | 知识蒸馏核心 |
| 17 | T017 | 触发知识蒸馏 | P3 | 知识提炼 |
| 18 | T018 | 集成 SkillRegistry | P2 | 技能管理 |
| 19 | T019 | 使用 WebLearningTask | P3 | 完整任务集成 |
| 20 | T020 | 集成 EventBus | P2 | 事件驱动 |
| 21-28 | T021-T028 | 其他模块集成 | P3 | 完善系统 |

---

## ⚠️ 风险评估

### 整体风险等级：中

| 风险 ID | 描述 | 概率 | 影响 | 缓解措施 |
|---------|------|------|------|----------|
| R001 | 感知系统初始化失败 | 中 | 高 | 实现降级模式，使用 FallbackProcessor |
| R002 | OCR 识别准确率低 | 中 | 中 | 使用 LLM 视觉分析补充（Hybrid 模式） |
| R003 | Actor 动作执行超时 | 低 | 中 | 调整重试策略和超时时间 |
| R004 | 记忆系统存储失败 | 低 | 高 | 使用 JSON 文件降级存储 |
| R005 | 蒸馏引擎触发条件不满足 | 中 | 低 | 手动触发蒸馏 |
| R006 | 模块依赖冲突 | 中 | 高 | 按阶段逐步集成，每阶段验证 |
| R007 | 性能下降（延迟增加） | 高 | 中 | 异步处理、缓存优化 |
| R008 | 实验脚本复杂度增加 | 高 | 中 | 创建独立示例脚本，保留原脚本 |

---

## 💡 建议

### 立即执行项（P0）
- [ ] T001: 初始化 PerceptionPipeline
- [ ] T002: 实现 OCR 内容提取
- [ ] T006: 初始化 Actor 系统

### 快速见效项（Quick Wins）
- [ ] T004: 替换 pyautogui 截屏（性能提升 3 倍）
- [ ] T010: 添加重试机制（稳定性提升）
- [ ] T014: 存储学习结果（数据持久化）

### 长期改进项
- [ ] T019: 使用 WebLearningTask（完整集成）
- [ ] T016-T017: 知识蒸馏流程
- [ ] T021-T028: 其他系统模块集成

---

## 📊 里程碑规划

### 里程碑 1：感知能力集成（阶段一完成）
- **时间**：3-4 天
- **交付物**：能真实 OCR 识别页面内容
- **验收标准**：步骤 7 不再使用模拟内容
- **模块利用率**：8.1%

### 里程碑 2：动作执行集成（阶段二完成）
- **时间**：2-3 天
- **交付物**：使用 Actor 执行键鼠操作
- **验收标准**：有重试机制和 AQS 评分
- **模块利用率**：12.8%

### 里程碑 3：记忆与状态集成（阶段三完成）
- **时间**：4-5 天
- **交付物**：学习结果存储，状态图记录
- **验收标准**：可检索历史学习记录
- **模块利用率**：20.3%

### 里程碑 4：完整系统集成（阶段四完成）
- **时间**：6-8 天
- **交付物**：WebLearningTask 完整运行
- **验收标准**：触发知识蒸馏，生成技能
- **模块利用率**：60%+

---

## 📈 预期收益

| 指标 | 当前值 | 目标值 | 提升幅度 |
|------|--------|--------|----------|
| 核心模块利用率 | 1.35% | 60%+ | +58.65% |
| 总模块利用率 | 5.41% | 75%+ | +69.59% |
| OCR 识别能力 | ❌ 无 | ✅ 完整 | +100% |
| 动作重试机制 | ❌ 无 | ✅ 3 次重试 | +100% |
| 学习结果存储 | ❌ 无 | ✅ 向量 + 图谱 | +100% |
| 知识蒸馏能力 | ❌ 无 | ✅ 四级提炼 | +100% |
| 技能注册能力 | ❌ 无 | ✅ 完整注册 | +100% |
| 截屏性能 | ~100ms | ~30ms | +70% |

---

## 🎯 成功标准

1. **功能完整性**：实验脚本能真实识别页面内容并学习
2. **架构规范性**：使用系统模块而非直接 pyautogui
3. **数据持久化**：学习结果存储到记忆系统
4. **知识提炼**：触发蒸馏流程生成通用知识
5. **技能复用**：生成的技能可注册和调用
6. **性能达标**：整体延迟增加不超过 500ms
7. **稳定性**：重试机制保证 99%+ 成功率

---

## 📝 附录

### A. 相关文件清单

| 文件路径 | 说明 |
|---------|------|
| `e:\PROME\tests\test_real_browser_with_pyautogui.py` | 待优化的实验脚本 |
| `e:\PROME\src\prome\perception\pipeline.py` | 感知管线 |
| `e:\PROME\src\prome\perception\ocr.py` | OCR 引擎 |
| `e:\PROME\src\prome\brains\actor.py` | 动作执行器 |
| `e:\PROME\src\prome\memory\manager.py` | 记忆管理器 |
| `e:\PROME\src\prome\world_state\graph_manager.py` | 状态图管理 |
| `e:\PROME\src\prome\distillation\engine.py` | 蒸馏引擎 |
| `e:\PROME\src\prome\browser\learning.py` | 网页学习模块 |
| `e:\PROME\docs\IMPLEMENTED_FEATURES.md` | 已实现功能清单 |

### B. 代码示例模板

详见各任务执行步骤中的代码示例。

### C. 验证测试用例

1. **感知系统测试**：运行 warmup() 并 process()，检查元素识别
2. **Actor 测试**：执行点击动作，检查重试机制
3. **记忆测试**：存储并检索 ExecutionLog
4. **蒸馏测试**：发布事件，检查蒸馏日志

---

**文档版本**：1.0.0  
**创建时间**：2026-04-16  
**最后更新**：2026-04-16  
**维护者**：PROME 开发团队
