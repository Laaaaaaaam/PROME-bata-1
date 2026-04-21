# PROME 自主网页浏览学习游戏教学功能分析

## 一、当前能力评估

### 1.1 已有能力 ✅

| 能力 | 组件 | 说明 |
|------|------|------|
| 屏幕感知 | PerceptionPipeline | YOLO + OCR 识别屏幕内容 |
| 鼠标/键盘自动化 | Actor, MouseAutomation | 点击、输入、滚动 |
| 任务模板 | TemplateManager | `open_website`, `search_web` 模板 |
| LLM理解 | LLMProvider | 文本理解和生成 |
| 技能自我写入 | SkillSelfWriter | 自动生成新技能代码 |
| 知识蒸馏 | DistillationEngine | L0→L1→L2→L3 知识提炼 |
| 记忆系统 | MemoryManager | 知识存储和检索 |

### 1.2 缺失能力 ❌

| 能力 | 说明 | 重要性 |
|------|------|--------|
| 浏览器自动化 | Selenium/Playwright 集成 | 高 |
| 网页DOM解析 | 提取网页结构化内容 | 高 |
| 搜索引擎集成 | 自动搜索和结果解析 | 高 |
| 教学内容识别 | 识别游戏教程/攻略 | 中 |
| 知识转化 | 将教程转化为可执行技能 | 高 |

---

## 二、实现可行性分析

### 2.1 技术可行性：✅ 可实现

```
┌─────────────────────────────────────────────────────────────────┐
│                    自主学习游戏教学流程                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. 搜索阶段                                                    │
│     ┌──────────┐    ┌──────────┐    ┌──────────┐               │
│     │ 构建搜索 │ →  │ 调用搜索 │ →  │ 解析搜索 │               │
│     │ 查询词   │    │ 引擎API  │    │ 结果     │               │
│     └──────────┘    └──────────┘    └──────────┘               │
│                                                                 │
│  2. 浏览阶段                                                    │
│     ┌──────────┐    ┌──────────┐    ┌──────────┐               │
│     │ 打开网页 │ →  │ 提取内容 │ →  │ 识别教学 │               │
│     │          │    │ (DOM/OCR)│    │ 结构     │               │
│     └──────────┘    └──────────┘    └──────────┘               │
│                                                                 │
│  3. 学习阶段                                                    │
│     ┌──────────┐    ┌──────────┐    ┌──────────┐               │
│     │ LLM理解  │ →  │ 生成技能 │ →  │ 安全检查 │               │
│     │ 教程内容 │    │ 代码     │    │ + 注册   │               │
│     └──────────┘    └──────────┘    └──────────┘               │
│                                                                 │
│  4. 蒸馏阶段                                                    │
│     ┌──────────┐    ┌──────────┐    ┌──────────┐               │
│     │ 执行验证 │ →  │ 生成日志 │ →  │ 知识蒸馏 │               │
│     │ 新技能   │    │ (L0)     │    │ (L1-L3)  │               │
│     └──────────┘    └──────────┘    └──────────┘               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 现有架构支持

```python
# 已有的关键组件
class MetaController:
    async def _loop(self):
        # 感知 → 规划 → 执行 → 记录
        frame = await self.perception.process()  # ✅ 已有
        edge = await self.planner.select(...)    # ✅ 已有
        result = await self.actor.execute(edge)  # ✅ 已有
        await self.archivist.observe(...)        # ✅ 已有

class SkillSelfWriter:
    def generate_skill(self, hypothesis):        # ✅ 已有
        # 生成技能代码
        # 安全检查
        # 注册技能
```

---

## 三、实现方案

### 3.1 需要新增的模块

#### 模块1: 浏览器自动化 (`src/prome/browser/automation.py`)

```python
"""
浏览器自动化模块
使用Playwright实现网页浏览和交互
"""
import asyncio
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

try:
    from playwright.async_api import async_playwright, Browser, Page
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


@dataclass
class WebContent:
    url: str
    title: str
    text: str
    html: str
    links: List[Dict[str, str]]
    images: List[Dict[str, str]]


class BrowserAutomation:
    """浏览器自动化控制器"""
    
    def __init__(self, headless: bool = True):
        if not PLAYWRIGHT_AVAILABLE:
            raise ImportError("Playwright未安装，请运行: pip install playwright && playwright install")
        
        self.headless = headless
        self._browser: Optional[Browser] = None
        self._page: Optional[Page] = None
    
    async def start(self) -> None:
        """启动浏览器"""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=self.headless)
        self._page = await self._browser.new_page()
    
    async def navigate(self, url: str) -> WebContent:
        """导航到指定URL"""
        await self._page.goto(url, wait_until="networkidle")
        return await self._extract_content()
    
    async def search(self, query: str, engine: str = "google") -> List[Dict[str, str]]:
        """搜索引擎搜索"""
        search_urls = {
            "google": f"https://www.google.com/search?q={query}",
            "baidu": f"https://www.baidu.com/s?wd={query}",
            "bing": f"https://www.bing.com/search?q={query}",
        }
        
        url = search_urls.get(engine, search_urls["google"])
        await self._page.goto(url, wait_until="networkidle")
        
        # 提取搜索结果
        results = await self._page.evaluate("""
            () => {
                const items = [];
                document.querySelectorAll('a h3, .result a, .g a').forEach(el => {
                    const link = el.closest('a');
                    if (link && link.href) {
                        items.push({
                            title: el.textContent.trim(),
                            url: link.href
                        });
                    }
                });
                return items.slice(0, 10);
            }
        """)
        return results
    
    async def click(self, selector: str) -> bool:
        """点击元素"""
        try:
            await self._page.click(selector)
            return True
        except Exception:
            return False
    
    async def type_text(self, selector: str, text: str) -> bool:
        """输入文本"""
        try:
            await self._page.fill(selector, text)
            return True
        except Exception:
            return False
    
    async def screenshot(self) -> bytes:
        """截取屏幕"""
        return await self._page.screenshot()
    
    async def _extract_content(self) -> WebContent:
        """提取页面内容"""
        content = await self._page.evaluate("""
            () => {
                return {
                    title: document.title,
                    text: document.body.innerText,
                    html: document.body.innerHTML,
                    links: Array.from(document.querySelectorAll('a[href]')).map(a => ({
                        text: a.textContent.trim(),
                        href: a.href
                    })),
                    images: Array.from(document.querySelectorAll('img[src]')).map(img => ({
                        alt: img.alt,
                        src: img.src
                    }))
                };
            }
        """)
        
        return WebContent(
            url=self._page.url,
            title=content['title'],
            text=content['text'],
            html=content['html'],
            links=content['links'],
            images=content['images']
        )
    
    async def close(self) -> None:
        """关闭浏览器"""
        if self._browser:
            await self._browser.close()
```

#### 模块2: 游戏教学识别 (`src/prome/browser/tutorial_extractor.py`)

```python
"""
游戏教学内容提取器
从网页中识别和提取游戏教程/攻略内容
"""
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class TutorialStep:
    step_number: int
    title: str
    description: str
    actions: List[Dict[str, Any]]
    tips: List[str]


@dataclass
class GameTutorial:
    game_name: str
    tutorial_type: str  # "guide", "walkthrough", "tips", "controls"
    title: str
    steps: List[TutorialStep]
    source_url: str


class TutorialExtractor:
    """游戏教学提取器"""
    
    # 教学关键词模式
    TUTORIAL_PATTERNS = {
        "step": r"(?:步骤|Step|第\d+步|第\d+章)[:：]?\s*(.+)",
        "action": r"(?:点击|按下|输入|选择|移动|拖拽|滚动)[：:]\s*(.+)",
        "key": r"(?:按键|快捷键|热键)[：:]\s*(.+)",
        "tip": r"(?:提示|技巧|注意|Note|Tip)[：:]\s*(.+)",
    }
    
    # 游戏教学网站域名
    TUTORIAL_DOMAINS = [
        "bilibili.com", "zhihu.com", "tieba.baidu.com",
        "gamer.com.tw", "ign.com", "gamefaqs.com",
        "steamcommunity.com", "reddit.com"
    ]
    
    def extract(self, content: "WebContent") -> Optional[GameTutorial]:
        """从网页内容提取教学"""
        text = content.text
        
        # 检测是否为游戏教学内容
        if not self._is_tutorial_content(text):
            return None
        
        # 提取游戏名称
        game_name = self._extract_game_name(content.title, text)
        
        # 确定教学类型
        tutorial_type = self._detect_tutorial_type(text)
        
        # 提取步骤
        steps = self._extract_steps(text)
        
        return GameTutorial(
            game_name=game_name,
            tutorial_type=tutorial_type,
            title=content.title,
            steps=steps,
            source_url=content.url
        )
    
    def _is_tutorial_content(self, text: str) -> bool:
        """判断是否为教学内容"""
        indicators = [
            "教程", "攻略", "指南", "教学", " walkthrough",
            "tutorial", "guide", "how to", "步骤", "操作"
        ]
        text_lower = text.lower()
        return any(ind in text_lower for ind in indicators)
    
    def _extract_game_name(self, title: str, text: str) -> str:
        """提取游戏名称"""
        # 从标题提取
        patterns = [
            r"《(.+?)》",
            r"【(.+?)】",
            r"(.+?)攻略",
            r"(.+?)教程",
            r"(.+?)Guide",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, title)
            if match:
                return match.group(1)
        
        return "unknown_game"
    
    def _detect_tutorial_type(self, text: str) -> str:
        """检测教学类型"""
        text_lower = text.lower()
        
        if any(kw in text_lower for kw in ["操作", "控制", "control", "按键"]):
            return "controls"
        elif any(kw in text_lower for kw in ["流程", "通关", "walkthrough"]):
            return "walkthrough"
        elif any(kw in text_lower for kw in ["技巧", "提示", "tip", "技巧"]):
            return "tips"
        else:
            return "guide"
    
    def _extract_steps(self, text: str) -> List[TutorialStep]:
        """提取教学步骤"""
        steps = []
        
        # 按段落分割
        paragraphs = re.split(r'\n\s*\n', text)
        
        step_num = 0
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # 检测步骤标题
            step_match = re.search(self.TUTORIAL_PATTERNS["step"], para)
            if step_match:
                step_num += 1
                step = TutorialStep(
                    step_number=step_num,
                    title=step_match.group(1).strip(),
                    description=para,
                    actions=self._extract_actions(para),
                    tips=self._extract_tips(para)
                )
                steps.append(step)
        
        return steps
    
    def _extract_actions(self, text: str) -> List[Dict[str, Any]]:
        """提取动作指令"""
        actions = []
        
        for match in re.finditer(self.TUTORIAL_PATTERNS["action"], text):
            actions.append({
                "type": "action",
                "description": match.group(1).strip()
            })
        
        for match in re.finditer(self.TUTORIAL_PATTERNS["key"], text):
            actions.append({
                "type": "keypress",
                "keys": match.group(1).strip()
            })
        
        return actions
    
    def _extract_tips(self, text: str) -> List[str]:
        """提取提示"""
        tips = []
        for match in re.finditer(self.TUTORIAL_PATTERNS["tip"], text):
            tips.append(match.group(1).strip())
        return tips
```

#### 模块3: 教学转技能 (`src/prome/browser/skill_generator.py`)

```python
"""
教学转技能生成器
将游戏教学转化为可执行的技能代码
"""
from typing import Optional, Dict, Any, List
from ..skills.self_writer import SkillSelfWriter
from ..llm.provider import LLMProvider


class TutorialToSkillConverter:
    """教学转技能转换器"""
    
    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm = llm_provider
        self.skill_writer = SkillSelfWriter(llm_provider)
    
    async def convert(self, tutorial: "GameTutorial") -> List[Dict[str, Any]]:
        """将教学转换为技能列表"""
        skills = []
        
        for step in tutorial.steps:
            if not step.actions:
                continue
            
            skill_code = await self._generate_skill_code(
                tutorial.game_name,
                step,
                tutorial.tutorial_type
            )
            
            if skill_code:
                skills.append({
                    "skill_name": f"{tutorial.game_name}_{step.step_number}",
                    "code": skill_code,
                    "description": step.title,
                    "source": tutorial.source_url
                })
        
        return skills
    
    async def _generate_skill_code(
        self,
        game_name: str,
        step: "TutorialStep",
        tutorial_type: str
    ) -> Optional[str]:
        """生成技能代码"""
        
        prompt = f"""你是一个游戏自动化技能生成专家。请根据以下游戏教学步骤生成Python技能代码。

游戏名称: {game_name}
教学类型: {tutorial_type}
步骤标题: {step.title}
步骤描述: {step.description}
动作列表: {step.actions}
提示: {step.tips}

要求:
1. 函数名必须是 skill_func
2. 函数签名: def skill_func(**kwargs) -> dict
3. 返回值必须是字典，包含 success 字段
4. 使用 pyautogui 进行鼠标键盘操作
5. 禁止使用 os, subprocess, sys 等危险模块
6. 必须包含异常处理和重试机制
7. 只输出纯Python代码，不要markdown标记

请直接输出Python代码:"""

        if not self.llm:
            return self._template_skill(step)
        
        try:
            code = self.llm.generate(prompt)
            # 清理markdown标记
            import re
            code = re.sub(r'^```python\s*', '', code)
            code = re.sub(r'\s*```$', '', code)
            return code.strip()
        except Exception as e:
            return self._template_skill(step)
    
    def _template_skill(self, step: "TutorialStep") -> str:
        """使用模板生成技能代码"""
        actions_code = ""
        for action in step.actions:
            if action["type"] == "keypress":
                actions_code += f'    pyautogui.press("{action["keys"]}")\n'
            elif action["type"] == "action":
                actions_code += f'    # {action["description"]}\n'
        
        return f'''def skill_func(**kwargs) -> dict:
    import pyautogui
    import time
    
    try:
        # {step.title}
        # {step.description}
{actions_code}
        return {{"success": True, "step": "{step.step_number}"}}
    except Exception as e:
        return {{"success": False, "error": str(e)}}
'''
```

#### 模块4: 自主学习编排器 (`src/prome/browser/learning_orchestrator.py`)

```python
"""
自主学习编排器
协调整个网页浏览学习流程
"""
import asyncio
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from .automation import BrowserAutomation, WebContent
from .tutorial_extractor import TutorialExtractor, GameTutorial
from .skill_generator import TutorialToSkillConverter
from ..skills.registry import SkillRegistryImpl
from ..llm.provider import LLMProvider
from ..core.event_bus import UnifiedEventBus, EventType


@dataclass
class LearningResult:
    game_name: str
    tutorials_found: int
    skills_generated: int
    skills_registered: int
    source_urls: List[str]


class AutonomousLearningOrchestrator:
    """自主学习编排器"""
    
    def __init__(
        self,
        skill_registry: SkillRegistryImpl,
        llm_provider: Optional[LLMProvider] = None,
        event_bus: Optional[UnifiedEventBus] = None
    ):
        self.skill_registry = skill_registry
        self.llm = llm_provider
        self.event_bus = event_bus
        
        self.browser = BrowserAutomation(headless=False)
        self.extractor = TutorialExtractor()
        self.converter = TutorialToSkillConverter(llm_provider)
    
    async def learn_game(
        self,
        game_name: str,
        max_tutorials: int = 5
    ) -> LearningResult:
        """学习指定游戏的教程"""
        
        # 1. 启动浏览器
        await self.browser.start()
        
        try:
            # 2. 搜索游戏教程
            search_query = f"{game_name} 游戏教程 攻略"
            search_results = await self.browser.search(search_query, engine="baidu")
            
            # 3. 过滤教学网站
            tutorial_urls = self._filter_tutorial_urls(search_results)[:max_tutorials]
            
            tutorials: List[GameTutorial] = []
            all_skills: List[Dict[str, Any]] = []
            registered_count = 0
            
            # 4. 遍历每个教程
            for url_info in tutorial_urls:
                try:
                    # 打开网页
                    content = await self.browser.navigate(url_info["url"])
                    
                    # 提取教学
                    tutorial = self.extractor.extract(content)
                    if tutorial:
                        tutorials.append(tutorial)
                        
                        # 转换为技能
                        skills = await self.converter.convert(tutorial)
                        all_skills.extend(skills)
                        
                        # 注册技能
                        for skill in skills:
                            success = self.skill_registry.register_new_skill(
                                skill["skill_name"],
                                skill["code"],
                                skill["description"]
                            )
                            if success:
                                registered_count += 1
                                
                                # 发布技能学习事件
                                if self.event_bus:
                                    self.event_bus.publish_nowait(
                                        EventType.SKILL_LEARNED,
                                        {
                                            "skill_name": skill["skill_name"],
                                            "game_name": game_name,
                                            "source_url": skill["source"]
                                        }
                                    )
                    
                    # 避免请求过快
                    await asyncio.sleep(2)
                    
                except Exception as e:
                    continue
            
            return LearningResult(
                game_name=game_name,
                tutorials_found=len(tutorials),
                skills_generated=len(all_skills),
                skills_registered=registered_count,
                source_urls=[t.source_url for t in tutorials]
            )
            
        finally:
            await self.browser.close()
    
    def _filter_tutorial_urls(self, results: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """过滤教学相关URL"""
        filtered = []
        
        for result in results:
            url = result.get("url", "")
            title = result.get("title", "")
            
            # 过滤掉广告和不相关链接
            if any(x in url for x in ["ad.", "ads.", "promo"]):
                continue
            
            # 优先选择教学网站
            if any(domain in url for domain in self.extractor.TUTORIAL_DOMAINS):
                filtered.insert(0, result)
            else:
                filtered.append(result)
        
        return filtered
```

---

## 四、集成到现有系统

### 4.1 修改 MetaController

```python
# src/prome/meta/controller.py 添加

from ..browser.learning_orchestrator import AutonomousLearningOrchestrator

class MetaController:
    def __init__(self, cfg: MetaConfig):
        # ... 现有代码 ...
        self._learning_orchestrator: Optional[AutonomousLearningOrchestrator] = None
    
    async def start(self):
        # ... 现有代码 ...
        
        # 初始化自主学习编排器
        self._learning_orchestrator = AutonomousLearningOrchestrator(
            skill_registry=self.skill_registry,
            llm_provider=self._llm_client,
            event_bus=self._event_bus
        )
    
    async def learn_from_web(self, game_name: str) -> Dict[str, Any]:
        """从网页学习游戏教程"""
        if not self._learning_orchestrator:
            return {"success": False, "error": "Learning orchestrator not initialized"}
        
        result = await self._learning_orchestrator.learn_game(game_name)
        
        return {
            "success": True,
            "game_name": result.game_name,
            "tutorials_found": result.tutorials_found,
            "skills_generated": result.skills_generated,
            "skills_registered": result.skills_registered,
            "source_urls": result.source_urls
        }
```

### 4.2 添加新的任务模板

```python
# src/prome/agent_app/input/templates.py 添加

DEFAULT_TEMPLATES = [
    # ... 现有模板 ...
    
    TaskTemplate(
        template_id="learn_game_tutorial",
        name="学习游戏教程",
        description="从网页搜索并学习指定游戏的教程",
        category="learning",
        goal_template="学习 {game_name} 的游戏教程",
        parameters={
            "game_name": {"type": "string", "description": "游戏名称", "required": True},
            "max_tutorials": {"type": "integer", "description": "最大教程数", "default": 5},
        },
        default_context={"action": "web_learning"},
        example_usage="learn_game_tutorial --game_name=原神 --max_tutorials=3",
    ),
]
```

---

## 五、使用示例

```python
import asyncio
from prome.meta.controller import MetaController, MetaConfig

async def main():
    cfg = MetaConfig(
        db_path="data/world_state.db",
        chroma_path="data/chroma_db",
        env=["web_learning"]
    )
    
    ctrl = MetaController(cfg)
    await ctrl.start()
    
    # 自主学习游戏教程
    result = await ctrl.learn_from_web("原神")
    
    print(f"找到教程: {result['tutorials_found']}")
    print(f"生成技能: {result['skills_generated']}")
    print(f"注册技能: {result['skills_registered']}")
    
    await ctrl.stop()

asyncio.run(main())
```

---

## 六、实现优先级

| 优先级 | 模块 | 工作量 | 依赖 |
|--------|------|--------|------|
| P0 | 浏览器自动化 | 2天 | Playwright |
| P0 | 教学内容提取 | 2天 | 无 |
| P1 | 教学转技能 | 2天 | LLM |
| P1 | 学习编排器 | 1天 | 上述模块 |
| P2 | 集成测试 | 1天 | 所有模块 |

---

## 七、结论

**可以实现**，但需要新增以下模块：

1. ✅ 浏览器自动化模块 (Playwright)
2. ✅ 游戏教学提取器
3. ✅ 教学转技能转换器
4. ✅ 自主学习编排器

**预计开发时间**: 约1周

**关键依赖**:
- `pip install playwright && playwright install`
- LLM API (用于理解和生成)
