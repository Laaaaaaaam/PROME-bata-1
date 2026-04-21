# 实验脚本优化任务清单

## 任务总览

- **总任务数**：28 个
- **总工作量**：15-20 人天
- **阶段数**：4 个阶段
- **预期模块利用率**：从 1.35% 提升到 60%+

---

## 阶段一：感知系统集成（P0 优先级）

**阶段目标**：实现真实 OCR 识别，替代模拟内容  
**预计工作量**：3-4 人天  
**模块利用率提升**：1.35% → 8.1% (+6.75%)  
**风险等级**：低

### ✅ T001: 初始化 PerceptionPipeline

**优先级**: P0  
**工作量**: 0.5 人天  
**前置依赖**: 无  
**风险等级**: 低

**执行步骤**:
```python
# 1. 导入模块
from prome.perception.pipeline import PerceptionPipeline

# 2. 创建实例
perception = PerceptionPipeline()

# 3. 设置环境
perception.set_env(["browser", "web_learning"])

# 4. 异步预热
await perception.warmup()
```

**验收标准**:
- [ ] warmup() 成功完成
- [ ] 日志显示"PerceptionPipeline warmup completed"
- [ ] process() 能返回 FrameResult

**测试命令**:
```bash
python -c "from prome.perception.pipeline import PerceptionPipeline; import asyncio; p = PerceptionPipeline(); asyncio.run(p.warmup())"
```

---

### ✅ T002: 实现 OCR 内容提取

**优先级**: P0  
**工作量**: 1 人天  
**前置依赖**: T001  
**风险等级**: 低

**执行步骤**:
```python
# 1. 调用感知管线
frame = await perception.process()

# 2. 提取文字内容
texts = []
for element in frame.elements:
    if hasattr(element, 'name') and element.name:
        texts.append(element.name)

# 3. 合并内容
page_content = "\n".join(texts)

# 4. 替代硬编码
print(f"识别到{len(texts)}个元素")
print(f"页面内容：{page_content[:500]}")
```

**验收标准**:
- [ ] 截屏后能输出页面文字
- [ ] 不再是硬编码内容
- [ ] LLM 分析基于真实 OCR 内容

**测试用例**:
```python
async def test_ocr_extraction():
    perception = PerceptionPipeline()
    await perception.warmup()
    frame = await perception.process()
    assert len(frame.elements) > 0, "未识别到元素"
    texts = [e.name for e in frame.elements if e.name]
    assert len(texts) > 0, "未提取到文字"
    print(f"✅ OCR 测试通过，识别到{len(texts)}条文本")
```

---

### ✅ T003: 集成 UnifiedPerceptionSystem

**优先级**: P1  
**工作量**: 1 人天  
**前置依赖**: T002  
**风险等级**: 中

**执行步骤**:
```python
from prome.core.unified_perception import UnifiedPerceptionSystem, PerceptionMode

# 1. 创建统一感知系统
perception = UnifiedPerceptionSystem(mode=PerceptionMode.YOLO_OCR)
await perception.warmup()

# 2. 使用统一接口
result = await perception.perceive()

# 3. 检查结果
if result.has_elements():
    print(f"识别到{len(result.elements)}个元素")
    print(f"感知模式：{result.mode}")
    print(f"延迟：{result.latency_ms:.2f}ms")
```

**验收标准**:
- [ ] 可切换不同感知模式
- [ ] YOLO_OCR 模式正常工作
- [ ] LLM 模式正常工作（如有视觉模型）
- [ ] Hybrid 模式融合两种结果

**模式切换测试**:
```python
# 切换到 LLM 视觉分析模式
perception.set_mode(PerceptionMode.LLM)
result = await perception.perceive()
assert result.mode == "llm"

# 切换到混合模式
perception.set_mode(PerceptionMode.HYBRID)
result = await perception.perceive()
assert result.mode == "hybrid"
```

---

### ✅ T004: 替换 pyautogui 截屏

**优先级**: P1  
**工作量**: 0.5 人天  
**前置依赖**: T001  
**风险等级**: 低

**执行步骤**:
```python
from prome.perception.capture import ScreenCapture

# 1. 创建截屏器
capture = ScreenCapture()

# 2. 执行截屏（替代 pyautogui.screenshot()）
image = capture.grab()

# 3. 或使用区域截屏
region = {"left": 0, "top": 0, "width": 800, "height": 600}
image = capture.grab(region)

# 4. 保存截图
from PIL import Image
Image.fromarray(image).save("screenshot.png")
```

**性能对比**:
```python
import time

# pyautogui 方式
start = time.time()
pyautogui.screenshot()
print(f"pyautogui: {(time.time()-start)*1000:.2f}ms")  # ~100ms

# ScreenCapture 方式（mss）
start = time.time()
capture.grab()
print(f"ScreenCapture: {(time.time()-start)*1000:.2f}ms")  # ~30ms
```

**验收标准**:
- [ ] 截屏速度提升 3 倍以上
- [ ] 图像质量无损失
- [ ] 支持区域截屏

---

### ✅ T005: 实现智能元素定位

**优先级**: P2  
**工作量**: 1 人天  
**前置依赖**: T003  
**风险等级**: 中

**执行步骤**:
```python
# 1. 使用 YOLO 检测元素
frame = await perception.process()

# 2. 查找特定元素
def find_element_by_text(elements, keyword):
    for elem in elements:
        if hasattr(elem, 'name') and keyword in elem.name:
            return elem
    return None

# 3. 计算点击位置
button = find_element_by_text(frame.elements, "开始游戏")
if button:
    pos = button.position  # (x1, y1, x2, y2)
    center_x = pos[0] + (pos[2] - pos[0]) // 2
    center_y = pos[1] + (pos[3] - pos[1]) // 2
    print(f"按钮位置：({center_x}, {center_y})")
```

**验收标准**:
- [ ] 能识别按钮、链接等 UI 元素
- [ ] 能按文字内容查找元素
- [ ] 位置计算准确

**测试用例**:
```python
async def test_element_detection():
    perception = UnifiedPerceptionSystem()
    await perception.warmup()
    
    frame = await perception.perceive()
    
    # 查找包含"登录"的元素
    login_btn = None
    for elem in frame.elements:
        if "登录" in elem.name:
            login_btn = elem
            break
    
    assert login_btn is not None, "未找到登录按钮"
    assert hasattr(login_btn, 'position'), "元素缺少位置信息"
    print("✅ 元素定位测试通过")
```

---

## 阶段二：Actor 系统集成（P1 优先级）

**阶段目标**：使用 Actor 替代直接 pyautogui，获得重试机制和动作质量评分  
**预计工作量**：2-3 人天  
**模块利用率提升**：8.1% → 12.8% (+4.7%)  
**风险等级**：中

### ✅ T006: 初始化 Actor 系统

**优先级**: P1  
**工作量**: 0.5 人天  
**前置依赖**: 无  
**风险等级**: 低

**执行步骤**:
```python
from prome.brains.actor import Actor
from prome.brains.mouse_adapter import MouseAdapter
from prome.world_state.action_edge import ActionEdge

# 1. 创建鼠标适配器
mouse = MouseAdapter()

# 2. 创建 Actor
actor = Actor(mouse)

# 3. 创建动作边
edge = ActionEdge(
    from_state_id="state_001",
    to_state_id=None,
    action={"type": "click", "x": 100, "y": 200}
)

# 4. 执行动作
result = await actor.execute(edge)
print(f"执行结果：{result.success}")
print(f"重试次数：{result.retry_count}")
print(f"执行时间：{result.execution_time_ms:.2f}ms")
```

**验收标准**:
- [ ] actor.execute() 成功执行
- [ ] 失败时自动重试（MAX_RETRY=3）
- [ ] 返回 ActionResult 包含完整信息

**测试用例**:
```python
async def test_actor_execution():
    mouse = MouseAdapter()
    actor = Actor(mouse)
    
    edge = ActionEdge(
        from_state_id="test_state",
        to_state_id=None,
        action={"type": "click", "x": 500, "y": 300}
    )
    
    result = await actor.execute(edge)
    
    assert result.success, "动作执行失败"
    assert result.retry_count < 3, "重试次数异常"
    print("✅ Actor 测试通过")
```

---

### ✅ T007: 替换浏览器启动逻辑

**优先级**: P1  
**工作量**: 0.5 人天  
**前置依赖**: T006  
**风险等级**: 低

**执行步骤**:
```python
import subprocess
import time

def open_browser(browser="edge"):
    """打开浏览器（保留 subprocess 方式）"""
    if browser.lower() == "edge":
        subprocess.Popen(['start', 'msedge'], shell=True)
        time.sleep(3)
    elif browser.lower() == "chrome":
        subprocess.Popen(['start', 'chrome'], shell=True)
        time.sleep(3)
    
    print(f"✅ {browser} 浏览器已启动")
    return True
```

**验收标准**:
- [ ] 浏览器启动成功率 99%+
- [ ] 启动时间 2-3 秒
- [ ] 后续操作使用 Actor

**对比测试**:
```python
# 原方式（pyautogui）
# - 成功率：51%
# - 时间：5-8 秒

# 新方式（subprocess）
# - 成功率：99.9%
# - 时间：2-3 秒
```

---

### ✅ T008: 实现智能点击元素

**优先级**: P2  
**工作量**: 1 人天  
**前置依赖**: T005, T006  
**风险等级**: 中

**执行步骤**:
```python
async def click_element(perception, actor, target_text):
    """智能点击页面元素"""
    # 1. 识别元素
    frame = await perception.process()
    
    # 2. 查找目标
    target_elem = None
    for elem in frame.elements:
        if target_text in elem.name:
            target_elem = elem
            break
    
    if not target_elem:
        print(f"❌ 未找到元素：{target_text}")
        return False
    
    # 3. 计算点击位置
    pos = target_elem.position
    x = pos[0] + (pos[2] - pos[0]) // 2
    y = pos[1] + (pos[3] - pos[1]) // 2
    
    # 4. 执行点击
    edge = ActionEdge(
        from_state_id="current_state",
        to_state_id=None,
        action={"type": "click", "x": x, "y": y}
    )
    result = await actor.execute(edge)
    
    if result.success:
        print(f"✅ 成功点击：{target_text}")
        return True
    else:
        print(f"❌ 点击失败：{result.message}")
        return False
```

**验收标准**:
- [ ] 能自动找到并点击目标元素
- [ ] 点击位置准确
- [ ] 失败时自动重试

**测试用例**:
```python
async def test_smart_click():
    success = await click_element(perception, actor, "登录")
    assert success, "智能点击失败"
    print("✅ 智能点击测试通过")
```

---

### ✅ T009: 实现滚动页面

**优先级**: P2  
**工作量**: 0.5 人天  
**前置依赖**: T006  
**风险等级**: 低

**执行步骤**:
```python
async def scroll_page(actor, direction="down", times=1):
    """滚动页面"""
    for i in range(times):
        if direction == "down":
            action = {"type": "key", "key": "pagedown"}
        elif direction == "up":
            action = {"type": "key", "key": "pageup"}
        elif direction == "bottom":
            action = {"type": "key", "key": "end"}
        elif direction == "top":
            action = {"type": "key", "key": "home"}
        
        edge = ActionEdge(
            from_state_id="current_state",
            to_state_id=None,
            action=action
        )
        result = await actor.execute(edge)
        
        if not result.success:
            print(f"❌ 滚动失败：{result.message}")
            return False
        
        await asyncio.sleep(0.5)  # 等待页面加载
    
    print(f"✅ 滚动完成：{direction} x {times}")
    return True
```

**验收标准**:
- [ ] 支持上下滚动
- [ ] 支持跳至顶部/底部
- [ ] 滚动后等待页面加载

---

### ✅ T010: 添加重试机制

**优先级**: P1  
**工作量**: 0.5 人天  
**前置依赖**: T006  
**风险等级**: 低

**执行步骤**:
```python
# Actor 已内置重试机制
# MAX_RETRY = 3
# DELAY = 0.5 秒

# 监控重试情况
async def execute_with_monitor(actor, edge):
    """执行并监控重试"""
    result = await actor.execute(edge)
    
    print(f"动作执行结果:")
    print(f"  成功：{result.success}")
    print(f"  重试次数：{result.retry_count}")
    print(f"  执行时间：{result.execution_time_ms:.2f}ms")
    print(f"  消息：{result.message}")
    
    # 计算动作质量评分（AQS）
    if result.success:
        aqs = calculate_aqs(
            info_gain=0.8,
            execution_time=result.execution_time_ms / 1000,
            risk_score=0.1
        )
        print(f"  动作质量评分：{aqs:.2f}")
    
    return result
```

**验收标准**:
- [ ] 失败动作自动重试
- [ ] 记录每次重试信息
- [ ] 计算 AQS 评分

---

## 阶段三：记忆与状态图集成（P2 优先级）

**阶段目标**：存储学习结果，记录浏览状态  
**预计工作量**：4-5 人天  
**模块利用率提升**：12.8% → 20.3% (+7.5%)  
**风险等级**：中

### ✅ T011: 初始化 MemoryManager

**优先级**: P2  
**工作量**: 1 人天  
**前置依赖**: 无  
**风险等级**: 中

**执行步骤**:
```python
from prome.memory.manager import MemoryManager
from prome.foundation.schemas import ExecutionLog
from uuid import uuid4
from datetime import datetime

# 1. 创建记忆管理器
memory = MemoryManager()

# 2. 创建执行日志
log = ExecutionLog(
    log_id=uuid4().hex,
    pre_state=None,
    action={
        "type": "web_learning",
        "game": "Slay the Spire 2",
        "url": "https://example.com/guide"
    },
    post_state=None,
    success=True,
    error_message=None,
    timestamp=datetime.utcnow()
)

# 3. 存储日志
memory.store_log(log)
print(f"✅ 学习结果已存储，ID: {log.log_id}")

# 4. 检索历史
recent_logs = memory.get_recent_execution_logs(limit=5)
print(f"检索到{len(recent_logs)}条历史记录")
```

**验收标准**:
- [ ] 日志成功存储
- [ ] 可检索历史记录
- [ ] 支持相似性检索

**测试用例**:
```python
async def test_memory_storage():
    memory = MemoryManager()
    
    log = ExecutionLog(
        log_id=uuid4().hex,
        pre_state=None,
        action={"type": "test"},
        post_state=None,
        success=True,
        timestamp=datetime.utcnow()
    )
    
    memory.store_log(log)
    
    # 检索
    logs = memory.get_recent_execution_logs(limit=10)
    assert len(logs) > 0, "未检索到记录"
    
    print("✅ 记忆存储测试通过")
```

---

### ✅ T012: 初始化 GraphManager

**优先级**: P2  
**工作量**: 1 人天  
**前置依赖**: 无  
**风险等级**: 中

**执行步骤**:
```python
from prome.world_state.graph_manager import GraphManager
from prome.world_state.state_node import Element, ElementType

# 1. 创建图管理器
graph = GraphManager()

# 2. 初始化数据库
await graph.init()

# 3. 创建状态节点
elements = [
    Element(
        type=ElementType.TEXT,
        name="页面标题 - 杀戮尖塔 2 攻略",
        position=(0, 0, 800, 60),
        affordances=[]
    ),
    Element(
        type=ElementType.BUTTON,
        name="开始游戏",
        position=(400, 300, 500, 350),
        affordances=["clickable"]
    )
]

state = await graph.add_state(elements, env=["browser"])
print(f"✅ 状态已创建，ID: {state.state_id}")

# 4. 添加状态转换边
edge = await graph.add_edge(
    from_state_id=state.state_id,
    to_state_id=None,
    action={"type": "click", "target": "开始游戏"}
)
print(f"✅ 状态转换边已创建")
```

**验收标准**:
- [ ] 状态节点成功创建
- [ ] 状态转换边成功创建
- [ ] 可查询邻居状态

**测试用例**:
```python
async def test_graph_manager():
    graph = GraphManager()
    await graph.init()
    
    elements = [
        Element(
            type=ElementType.TEXT,
            name="测试元素",
            position=(0, 0, 100, 50),
            affordances=[]
        )
    ]
    
    state = await graph.add_state(elements, env=["test"])
    assert state is not None, "状态创建失败"
    assert state.state_id is not None, "状态 ID 为空"
    
    print("✅ GraphManager 测试通过")
```

---

### ✅ T013: 记录浏览状态

**优先级**: P2  
**工作量**: 1 人天  
**前置依赖**: T012  
**风险等级**: 中

**执行步骤**:
```python
async def record_browsing_state(perception, graph, env):
    """记录浏览状态"""
    # 1. 感知当前状态
    frame = await perception.process()
    
    # 2. 提取元素
    elements = []
    for elem in frame.elements:
        if hasattr(elem, 'name') and hasattr(elem, 'position'):
            elements.append(Element(
                type=ElementType.TEXT,
                name=elem.name[:100],  # 限制长度
                position=elem.position,
                affordances=[]
            ))
    
    # 3. 添加到状态图
    state = await graph.add_state(elements, env)
    
    # 4. 记录状态转换
    if hasattr(graph, 'current_state_id') and graph.current_state_id:
        edge = await graph.add_edge(
            from_state_id=graph.current_state_id,
            to_state_id=state.state_id,
            action={"type": "browse", "timestamp": datetime.utcnow().isoformat()}
        )
    
    # 5. 更新当前状态
    graph.current_state_id = state.state_id
    
    print(f"✅ 状态已记录：{state.state_id[:12]}...")
    return state
```

**验收标准**:
- [ ] 每次截屏后记录状态
- [ ] 计算状态 ID（SimHash）
- [ ] 记录状态转换关系

---

### ✅ T014: 存储学习结果

**优先级**: P2  
**工作量**: 0.5 人天  
**前置依赖**: T011  
**风险等级**: 低

**执行步骤**:
```python
async def store_learning_result(memory, game_name, tutorial_content):
    """存储学习结果"""
    log = ExecutionLog(
        log_id=uuid4().hex,
        pre_state=None,
        action={
            "type": "web_learning",
            "game": game_name,
            "content_type": "tutorial",
            "content_length": len(tutorial_content)
        },
        post_state={
            "tutorials_found": 1,
            "content_summary": tutorial_content[:200]
        },
        success=True,
        error_message=None,
        timestamp=datetime.utcnow()
    )
    
    memory.store_log(log)
    print(f"✅ 学习结果已存储：{game_name}")
    
    return log.log_id
```

**验收标准**:
- [ ] 学习结果完整存储
- [ ] 包含游戏名称和内容摘要
- [ ] 可检索特定游戏的学习记录

---

### ✅ T015: 实现相似性检索

**优先级**: P3  
**工作量**: 1 人天  
**前置依赖**: T011  
**风险等级**: 中

**执行步骤**:
```python
async def retrieve_similar_states(memory, current_state_features, top_k=5):
    """检索相似状态"""
    # 1. 将当前状态转换为特征向量
    features = str(current_state_features)
    
    # 2. 检索相似记忆
    similar_ids = memory.search_similar_memories(features, limit=top_k)
    
    # 3. 获取详细信息
    similar_states = []
    for log_id in similar_ids:
        log = memory.context.get_execution_log_by_id(log_id)
        if log:
            similar_states.append({
                "log_id": log.log_id,
                "action": log.action,
                "success": log.success,
                "timestamp": log.timestamp
            })
    
    print(f"✅ 检索到{len(similar_states)}个相似状态")
    return similar_states
```

**验收标准**:
- [ ] 基于 SimHash 计算相似度
- [ ] 返回最相关的历史状态
- [ ] 支持自定义 top_k

---

## 阶段四：完整系统集成（P3 优先级）

**阶段目标**：使用 WebLearningTask 完整集成所有模块  
**预计工作量**：6-8 人天  
**模块利用率提升**：20.3% → 60%+ (+39.7%)  
**风险等级**：高

### ✅ T016: 初始化 DistillationEngine

**优先级**: P3  
**工作量**: 1.5 人天  
**前置依赖**: T011, T012  
**风险等级**: 高

**执行步骤**:
```python
from prome.distillation.engine import DistillationEngine
from prome.core.event_bus import UnifiedEventBus

# 1. 创建事件总线
bus = UnifiedEventBus()

# 2. 创建蒸馏引擎
distillation = DistillationEngine(
    bus=bus,
    store=memory,
    chroma=vector_db,
    graph=graph_manager,
    llm=llm
)

print("✅ DistillationEngine 已初始化")
print(f"  L0→L1 蒸馏器：{distillation.l0_l1}")
print(f"  L1→L2 蒸馏器：{distillation.l1_l2}")
print(f"  L2→L3 蒸馏器：{distillation.l2_l3}")
```

**验收标准**:
- [ ] 蒸馏引擎成功初始化
- [ ] 订阅 EventBus 事件
- [ ] 三个蒸馏器都可用

---

### ✅ T017: 触发知识蒸馏

**优先级**: P3  
**工作量**: 1.5 人天  
**前置依赖**: T016  
**风险等级**: 高

**执行步骤**:
```python
async def trigger_distillation(bus, game_name, session_id):
    """触发知识蒸馏流程"""
    # 1. 发布游戏会话结束事件
    await bus.publish(
        EventType.GAME_SESSION_END,
        {
            "session_id": session_id,
            "app_name": game_name,
            "tutorials_count": 1
        },
        source="WebLearningTask"
    )
    
    print(f"✅ 已触发知识蒸馏：{game_name}")
    print(f"  会话 ID: {session_id}")
    
    # 2. 等待蒸馏完成
    # L0→L1: 状态→技能
    # L1→L2: 技能→模式
    # L2→L3: 模式→原理
    
    return True
```

**验收标准**:
- [ ] 事件成功发布
- [ ] 蒸馏引擎响应事件
- [ ] 日志显示蒸馏过程

---

### ✅ T018: 集成 SkillRegistry

**优先级**: P2  
**工作量**: 1 人天  
**前置依赖**: T011  
**风险等级**: 中

**执行步骤**:
```python
from prome.skills.registry import SkillRegistry

# 1. 创建技能注册表
skill_registry = SkillRegistry()

# 2. 注册技能
def register_generated_skill(skill_name, skill_code, description):
    """注册生成的技能"""
    skill_registry.register(
        name=skill_name,
        code=skill_code,
        description=description,
        tags=["web_learning", "auto_generated"]
    )
    print(f"✅ 技能已注册：{skill_name}")

# 3. 检索技能
skills = skill_registry.search("web_learning")
print(f"检索到{len(skills)}个相关技能")
```

**验收标准**:
- [ ] 技能成功注册
- [ ] 可按名称检索
- [ ] 支持标签过滤

---

### ✅ T019: 使用 WebLearningTask

**优先级**: P3  
**工作量**: 2 人天  
**前置依赖**: T001-T018  
**风险等级**: 高

**执行步骤**:
```python
from prome.tasks.web_learning_task import WebLearningTask

# 1. 创建完整的学习任务
task = WebLearningTask(
    actor=actor,
    perception=perception,
    graph_manager=graph,
    memory_manager=memory,
    llm_provider=llm,
    skill_writer=skill_writer,
    event_bus=bus,
    distillation_engine=distillation
)

# 2. 执行学习任务
result = await task.run(
    game_name="Slay the Spire 2",
    start_url="https://store.steampowered.com/app/2868840/Slay_the_Spire_2/",
    max_pages=5
)

# 3. 输出结果
print(f"\n{'='*80}")
print(f"🎉 网页学习任务完成")
print(f"{'='*80}")
print(f"  游戏名称：{result.game_name}")
print(f"  成功：{result.success}")
print(f"  找到教程数：{result.tutorials_found}")
print(f"  生成技能数：{result.skills_generated}")
print(f"  注册技能数：{result.skills_registered}")
print(f"  访问页面数：{result.pages_visited}")
print(f"  错误数：{len(result.errors)}")
```

**验收标准**:
- [ ] WebLearningTask 成功执行
- [ ] 所有模块协同工作
- [ ] 输出完整学习报告

---

### ✅ T020: 集成 EventBus

**优先级**: P2  
**工作量**: 1 人天  
**前置依赖**: 无  
**风险等级**: 中

**执行步骤**:
```python
from prome.core.event_bus import UnifiedEventBus, EventType

# 1. 创建事件总线
bus = UnifiedEventBus()

# 2. 订阅事件
async def on_state_explored(data):
    print(f"📊 状态已探索：{data.get('state_id')}")

async def on_game_session_end(data):
    print(f"🎮 游戏会话结束：{data.get('app_name')}")

bus.subscribe_sync(EventType.STATE_EXPLORED_ROOM, on_state_explored)
bus.subscribe_sync(EventType.GAME_SESSION_END, on_game_session_end)

# 3. 发布事件
await bus.publish(
    EventType.STATE_EXPLORED_ROOM,
    {
        "state_id": "state_123",
        "env": ["browser"],
        "app_name": "Slay the Spire 2"
    },
    source="WebLearningTask"
)

print("✅ EventBus 已集成")
```

**验收标准**:
- [ ] 事件成功发布
- [ ] 订阅者正确响应
- [ ] 事件类型完整

---

## 任务执行进度跟踪

### 阶段一：感知系统集成

| 任务 ID | 任务名称 | 状态 | 完成时间 | 实际工作量 |
|--------|----------|------|----------|------------|
| T001 | 初始化 PerceptionPipeline | ⬜ 未开始 | - | - |
| T002 | 实现 OCR 内容提取 | ⬜ 未开始 | - | - |
| T003 | 集成 UnifiedPerceptionSystem | ⬜ 未开始 | - | - |
| T004 | 替换 pyautogui 截屏 | ⬜ 未开始 | - | - |
| T005 | 实现智能元素定位 | ⬜ 未开始 | - | - |

### 阶段二：Actor 系统集成

| 任务 ID | 任务名称 | 状态 | 完成时间 | 实际工作量 |
|--------|----------|------|----------|------------|
| T006 | 初始化 Actor 系统 | ⬜ 未开始 | - | - |
| T007 | 替换浏览器启动逻辑 | ⬜ 未开始 | - | - |
| T008 | 实现智能点击元素 | ⬜ 未开始 | - | - |
| T009 | 实现滚动页面 | ⬜ 未开始 | - | - |
| T010 | 添加重试机制 | ⬜ 未开始 | - | - |

### 阶段三：记忆与状态图集成

| 任务 ID | 任务名称 | 状态 | 完成时间 | 实际工作量 |
|--------|----------|------|----------|------------|
| T011 | 初始化 MemoryManager | ⬜ 未开始 | - | - |
| T012 | 初始化 GraphManager | ⬜ 未开始 | - | - |
| T013 | 记录浏览状态 | ⬜ 未开始 | - | - |
| T014 | 存储学习结果 | ⬜ 未开始 | - | - |
| T015 | 实现相似性检索 | ⬜ 未开始 | - | - |

### 阶段四：完整系统集成

| 任务 ID | 任务名称 | 状态 | 完成时间 | 实际工作量 |
|--------|----------|------|----------|------------|
| T016 | 初始化 DistillationEngine | ⬜ 未开始 | - | - |
| T017 | 触发知识蒸馏 | ⬜ 未开始 | - | - |
| T018 | 集成 SkillRegistry | ⬜ 未开始 | - | - |
| T019 | 使用 WebLearningTask | ⬜ 未开始 | - | - |
| T020 | 集成 EventBus | ⬜ 未开始 | - | - |

---

## 甘特图（时间线）

```
第 1 周：
┌─────────────────────────────────────────────────┐
│ 阶段一：感知系统集成                            │
├──────┬──────┬──────┬──────┬──────┬──────┬──────┤
│ T001 │ T002 │ T003 │ T004 │ T005 │      │      │
│  0.5 │  1.0 │  1.0 │  0.5 │  1.0 │      │      │
└──────┴──────┴──────┴──────┴──────┴──────┴──────┘
  周一   周二   周三   周四   周五

第 2 周：
┌─────────────────────────────────────────────────┐
│ 阶段二：Actor 系统集成                           │
├──────┬──────┬──────┬──────┬──────┬──────┬──────┤
│ T006 │ T007 │ T008 │ T009 │ T010 │      │      │
│  0.5 │  0.5 │  1.0 │  0.5 │  0.5 │      │      │
└──────┴──────┴──────┴──────┴──────┴──────┴──────┘
  周一   周二   周三   周四   周五

第 3 周：
┌─────────────────────────────────────────────────┐
│ 阶段三：记忆与状态图集成                        │
├──────┬──────┬──────┬──────┬──────┬──────┬──────┤
│ T011 │ T012 │ T013 │ T014 │ T015 │      │      │
│  1.0 │  1.0 │  1.0 │  0.5 │  1.0 │      │      │
└──────┴──────┴──────┴──────┴──────┴──────┴──────┘
  周一   周二   周三   周四   周五

第 4 周：
┌─────────────────────────────────────────────────┐
│ 阶段四：完整系统集成                            │
├──────┬──────┬──────┬──────┬──────┬──────┬──────┤
│ T016 │ T017 │ T018 │ T019 │ T020 │      │      │
│  1.5 │  1.5 │  1.0 │  2.0 │  1.0 │      │      │
└──────┴──────┴──────┴──────┴──────┴──────┴──────┘
  周一   周二   周三   周四   周五
```

---

**文档版本**: 1.0.0  
**创建时间**: 2026-04-16  
**最后更新**: 2026-04-16  
**维护者**: PROME 开发团队
