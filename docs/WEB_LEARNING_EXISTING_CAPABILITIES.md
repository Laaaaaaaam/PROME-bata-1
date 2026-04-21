# PROME 网页学习功能 - 现有能力实现方案

## 一、重新评估：现有能力足够 ✅

### 1.1 核心发现

**不需要**额外集成Playwright/Selenium，现有能力已足够：

| 功能 | 原方案 | 现有方案 | 可行性 |
|------|--------|----------|--------|
| 浏览器自动化 | Playwright API | Actor + MouseAutomation | ✅ 可行 |
| 网页内容提取 | DOM解析 | OCR (PaddleOCR) | ✅ 可行 |
| 教学识别转化 | 专用提取器 | LLM理解 + SkillSelfWriter | ✅ 可行 |

---

## 二、现有能力实现方案

### 2.1 浏览器自动化 → 模拟键鼠

```python
# 现有组件
class Actor:
    """执行者 - 已有鼠标键盘自动化能力"""
    
    async def execute(self, edge):
        # 已支持：click, type, scroll, wait
        action = edge.action
        if action.type == "click":
            self.mouse.click(action.x, action.y)
        elif action.type == "type":
            self.mouse.type_text(action.text)
```

**实现浏览器操作**：

| 操作 | 实现方式 |
|------|----------|
| 打开浏览器 | Win键 → 输入"chrome" → Enter |
| 输入URL | Ctrl+L → 输入URL → Enter |
| 搜索 | 点击搜索框 → 输入关键词 → Enter |
| 滚动页面 | 滚轮或PageDown |
| 点击链接 | OCR识别位置 → 点击坐标 |

### 2.2 网页内容提取 → OCR

```python
# 现有组件
class PerceptionPipeline:
    """感知管道 - 已有YOLO + OCR能力"""
    
    async def process(self, region=None) -> FrameResult:
        # 1. 截屏
        img = await self._capture(region)
        
        # 2. YOLO检测UI元素
        elements = await self._detect_elements(img)
        
        # 3. OCR识别文字
        texts = await self._ocr(img)
        
        return FrameResult(elements=elements, texts=texts)
```

**提取网页内容**：

```
┌─────────────────────────────────────────────────────────────────┐
│                    网页内容提取流程                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. 截屏                                                        │
│     ScreenCapture.capture() → 图像                              │
│                                                                 │
│  2. OCR识别                                                     │
│     PaddleOCR.process(图像) → 文字列表                          │
│     [                                                          │
│       "原神新手攻略",                                           │
│       "第一章：角色选择",                                       │
│       "点击开始游戏...",                                        │
│       ...                                                       │
│     ]                                                           │
│                                                                 │
│  3. 元素定位                                                    │
│     YOLO检测 → 按钮位置、输入框位置                             │
│                                                                 │
│  4. 结构化                                                      │
│     LLM理解 → 提取教学步骤                                      │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 2.3 教学识别转化 → LLM + SkillSelfWriter

```python
# 现有组件
class LLMProvider:
    """LLM提供者 - 已有文本理解能力"""

class SkillSelfWriter:
    """技能自我写入器 - 已有代码生成能力"""
    
    def generate_skill(self, hypothesis):
        # 1. LLM生成代码
        # 2. 安全检查
        # 3. 注册技能
```

---

## 三、完整实现流程

### 3.1 基于现有能力的网页学习流程

```mermaid
graph TB
    subgraph 感知层
        A[ScreenCapture<br/>截屏] --> B[PaddleOCR<br/>文字识别]
        A --> C[YOLO<br/>元素检测]
    end
    
    subgraph 执行层
        D[Actor<br/>键鼠模拟]
        E[MouseAutomation<br/>点击/输入]
    end
    
    subgraph 理解层
        F[LLMProvider<br/>文本理解]
        G[SkillSelfWriter<br/>代码生成]
    end
    
    subgraph 存储层
        H[MemoryManager<br/>记忆存储]
        I[DistillationEngine<br/>知识蒸馏]
    end
    
    B --> F
    C --> D
    D --> E
    F --> G
    G --> H
    H --> I
```

### 3.2 实现代码

```python
"""
基于现有能力的网页学习模块
无需额外依赖，使用Actor + OCR + LLM实现
"""
import asyncio
import time
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from ..brains.actor import Actor
from ..perception.pipeline import PerceptionPipeline
from ..llm.provider import LLMProvider
from ..skills.self_writer import SkillSelfWriter
from ..skills.registry import SkillRegistryImpl
from ..core.schemas import Hypothesis


@dataclass
class WebText:
    content: str
    position: tuple  # (x, y, w, h)
    confidence: float


@dataclass
class TutorialStep:
    step_number: int
    instruction: str
    actions: List[str]


class WebLearningWithExistingCapabilities:
    """
    使用现有能力实现网页学习
    - Actor: 模拟键鼠操作浏览器
    - PerceptionPipeline: OCR识别网页内容
    - LLMProvider: 理解教学内容
    - SkillSelfWriter: 生成技能代码
    """
    
    def __init__(
        self,
        actor: Actor,
        perception: PerceptionPipeline,
        llm: LLMProvider,
        skill_writer: SkillSelfWriter,
        skill_registry: SkillRegistryImpl
    ):
        self.actor = actor
        self.perception = perception
        self.llm = llm
        self.skill_writer = skill_writer
        self.skill_registry = skill_registry
    
    async def open_browser(self) -> bool:
        """打开浏览器"""
        import pyautogui
        
        pyautogui.hotkey('win')
        await asyncio.sleep(0.5)
        pyautogui.write('chrome')
        await asyncio.sleep(0.5)
        pyautogui.press('enter')
        await asyncio.sleep(2)
        
        return True
    
    async def navigate_to_url(self, url: str) -> bool:
        """导航到URL"""
        import pyautogui
        
        pyautogui.hotkey('ctrl', 'l')
        await asyncio.sleep(0.3)
        pyautogui.write(url, interval=0.05)
        await asyncio.sleep(0.3)
        pyautogui.press('enter')
        await asyncio.sleep(2)
        
        return True
    
    async def search(self, query: str, engine: str = "baidu") -> bool:
        """搜索引擎搜索"""
        search_urls = {
            "baidu": "https://www.baidu.com",
            "google": "https://www.google.com",
            "bing": "https://www.bing.com"
        }
        
        url = search_urls.get(engine, search_urls["baidu"])
        await self.navigate_to_url(url)
        
        import pyautogui
        
        pyautogui.write(query, interval=0.05)
        await asyncio.sleep(0.3)
        pyautogui.press('enter')
        await asyncio.sleep(2)
        
        return True
    
    async def extract_page_content(self) -> List[WebText]:
        """提取页面内容（OCR）"""
        frame = await self.perception.process()
        
        web_texts = []
        for element in frame.elements:
            if element.name:  # OCR识别的文字
                web_texts.append(WebText(
                    content=element.name,
                    position=element.position,
                    confidence=1.0
                ))
        
        return web_texts
    
    async def scroll_page(self, direction: str = "down", amount: int = 3) -> None:
        """滚动页面"""
        import pyautogui
        
        for _ in range(amount):
            if direction == "down":
                pyautogui.press('pagedown')
            else:
                pyautogui.press('pageup')
            await asyncio.sleep(0.5)
    
    async def click_text(self, text: str) -> bool:
        """点击包含指定文字的区域"""
        web_texts = await self.extract_page_content()
        
        for wt in web_texts:
            if text.lower() in wt.content.lower():
                x = wt.position[0] + wt.position[2] // 2
                y = wt.position[1] + wt.position[3] // 2
                
                import pyautogui
                pyautogui.click(x, y)
                await asyncio.sleep(1)
                return True
        
        return False
    
    async def extract_tutorial(self, content: str) -> List[TutorialStep]:
        """使用LLM提取教学步骤"""
        
        prompt = f"""请从以下网页内容中提取游戏教学步骤。

网页内容:
{content}

要求:
1. 识别出所有操作步骤
2. 每个步骤包含：步骤编号、指令描述、具体操作
3. 以JSON格式返回

返回格式示例:
{{
    "steps": [
        {{
            "step_number": 1,
            "instruction": "打开游戏设置",
            "actions": ["点击设置按钮", "选择画面选项"]
        }}
    ]
}}

请直接返回JSON:"""

        response = self.llm.generate(prompt)
        
        import json
        import re
        
        try:
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
                return [
                    TutorialStep(**step)
                    for step in data.get("steps", [])
                ]
        except Exception:
            pass
        
        return []
    
    async def tutorial_to_skill(
        self,
        game_name: str,
        step: TutorialStep
    ) -> Optional[str]:
        """将教学步骤转换为技能代码"""
        
        hypothesis = Hypothesis(
            hypothesis_id=f"web_learn_{game_name}_{step.step_number}",
            problem_statement=f"游戏 {game_name} 的第 {step.step_number} 步操作",
            proposed_solution=step.instruction,
            expected_improvement=f"自动执行: {step.instruction}",
            validation_criteria=["执行成功", "无错误"],
            priority=1.0
        )
        
        skill_name, code, meta = self.skill_writer.generate_skill(
            hypothesis,
            use_llm=True
        )
        
        if skill_name and code:
            success = self.skill_writer.register_skill(
                skill_name,
                code,
                f"{game_name} - {step.instruction}",
                self.skill_registry
            )
            if success:
                return skill_name
        
        return None
    
    async def learn_from_web(
        self,
        game_name: str,
        max_pages: int = 3
    ) -> Dict[str, Any]:
        """
        完整的网页学习流程
        
        Args:
            game_name: 游戏名称
            max_pages: 最多浏览的页面数
            
        Returns:
            学习结果
        """
        results = {
            "game_name": game_name,
            "pages_visited": 0,
            "tutorials_found": [],
            "skills_generated": [],
            "success": False
        }
        
        try:
            # 1. 打开浏览器
            await self.open_browser()
            
            # 2. 搜索游戏教程
            search_query = f"{game_name} 游戏教程 攻略"
            await self.search(search_query)
            
            # 3. 遍历搜索结果
            for page in range(max_pages):
                # 提取当前页面内容
                web_texts = await self.extract_page_content()
                content = "\n".join([wt.content for wt in web_texts])
                
                # 识别教程链接
                tutorial_keywords = ["教程", "攻略", "指南", "教学", "tutorial"]
                for wt in web_texts:
                    if any(kw in wt.content for kw in tutorial_keywords):
                        # 点击链接
                        if await self.click_text(wt.content):
                            await asyncio.sleep(2)
                            
                            # 提取教程内容
                            page_texts = await self.extract_page_content()
                            page_content = "\n".join([t.content for t in page_texts])
                            
                            # LLM提取教学步骤
                            steps = await self.extract_tutorial(page_content)
                            
                            if steps:
                                results["tutorials_found"].append({
                                    "url": "clicked_link",
                                    "steps_count": len(steps)
                                })
                                
                                # 转换为技能
                                for step in steps:
                                    skill_name = await self.tutorial_to_skill(
                                        game_name, step
                                    )
                                    if skill_name:
                                        results["skills_generated"].append(skill_name)
                            
                            results["pages_visited"] += 1
                            
                            # 返回搜索结果页
                            import pyautogui
                            pyautogui.hotkey('alt', 'left')
                            await asyncio.sleep(1)
                            break
                
                # 滚动查看更多结果
                await self.scroll_page("down", 1)
            
            results["success"] = True
            
        except Exception as e:
            results["error"] = str(e)
        
        return results
```

---

## 四、方案对比

### 4.1 现有能力方案 vs Playwright方案

| 维度 | 现有能力方案 | Playwright方案 |
|------|-------------|---------------|
| **依赖** | 无额外依赖 | 需安装Playwright |
| **实现复杂度** | 低（已有组件） | 中（新模块） |
| **准确性** | 中（依赖OCR） | 高（DOM解析） |
| **速度** | 中（需要等待渲染） | 快（直接操作） |
| **适应性** | 高（任何应用） | 低（仅浏览器） |
| **维护成本** | 低 | 中 |

### 4.2 选择建议

| 场景 | 推荐方案 |
|------|----------|
| 快速原型验证 | ✅ 现有能力方案 |
| 生产环境高精度需求 | Playwright方案 |
| 需要跨应用操作 | ✅ 现有能力方案 |
| 仅浏览器自动化 | Playwright方案 |

---

## 五、结论

### 5.1 核心发现

**现有能力完全足够实现网页学习功能！**

```
┌─────────────────────────────────────────────────────────────────┐
│                    现有能力映射                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  浏览器自动化 ←── Actor + MouseAutomation (已有)                │
│       ↓                                                         │
│  网页内容提取 ←── PerceptionPipeline + OCR (已有)               │
│       ↓                                                         │
│  教学识别转化 ←── LLMProvider + SkillSelfWriter (已有)          │
│       ↓                                                         │
│  知识存储蒸馏 ←── MemoryManager + DistillationEngine (已有)     │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 5.2 优势

1. **零额外依赖**: 不需要安装Playwright/Selenium
2. **统一架构**: 使用相同的三脑架构处理所有任务
3. **跨应用能力**: 同一套代码适用于浏览器、游戏、桌面应用
4. **已有验证**: Actor和PerceptionPipeline已经过测试

### 5.3 局限

1. **OCR准确性**: 依赖OCR识别文字，可能有误识别
2. **布局理解**: 无法获取DOM结构，难以理解页面布局
3. **动态内容**: 对JavaScript渲染的动态内容处理较慢

### 5.4 建议

**优先使用现有能力方案**，因为：
- 开发成本最低
- 与现有架构完美融合
- 可随时升级到Playwright方案
