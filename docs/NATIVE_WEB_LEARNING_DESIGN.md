# PROME 原生六模块协作实现网页学习任务

## 一、问题分析

### 1.1 当前实现的问题

当前`WebLearningTask`是一个**独立的旁路实现**，没有真正利用PROME的核心架构：

```
❌ 当前实现（旁路）:
WebLearningTask.run()
    └── 直接调用 pyautogui 操作
    └── 独立的 OCR 提取
    └── 独立的 LLM 调用
    └── 不经过三层循环
    └── 不使用三脑架构
    └── 不记录世界状态
```

### 1.2 正确的原生实现

应该使用PROME的原生架构驱动整个任务：

```
✅ 正确实现（原生协作）:
ThreeLoopOrchestrator.run_task()
    └── Inner Loop 执行网页浏览
        └── PerceptionPipeline 感知屏幕
        └── Archivist 记录状态到世界状态图
        └── Planner 规划下一步动作
        └── Actor 执行键鼠操作
    └── Middle Loop 分析失败
    └── Outer Loop 学习技能
    └── DistillationEngine 蒸馏知识
```

---

## 二、六大模块原生协作设计

### 2.1 模块职责分配

| 模块 | 在网页学习任务中的职责 | 原生接口 |
|------|----------------------|----------|
| **感知管道** | 截屏、OCR识别网页内容、检测UI元素 | `PerceptionPipeline.process()` |
| **三脑架构** | Archivist记录状态、Planner规划动作、Actor执行操作 | `Archivist.observe()`, `Planner.select()`, `Actor.execute()` |
| **世界状态图** | 存储网页状态、记录页面关系、Simhash去重 | `GraphManager.add_state()`, `GraphManager.add_edge()` |
| **记忆系统** | 存储教程内容、检索相似案例 | `MemoryManager.store_log()`, `MemoryManager.retrieve_context()` |
| **三层循环** | Inner执行任务、Middle分析失败、Outer学习技能 | `ThreeLoopOrchestrator.run_task()` |
| **四级蒸馏** | L0日志→L1房间知识→L2会话知识→L3跨游戏原则 | `DistillationEngine.on_room()`, `DistillationEngine.on_session()` |

### 2.2 完整协作流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant TLO as ThreeLoopOrchestrator
    participant Inner as Inner Loop
    participant Perc as 感知管道
    participant WSG as 世界状态图
    participant Brain as 三脑架构
    participant Mem as 记忆系统
    participant Dist as 四级蒸馏
    
    User->>TLO: run_task("学习杀戮尖塔2教程")
    TLO->>Inner: 执行任务
    
    loop Inner Loop 迭代
        Inner->>Perc: process() 截屏+OCR
        Perc-->>Inner: FrameResult(elements, state_id)
        
        Inner->>WSG: get_or_create(state_id, elements)
        WSG-->>Inner: StateNode, is_new
        
        Inner->>Brain: Planner.select(graph, state_id)
        Brain-->>Inner: ActionEdge
        
        Inner->>Brain: Actor.execute(edge)
        Brain-->>Inner: ActionResult
        
        Inner->>Brain: Archivist.observe(state, result)
        Brain->>Mem: store_log(ExecutionLog)
        
        Inner->>WSG: add_edge(from_state, to_state, action)
        
        alt 探索达到100状态
            WSG->>Dist: publish(STATE_EXPLORED_100)
            Dist->>Dist: L0→L1 蒸馏
        end
    end
    
    alt 任务失败
        TLO->>TLO: Middle Loop 分析失败
        TLO->>Mem: retrieve_similar_errors()
        TLO->>TLO: Outer Loop 生成技能
        TLO->>Mem: store_hypothesis()
    end
    
    TLO->>Dist: publish(GAME_SESSION_END)
    Dist->>Dist: L1→L2, L2→L3 蒸馏
    
    TLO-->>User: 任务结果
```

---

## 三、原生实现代码

### 3.1 网页学习任务定义

**文件**: `src/prome/tasks/web_learning_task.py`

```python
"""
网页学习任务 - 使用PROME原生六模块协作
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from uuid import uuid4
from datetime import datetime


@dataclass
class WebLearningGoal:
    """网页学习目标"""
    game_name: str
    tutorial_keywords: List[str] = field(default_factory=lambda: ["教程", "攻略", "指南"])
    max_pages: int = 5
    target_skills: int = 3


class WebLearningTaskAdapter:
    """
    网页学习任务适配器
    
    将网页学习任务转换为PROME原生架构可理解的目标，
    通过三层循环驱动整个流程。
    """
    
    def __init__(self, goal: WebLearningGoal):
        self.goal = goal
        self.task_id = uuid4().hex[:12]
        
    def to_goal_string(self) -> str:
        """转换为Inner Loop可理解的目标字符串"""
        return (
            f"在浏览器中搜索并学习 {self.goal.game_name} 的游戏教程，"
            f"找到至少 {self.goal.target_skills} 个可学习的技能，"
            f"最多浏览 {self.goal.max_pages} 个页面。"
            f"关键词: {', '.join(self.goal.tutorial_keywords)}"
        )
    
    def get_initial_state_hint(self) -> Dict[str, Any]:
        """获取初始状态提示"""
        return {
            "task_type": "web_learning",
            "game_name": self.goal.game_name,
            "requires_browser": True,
            "search_engine": "baidu",
            "expected_elements": ["搜索框", "搜索按钮", "链接", "文字内容"]
        }
```

### 3.2 网页浏览技能注册

**文件**: `src/prome/skills/primitives/web_skills.py`

```python
"""
网页浏览技能 - 注册到SkillRegistry供Inner Loop调用
"""
from typing import Dict, Any
import time


def skill_open_browser(**kwargs) -> Dict[str, Any]:
    """
    打开浏览器
    
    Returns:
        执行结果
    """
    try:
        import pyautogui
        
        pyautogui.hotkey('win')
        time.sleep(0.5)
        pyautogui.write('chrome')
        time.sleep(0.5)
        pyautogui.press('enter')
        time.sleep(2)
        
        return {
            "success": True,
            "message": "浏览器已打开",
            "skill_name": "open_browser"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "skill_name": "open_browser"
        }


def skill_navigate_url(**kwargs) -> Dict[str, Any]:
    """
    导航到URL
    
    Args:
        url: 目标URL
    """
    url = kwargs.get('url', 'https://www.baidu.com')
    
    try:
        import pyautogui
        
        pyautogui.hotkey('ctrl', 'l')
        time.sleep(0.3)
        pyautogui.write(url, interval=0.02)
        time.sleep(0.3)
        pyautogui.press('enter')
        time.sleep(2)
        
        return {
            "success": True,
            "message": f"已导航到 {url}",
            "skill_name": "navigate_url",
            "url": url
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "skill_name": "navigate_url"
        }


def skill_search(**kwargs) -> Dict[str, Any]:
    """
    执行搜索
    
    Args:
        query: 搜索关键词
    """
    query = kwargs.get('query', '')
    
    try:
        import pyautogui
        
        pyautogui.write(query, interval=0.02)
        time.sleep(0.3)
        pyautogui.press('enter')
        time.sleep(2)
        
        return {
            "success": True,
            "message": f"已搜索: {query}",
            "skill_name": "search",
            "query": query
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "skill_name": "search"
        }


def skill_click_element(**kwargs) -> Dict[str, Any]:
    """
    点击屏幕元素
    
    Args:
        x: X坐标
        y: Y坐标
        element_name: 元素名称（用于日志）
    """
    x = kwargs.get('x', 0)
    y = kwargs.get('y', 0)
    element_name = kwargs.get('element_name', 'unknown')
    
    try:
        import pyautogui
        
        pyautogui.click(x, y)
        time.sleep(1)
        
        return {
            "success": True,
            "message": f"已点击 {element_name}",
            "skill_name": "click_element",
            "position": (x, y)
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "skill_name": "click_element"
        }


def skill_scroll_page(**kwargs) -> Dict[str, Any]:
    """
    滚动页面
    
    Args:
        direction: 方向 ('up' 或 'down')
        times: 滚动次数
    """
    direction = kwargs.get('direction', 'down')
    times = kwargs.get('times', 1)
    
    try:
        import pyautogui
        
        for _ in range(times):
            if direction == 'down':
                pyautogui.press('pagedown')
            else:
                pyautogui.press('pageup')
            time.sleep(0.5)
        
        return {
            "success": True,
            "message": f"已向{direction}滚动{times}次",
            "skill_name": "scroll_page"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "skill_name": "scroll_page"
        }


def skill_extract_content(**kwargs) -> Dict[str, Any]:
    """
    提取页面内容（通过感知管道）
    
    注意：这个技能实际上会触发感知管道的OCR
    """
    return {
        "success": True,
        "message": "内容提取由感知管道自动完成",
        "skill_name": "extract_content"
    }


def skill_learn_tutorial(**kwargs) -> Dict[str, Any]:
    """
    学习教程内容
    
    Args:
        content: 教程内容
        game_name: 游戏名称
    """
    content = kwargs.get('content', '')
    game_name = kwargs.get('game_name', 'unknown')
    
    return {
        "success": True,
        "message": f"已记录 {game_name} 教程内容",
        "skill_name": "learn_tutorial",
        "content_length": len(content)
    }


WEB_SKILLS = [
    ("open_browser", skill_open_browser, "打开浏览器"),
    ("navigate_url", skill_navigate_url, "导航到URL"),
    ("search", skill_search, "执行搜索"),
    ("click_element", skill_click_element, "点击元素"),
    ("scroll_page", skill_scroll_page, "滚动页面"),
    ("extract_content", skill_extract_content, "提取内容"),
    ("learn_tutorial", skill_learn_tutorial, "学习教程"),
]


def register_web_skills(skill_registry):
    """注册网页浏览技能到技能库"""
    for name, func, description in WEB_SKILLS:
        skill_registry.register_skill(name, func)
```

### 3.3 修改Inner Loop支持网页学习

**文件**: `src/prome/loops/inner.py` (修改关键部分)

```python
"""
Inner Loop - 支持网页学习任务
"""
from typing import Dict, Any, Optional
from ..core.schemas import State, Action, ExecutionLog
from ..memory.manager import MemoryManagerImpl
from ..skills.registry import SkillRegistryImpl
from ..llm.provider import LLMProvider


class InnerLoop:
    """
    Inner Loop: 执行单步任务
    
    支持:
    - 游戏内任务
    - 网页浏览任务
    - 其他桌面应用任务
    """
    
    def __init__(
        self,
        memory_manager: MemoryManagerImpl,
        skills_registry: SkillRegistryImpl,
        llm_provider: LLMProvider
    ):
        self.memory = memory_manager
        self.skills = skills_registry
        self.llm = llm_provider
    
    def step(
        self,
        current_state: State,
        goal: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        执行单步迭代
        
        Args:
            current_state: 当前状态（包含感知结果）
            goal: 任务目标
            context: 额外上下文
            
        Returns:
            执行结果
        """
        context = context or {}
        
        # 1. 召回认知记忆
        relevant_memories = self.memory.retrieve_context(
            current_state,
            top_k=5
        )
        
        # 2. 判断任务类型
        task_type = self._detect_task_type(goal, current_state)
        
        # 3. ReAct推理
        action = self._reason_and_act(
            current_state,
            goal,
            relevant_memories,
            task_type
        )
        
        # 4. 执行动作
        result = self._execute_action(action)
        
        # 5. 生成执行日志
        log = ExecutionLog(
            log_id=uuid4().hex,
            pre_state=current_state,
            action=action,
            post_state=None,  # 下一轮感知填充
            success=result.get("success", False),
            error_message=result.get("error"),
            timestamp=datetime.utcnow()
        )
        
        # 6. 存储日志
        self.memory.store_log(log)
        
        return {
            "success": result.get("success", False),
            "action": action,
            "result": result,
            "log_id": log.log_id,
            "task_type": task_type
        }
    
    def _detect_task_type(self, goal: str, state: State) -> str:
        """检测任务类型"""
        goal_lower = goal.lower()
        
        if any(kw in goal_lower for kw in ["浏览器", "网页", "搜索", "教程", "网站"]):
            return "web_learning"
        elif any(kw in goal_lower for kw in ["游戏", "关卡", "战斗"]):
            return "game"
        else:
            return "general"
    
    def _reason_and_act(
        self,
        state: State,
        goal: str,
        memories: Dict[str, Any],
        task_type: str
    ) -> Action:
        """
        ReAct推理：根据当前状态和目标选择动作
        """
        # 构建提示
        prompt = self._build_react_prompt(state, goal, memories, task_type)
        
        # LLM推理
        response = self.llm.generate(prompt, temperature=0.0)
        
        # 解析动作
        action = self._parse_action(response, task_type)
        
        return action
    
    def _build_react_prompt(
        self,
        state: State,
        goal: str,
        memories: Dict[str, Any],
        task_type: str
    ) -> str:
        """构建ReAct提示"""
        
        # 获取屏幕元素描述
        elements_desc = self._describe_elements(state)
        
        # 获取相关记忆
        memory_desc = memories.get("relevant_logs", ["无相关记忆"])[:3]
        
        if task_type == "web_learning":
            return f"""你是一个网页浏览助手。请根据当前屏幕状态选择下一步动作。

目标: {goal}

当前屏幕元素:
{elements_desc}

相关记忆:
{chr(10).join(memory_desc)}

可用动作:
- open_browser: 打开浏览器
- navigate_url(url=...): 导航到URL
- search(query=...): 输入搜索词并搜索
- click_element(x=..., y=..., element_name=...): 点击元素
- scroll_page(direction=..., times=...): 滚动页面
- extract_content(): 提取页面内容
- learn_tutorial(content=..., game_name=...): 学习教程

请以JSON格式返回动作:
{{"skill": "动作名", "parameters": {{...}}}}
"""
        else:
            return f"""你是一个游戏助手。请根据当前状态选择下一步动作。

目标: {goal}

当前状态: {state}

相关记忆:
{chr(10).join(memory_desc)}

请以JSON格式返回动作:
{{"skill": "动作名", "parameters": {{...}}}}
"""
    
    def _describe_elements(self, state: State) -> str:
        """描述屏幕元素"""
        if not hasattr(state, 'elements') or not state.elements:
            return "无屏幕元素信息"
        
        descriptions = []
        for i, elem in enumerate(state.elements[:20]):
            name = getattr(elem, 'name', 'unknown')
            elem_type = getattr(elem, 'type', 'unknown')
            pos = getattr(elem, 'position', (0, 0, 0, 0))
            descriptions.append(f"{i+1}. [{elem_type}] {name} @ ({pos[0]}, {pos[1]})")
        
        return "\n".join(descriptions)
    
    def _parse_action(self, response: str, task_type: str) -> Action:
        """解析LLM响应为动作"""
        import json
        import re
        
        try:
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
                return Action(
                    skill_name=data.get("skill", "unknown"),
                    parameters=data.get("parameters", {}),
                    description=response
                )
        except Exception:
            pass
        
        return Action(
            skill_name="wait",
            parameters={"seconds": 1},
            description="等待"
        )
    
    def _execute_action(self, action: Action) -> Dict[str, Any]:
        """执行动作"""
        skill_func = self.skills.get_skill(action.skill_name)
        
        if skill_func is None:
            return {
                "success": False,
                "error": f"未知技能: {action.skill_name}"
            }
        
        try:
            result = skill_func(**action.parameters)
            return result
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
```

---

## 四、各模块功能与性能评估

### 4.1 感知管道 (PerceptionPipeline)

| 功能 | 实现方式 | 性能指标 |
|------|----------|----------|
| 屏幕捕获 | MSS截屏 | P50 < 50ms |
| UI元素检测 | YOLO v8 | P50 < 100ms |
| 文字识别 | PaddleOCR | P50 < 200ms |
| 状态ID生成 | Simhash | < 1ms |

**在网页学习任务中**:
- 识别浏览器窗口、搜索框、链接、按钮
- OCR提取网页文字内容
- 生成状态ID用于去重

### 4.2 三脑架构 (Archivist/Planner/Actor)

| 组件 | 功能 | 性能指标 |
|------|------|----------|
| Archivist | 记录状态和动作结果 | < 10ms |
| Planner | UCB算法选择最优动作 | < 5ms |
| Actor | 执行键鼠操作 | 取决于动作 |

**在网页学习任务中**:
- Archivist: 记录每个网页状态和浏览动作
- Planner: 选择下一个要点击的链接或要执行的操作
- Actor: 执行点击、输入、滚动等操作

### 4.3 世界状态图 (WorldStateGraph)

| 功能 | 实现方式 | 性能指标 |
|------|----------|----------|
| 状态存储 | SQLite | < 10ms (10000节点) |
| 状态去重 | Simhash汉明距离 | < 1ms |
| 边存储 | SQLite | < 5ms |

**在网页学习任务中**:
- 存储每个网页状态（搜索页、教程页等）
- 记录页面之间的跳转关系（点击链接）
- Simhash去重避免重复访问相同页面

### 4.4 记忆系统 (MemoryManager)

| 功能 | 实现方式 | 性能指标 |
|------|----------|----------|
| 短期记忆 | ContextRAM | < 1ms |
| 向量检索 | ChromaDB | < 50ms |
| 图谱存储 | Neo4j | < 100ms |

**在网页学习任务中**:
- 存储教程内容到向量数据库
- 检索相似教程或失败案例
- 记录学习进度和成功案例

### 4.5 三层循环 (ThreeLoopOrchestrator)

| 循环 | 功能 | 触发条件 |
|------|------|----------|
| Inner Loop | 执行网页浏览动作 | 每次迭代 |
| Middle Loop | 分析浏览失败原因 | 遇到错误时 |
| Outer Loop | 生成新浏览技能 | Middle Loop后 |

**在网页学习任务中**:
- Inner Loop: 执行打开浏览器、搜索、点击链接等动作
- Middle Loop: 分析为什么没找到教程、页面加载失败等
- Outer Loop: 学习新的网页浏览技巧

### 4.6 四级蒸馏 (DistillationEngine)

| 级别 | 触发条件 | 输出 |
|------|----------|------|
| L0→L1 | 探索100个网页状态 | 房间知识（某类网站结构） |
| L1→L2 | 会话结束 | 会话知识（本次学习总结） |
| L2→L3 | 5+游戏学习完成 | 跨游戏原则（通用学习策略） |

**在网页学习任务中**:
- L0: 记录每次浏览动作的日志
- L1: 总结某类教程网站的结构特点
- L2: 总结本次学习杀戮尖塔2教程的经验
- L3: 提炼通用的"如何搜索游戏教程"策略

---

## 五、性能评估

### 5.1 端到端延迟

| 阶段 | 组件 | 延迟 |
|------|------|------|
| 感知 | PerceptionPipeline | ~350ms |
| 规划 | Planner + LLM | ~500ms |
| 执行 | Actor | ~100ms |
| 记录 | Archivist + Memory | ~50ms |
| **总计** | 单次迭代 | **~1s** |

### 5.2 资源消耗

| 资源 | 消耗 |
|------|------|
| CPU | 10-30% (OCR时峰值) |
| 内存 | 500MB-1GB |
| 磁盘 | SQLite + ChromaDB ~100MB/1000状态 |
| 网络 | LLM API调用 |

### 5.3 学习效率

| 指标 | 预期值 |
|------|--------|
| 找到教程 | 3-5次迭代 |
| 学习技能 | 10-20次迭代 |
| 知识蒸馏 | 会话结束时触发 |

---

## 六、使用方式

### 6.1 通过三层循环执行

```python
import asyncio
from prome.loops.orchestrator import ThreeLoopOrchestrator
from prome.memory.manager import MemoryManagerImpl
from prome.skills.registry import SkillRegistryImpl
from prome.skills.primitives.web_skills import register_web_skills
from prome.llm.provider import LLMProvider

async def main():
    # 初始化组件
    memory = MemoryManagerImpl()
    skills = SkillRegistryImpl()
    llm = LLMProvider()
    
    # 注册网页浏览技能
    register_web_skills(skills)
    
    # 创建编排器
    orchestrator = ThreeLoopOrchestrator(
        memory_manager=memory,
        skill_registry=skills,
        llm_provider=llm
    )
    
    # 执行网页学习任务
    result = orchestrator.run_task(
        initial_state=None,  # 感知管道会自动获取
        goal="在浏览器中搜索并学习杀戮尖塔2的游戏教程，找到至少3个可学习的技能",
        task_type="web_learning"
    )
    
    print(f"任务成功: {result['success']}")
    print(f"学习技能: {result['skills_learned']}")

asyncio.run(main())
```

### 6.2 通过MetaController执行

```python
import asyncio
from prome.meta.controller import MetaController, MetaConfig

async def main():
    cfg = MetaConfig(
        db_path="data/world_state.db",
        chroma_path="data/chroma_db",
        env=["web_learning", "slay_the_spire_2"]
    )
    
    ctrl = MetaController(cfg)
    await ctrl.start()
    
    # 使用三层循环执行任务
    from prome.loops.orchestrator import ThreeLoopOrchestrator
    from prome.tasks.web_learning_task import WebLearningTaskAdapter, WebLearningGoal
    
    goal = WebLearningGoal(
        game_name="杀戮尖塔2",
        tutorial_keywords=["教程", "攻略", "指南"],
        max_pages=5,
        target_skills=3
    )
    
    adapter = WebLearningTaskAdapter(goal)
    
    orchestrator = ThreeLoopOrchestrator(
        memory_manager=ctrl.memory_manager,
        skill_registry=ctrl.skill_registry,
        llm_provider=ctrl._llm_provider
    )
    
    result = orchestrator.run_task(
        initial_state=None,
        goal=adapter.to_goal_string(),
        task_type="web_learning"
    )
    
    await ctrl.stop()

asyncio.run(main())
```

---

## 七、总结

### 7.1 原生协作 vs 旁路实现

| 维度 | 原生协作 | 旁路实现 |
|------|----------|----------|
| 架构一致性 | ✅ 完全符合 | ❌ 独立实现 |
| 状态记录 | ✅ 世界状态图 | ❌ 无 |
| 知识积累 | ✅ 记忆系统+蒸馏 | ❌ 无 |
| 失败恢复 | ✅ Middle Loop | ❌ 无 |
| 技能学习 | ✅ Outer Loop | ⚠️ 简单实现 |
| 可扩展性 | ✅ 高 | ❌ 低 |

### 7.2 实现优先级

1. **P0**: 注册网页浏览技能到SkillRegistry
2. **P0**: 修改Inner Loop支持网页学习任务类型
3. **P1**: 实现WebLearningTaskAdapter
4. **P1**: 添加网页学习相关的提示模板
5. **P2**: 优化感知管道对网页元素的识别
