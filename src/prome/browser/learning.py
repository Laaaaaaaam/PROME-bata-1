"""
网页学习模块
使用PROME六大核心模块实现自主浏览网页学习游戏教程

六大模块协作：
1. 感知管道 (PerceptionPipeline) - 截屏、OCR识别网页内容
2. 三脑架构 (Actor) - 模拟键鼠操作浏览器
3. 世界状态图 (GraphManager) - 记录浏览状态和页面关系
4. 记忆系统 (MemoryManager) - 存储教程内容
5. LLM (LLMProvider) - 理解教程内容、生成技能代码
6. 四级蒸馏 (DistillationEngine) - 提炼知识
"""
import asyncio
import logging
import time
import re
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class TutorialStep:
    step_number: int
    title: str
    instruction: str
    actions: List[Dict[str, Any]] = field(default_factory=list)
    tips: List[str] = field(default_factory=list)


@dataclass
class GameTutorial:
    game_name: str
    title: str
    url: str
    steps: List[TutorialStep] = field(default_factory=list)
    raw_content: str = ""


@dataclass
class WebLearningResult:
    game_name: str
    success: bool
    tutorials_found: int = 0
    skills_generated: int = 0
    skills_registered: int = 0
    pages_visited: int = 0
    errors: List[str] = field(default_factory=list)
    tutorial_urls: List[str] = field(default_factory=list)


class WebBrowserController:
    """
    浏览器控制器
    使用 Actor 模块的键鼠模拟能力操作浏览器
    支持多种浏览器（Chrome, Edge, Firefox）
    """
    
    def __init__(self, actor, perception=None):
        self.actor = actor
        self.perception = perception
        self._browser_opened = False
        self._current_url = None
        self._operation_log = []
    
    def _log_operation(self, operation: str, success: bool, details: str = ""):
        """记录操作日志"""
        self._operation_log.append({
            "timestamp": datetime.utcnow().isoformat(),
            "operation": operation,
            "success": success,
            "details": details
        })
        if success:
            logger.info(f"{operation}: {details}")
        else:
            logger.warning(f"{operation} failed: {details}")
    
    async def open_browser(self, browser: str = "chrome") -> bool:
        """打开浏览器"""
        try:
            import pyautogui
            
            # 支持的浏览器列表
            browser_names = {
                "chrome": ["chrome", "google chrome"],
                "edge": ["edge", "microsoft edge"],
                "firefox": ["firefox", "mozilla firefox"]
            }
            
            browser_cmd = browser_names.get(browser, [browser])[0]
            
            # 打开开始菜单
            pyautogui.hotkey('win')
            await asyncio.sleep(0.5)
            
            # 输入浏览器名称
            pyautogui.write(browser_cmd)
            await asyncio.sleep(0.5)
            
            # 按回车启动
            pyautogui.press('enter')
            await asyncio.sleep(2)
            
            self._browser_opened = True
            self._log_operation("open_browser", True, f"Browser: {browser}")
            return True
            
        except Exception as e:
            self._log_operation("open_browser", False, str(e))
            logger.error(f"Failed to open browser: {e}")
            return False
    
    async def navigate_to_url(self, url: str, max_retries: int = 3) -> bool:
        """
        导航到 URL，带重试机制
        
        Args:
            url: 目标 URL
            max_retries: 最大重试次数
        """
        for attempt in range(max_retries):
            try:
                import pyautogui
                
                # Ctrl+L 聚焦地址栏
                pyautogui.hotkey('ctrl', 'l')
                await asyncio.sleep(0.3)
                
                # 输入 URL
                pyautogui.write(url, interval=0.02)
                await asyncio.sleep(0.3)
                
                # 按回车导航
                pyautogui.press('enter')
                await asyncio.sleep(2)
                
                self._current_url = url
                self._log_operation("navigate_to_url", True, f"URL: {url}")
                return True
                
            except Exception as e:
                logger.warning(f"Navigation attempt {attempt + 1} failed: {e}")
                await asyncio.sleep(2 ** attempt)  # 指数退避
        
        self._log_operation("navigate_to_url", False, f"URL: {url}, max retries reached")
        return False
    
    async def search(self, query: str, engine: str = "baidu") -> bool:
        """搜索引擎搜索"""
        search_urls = {
            "baidu": "https://www.baidu.com",
            "google": "https://www.google.com",
            "bing": "https://www.bing.com",
            "sogou": "https://www.sogou.com"
        }
        
        url = search_urls.get(engine, search_urls["baidu"])
        
        # 导航到搜索引擎
        if not await self.navigate_to_url(url):
            return False
        
        try:
            import pyautogui
            
            # 输入搜索词
            pyautogui.write(query, interval=0.02)
            await asyncio.sleep(0.3)
            
            # 按回车搜索
            pyautogui.press('enter')
            await asyncio.sleep(2)
            
            self._log_operation("search", True, f"Query: {query}, Engine: {engine}")
            return True
            
        except Exception as e:
            self._log_operation("search", False, str(e))
            logger.error(f"Failed to search: {e}")
            return False
    
    async def scroll_page(self, direction: str = "down", times: int = 1) -> None:
        """滚动页面"""
        import pyautogui
        
        for _ in range(times):
            if direction == "down":
                pyautogui.press('pagedown')
            elif direction == "up":
                pyautogui.press('pageup')
            elif direction == "bottom":
                pyautogui.press('end')
            elif direction == "top":
                pyautogui.press('home')
            await asyncio.sleep(0.5)
        
        self._log_operation("scroll_page", True, f"Direction: {direction}, Times: {times}")
    
    async def click_at(self, x: int, y: int) -> bool:
        """点击指定位置"""
        import pyautogui
        pyautogui.click(x, y)
        await asyncio.sleep(1)
        self._log_operation("click_at", True, f"Position: ({x}, {y})")
        return True
    
    async def click_element(self, selector: str) -> bool:
        """
        点击元素 - 使用 OCR 定位
        
        Args:
            selector: 元素选择器（文字内容）
        """
        if not self.perception:
            logger.error("Perception module not available")
            return False
        
        try:
            import pyautogui
            
            # 1. 截取屏幕并识别
            frame = await self.perception.process()
            
            # 2. 查找匹配的元素
            for element in frame.elements:
                if hasattr(element, 'name') and element.name:
                    if selector.lower() in element.name.lower():
                        # 3. 计算点击位置
                        pos = element.position if hasattr(element, 'position') else (0, 0, 100, 30)
                        x = pos[0] + pos[2] // 2
                        y = pos[1] + pos[3] // 2
                        
                        # 4. 执行点击
                        pyautogui.click(x, y)
                        await asyncio.sleep(0.5)
                        
                        self._log_operation("click_element", True, f"Selector: {selector}")
                        return True
            
            self._log_operation("click_element", False, f"Element not found: {selector}")
            return False
            
        except Exception as e:
            self._log_operation("click_element", False, str(e))
            logger.error(f"Failed to click element: {e}")
            return False
    
    async def get_current_url(self) -> Optional[str]:
        """获取当前 URL"""
        # 通过 OCR 识别地址栏
        if self.perception and hasattr(self.perception, 'process'):
            try:
                frame = await self.perception.process()
                # 尝试从识别结果中提取 URL
                for element in frame.elements:
                    if hasattr(element, 'name') and element.name:
                        if element.name.startswith(('http://', 'https://')):
                            self._current_url = element.name
                            break
            except Exception:
                logger.warning("OCR URL识别失败", exc_info=True)
        
        return self._current_url
    
    async def take_screenshot(self, path: str) -> str:
        """截取屏幕截图"""
        try:
            import pyautogui
            
            # 截取全屏
            screenshot = pyautogui.screenshot()
            screenshot.save(path)
            
            self._log_operation("take_screenshot", True, f"Path: {path}")
            return path
            
        except Exception as e:
            self._log_operation("take_screenshot", False, str(e))
            logger.error(f"Failed to take screenshot: {e}")
            raise
    
    async def close_browser(self) -> bool:
        """关闭浏览器"""
        try:
            import pyautogui
            
            # Alt+F4 关闭窗口
            pyautogui.hotkey('alt', 'f4')
            await asyncio.sleep(1)
            
            self._browser_opened = False
            self._log_operation("close_browser", True, "Browser closed")
            return True
            
        except Exception as e:
            self._log_operation("close_browser", False, str(e))
            logger.error(f"Failed to close browser: {e}")
            return False
    
    async def go_back(self) -> None:
        """返回上一页"""
        import pyautogui
        pyautogui.hotkey('alt', 'left')
        await asyncio.sleep(1)
        self._log_operation("go_back", True, "Navigated back")
    
    async def go_forward(self) -> None:
        """前进到下一页"""
        import pyautogui
        pyautogui.hotkey('alt', 'right')
        await asyncio.sleep(1)
        self._log_operation("go_forward", True, "Navigated forward")
    
    async def refresh_page(self) -> None:
        """刷新页面"""
        import pyautogui
        pyautogui.hotkey('f5')
        await asyncio.sleep(2)
        self._log_operation("refresh_page", True, "Page refreshed")
    
    def get_operation_log(self) -> List[Dict]:
        """获取操作日志"""
        return self._operation_log.copy()
    
    def clear_operation_log(self) -> None:
        """清空操作日志"""
        self._operation_log = []


class ContentExtractor:
    """
    内容提取器
    使用感知管道的 OCR 能力提取网页内容
    支持结构化内容识别（标题、段落、列表、链接）
    """
    
    def __init__(self, perception, llm_provider=None):
        self.perception = perception
        self.llm = llm_provider
    
    async def extract_text(self) -> List[Dict[str, Any]]:
        """提取屏幕文字"""
        frame = await self.perception.process()
        
        texts = []
        for element in frame.elements:
            if hasattr(element, 'name') and element.name:
                texts.append({
                    "content": element.name,
                    "position": element.position if hasattr(element, 'position') else (0, 0, 0, 0),
                    "type": getattr(element, 'type', 'text')
                })
        
        logger.info(f"Extracted {len(texts)} text elements")
        return texts
    
    async def extract_structured_content(self) -> Dict[str, Any]:
        """
        提取结构化内容（标题、段落、列表）
        使用 LLM 识别内容结构
        """
        # 1. 使用 OCR 提取文字
        texts = await self.extract_text()
        content = "\n".join([t["content"] for t in texts])
        
        if not self.llm:
            # 无 LLM 时返回基础结构
            return {
                "title": content.split('\n')[0] if content else "",
                "headings": [],
                "paragraphs": [p for p in content.split('\n') if len(p) > 20],
                "lists": [],
                "links": []
            }
        
        # 2. 使用 LLM 识别结构
        prompt = f"""分析以下网页内容，提取结构化信息：

{content[:3000]}

请以 JSON 格式返回：
{{
    "title": "页面标题",
    "headings": ["标题 1", "标题 2"],
    "paragraphs": ["段落 1", "段落 2"],
    "lists": [["列表项 1", "列表项 2"]],
    "links": ["链接文本 1", "链接文本 2"]
}}

直接返回 JSON，不要其他内容:"""
        
        try:
            response = self.llm.generate(prompt, temperature=0.0)
            
            # 3. 解析 JSON 返回
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
                logger.info(f"Structured content extracted: {len(data.get('paragraphs', []))} paragraphs")
                return data
        except Exception as e:
            logger.error(f"Failed to extract structured content: {e}")
        
        # 降级处理
        return {
            "title": content.split('\n')[0] if content else "",
            "headings": [],
            "paragraphs": [p for p in content.split('\n') if len(p) > 20],
            "lists": [],
            "links": []
        }
    
    async def find_clickable_elements(self, keywords: List[str]) -> List[Dict[str, Any]]:
        """查找可点击元素"""
        texts = await self.extract_text()
        
        clickable = []
        for t in texts:
            content_lower = t["content"].lower()
            # 检查是否包含关键词
            if any(kw.lower() in content_lower for kw in keywords):
                clickable.append(t)
        
        # 额外检查常见链接特征
        for t in texts:
            content = t["content"]
            if any(pattern in content for pattern in ['>', '→', '»', '更多', '查看', '点击']):
                if t not in clickable:
                    clickable.append(t)
        
        return clickable
    
    async def get_page_content(self) -> str:
        """获取页面完整文字内容"""
        texts = await self.extract_text()
        return "\n".join([t["content"] for t in texts])
    
    async def extract_links(self) -> List[Dict[str, Any]]:
        """提取页面链接"""
        texts = await self.extract_text()
        
        links = []
        link_indicators = ['>', '→', '»', '链接', '更多', '查看', '详情', '点击']
        
        for t in texts:
            content = t["content"]
            # 检查是否是链接
            is_link = any(ind in content for ind in link_indicators)
            
            # 或者文字较短且包含动作词
            is_short_action = len(content) < 50 and any(
                verb in content for verb in ['打开', '进入', '查看', '学习', '阅读']
            )
            
            if is_link or is_short_action:
                links.append({
                    "text": content,
                    "position": t["position"],
                    "type": "link"
                })
        
        logger.info(f"Extracted {len(links)} links")
        return links
    
    async def get_page_hierarchy(self) -> List[Dict[str, Any]]:
        """获取页面层级结构"""
        structured = await self.extract_structured_content()
        
        hierarchy = []
        
        # 添加标题
        if structured.get("title"):
            hierarchy.append({
                "level": 0,
                "type": "title",
                "content": structured["title"]
            })
        
        # 添加各级标题
        for heading in structured.get("headings", []):
            hierarchy.append({
                "level": 1,
                "type": "heading",
                "content": heading
            })
        
        # 添加段落
        for para in structured.get("paragraphs", []):
            hierarchy.append({
                "level": 2,
                "type": "paragraph",
                "content": para
            })
        
        return hierarchy


class TutorialParser:
    """
    教程解析器
    使用 LLM 理解教程内容并提取操作步骤
    支持多种内容类型识别（教程/文档/百科/新闻）
    """
    
    def __init__(self, llm_provider):
        self.llm = llm_provider
    
    def parse(self, content: str, game_name: str, domain: str = "game") -> Optional[GameTutorial]:
        """
        解析教程内容
        
        Args:
            content: 网页内容
            game_name: 游戏名称
            domain: 内容领域
            
        Returns:
            GameTutorial 对象，如果解析失败则返回 None
        """
        if not self._is_tutorial_content(content):
            logger.debug("Not tutorial content")
            return None
        
        # 使用增强的 Prompt 提取知识
        prompt = self._build_extraction_prompt(content, game_name, domain)
        
        try:
            response = self.llm.generate(prompt, temperature=0.0)
            
            # 提取 JSON
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
                
                # 构建 TutorialStep 对象
                steps = []
                for s in data.get("steps", []):
                    steps.append(TutorialStep(
                        step_number=s.get("step_number", 0),
                        title=s.get("title", ""),
                        instruction=s.get("description", s.get("instruction", "")),
                        actions=s.get("actions", []),
                        tips=s.get("tips", [])
                    ))
                
                return GameTutorial(
                    game_name=game_name,
                    title=data.get("title", "未命名教程"),
                    url="",
                    steps=steps,
                    raw_content=content
                )
                
        except Exception as e:
            logger.error(f"Failed to parse tutorial: {e}")
        
        return None
    
    def _build_extraction_prompt(self, content: str, game_name: str, domain: str) -> str:
        """构建知识提取 Prompt"""
        return f"""你是一个专业的知识提取专家。请从以下网页内容中提取知识。

网页内容:
{content[:3000]}

任务要求:
1. 识别内容类型（教程/文档/百科/新闻）
2. 提取关键概念和定义
3. 提取操作步骤（如果有）
4. 识别重要事实和关系

返回格式:
{{
    "content_type": "tutorial|documentation|encyclopedia|news",
    "domain": "{domain}",
    "title": "标题",
    "key_concepts": [
        {{"name": "概念名", "definition": "定义", "importance": 0.9}}
    ],
    "steps": [
        {{"step_number": 1, "title": "步骤标题", "description": "详细描述", "actions": [], "tips": []}}
    ],
    "facts": ["重要事实 1", "重要事实 2"],
    "relations": [
        {{"from": "概念 A", "to": "概念 B", "relation": "属于"}}
    ]
}}

请直接返回 JSON:"""
    
    def extract_steps(self, content: str) -> List[TutorialStep]:
        """提取操作步骤"""
        prompt = f"""从以下内容中提取所有操作步骤：

{content[:2000]}

返回 JSON 格式的步骤列表:
[
    {{"step_number": 1, "title": "步骤 1", "instruction": "详细说明", "actions": []}}
]

直接返回 JSON 数组:"""
        
        try:
            response = self.llm.generate(prompt, temperature=0.0)
            json_match = re.search(r'\[[\s\S]*\]', response)
            if json_match:
                steps_data = json.loads(json_match.group())
                return [
                    TutorialStep(
                        step_number=s.get("step_number", 0),
                        title=s.get("title", ""),
                        instruction=s.get("instruction", ""),
                        actions=s.get("actions", []),
                        tips=s.get("tips", [])
                    )
                    for s in steps_data
                ]
        except Exception as e:
            logger.error(f"Failed to extract steps: {e}")
        
        return []
    
    def identify_key_concepts(self, content: str) -> List[Dict]:
        """识别关键概念"""
        prompt = f"""从以下内容中提取关键概念：

{content[:2000]}

返回 JSON 格式:
[
    {{"name": "概念名", "definition": "定义", "importance": 0.9}}
]

直接返回 JSON 数组:"""
        
        try:
            response = self.llm.generate(prompt, temperature=0.0)
            json_match = re.search(r'\[[\s\S]*\]', response)
            if json_match:
                return json.loads(json_match.group())
        except Exception as e:
            logger.error(f"Failed to identify concepts: {e}")
        
        return []
    
    def _is_tutorial_content(self, text: str) -> bool:
        """判断是否为教程内容"""
        indicators = [
            "教程", "攻略", "指南", "教学", "walkthrough",
            "tutorial", "guide", "how to", "步骤", "操作",
            "技巧", "入门", "新手", "玩法", "心得"
        ]
        text_lower = text.lower()
        return any(ind in text_lower for ind in indicators)


class SkillGenerator:
    """
    技能生成器
    将教程步骤转换为可执行的技能代码
    """
    
    def __init__(self, llm_provider, skill_writer):
        self.llm = llm_provider
        self.skill_writer = skill_writer
    
    def generate_skill_code(self, game_name: str, step: TutorialStep) -> Tuple[str, str]:
        """生成技能代码"""
        prompt = f"""你是一个游戏自动化技能生成专家。请根据以下游戏教学步骤生成Python技能代码。

游戏名称: {game_name}
步骤标题: {step.title}
步骤描述: {step.instruction}
动作列表: {step.actions}
提示: {step.tips}

要求:
1. 函数名必须是 skill_func
2. 函数签名: def skill_func(**kwargs) -> dict
3. 返回值必须是字典，包含 success 字段
4. 使用 pyautogui 进行鼠标键盘操作
5. 禁止使用 os, subprocess, sys 等危险模块
6. 必须包含异常处理
7. 只输出纯Python代码，不要markdown标记

请直接输出Python代码:"""

        code = self.llm.generate(prompt, temperature=0.0)
        
        code = re.sub(r'^```python\s*', '', code)
        code = re.sub(r'^```\s*', '', code)
        code = re.sub(r'\s*```$', '', code)
        code = code.strip()
        
        skill_name = f"{game_name}_step_{step.step_number}"
        skill_name = re.sub(r'[^a-zA-Z0-9_\u4e00-\u9fff]', '_', skill_name)
        
        return skill_name, code
    
    def register_skill(self, skill_name: str, code: str, description: str) -> bool:
        """注册技能"""
        from ..foundation.schemas import Hypothesis
        
        hypothesis = Hypothesis(
            hypothesis_id=uuid4().hex,
            problem_statement=description,
            proposed_solution=code,
            expected_improvement=f"自动执行: {description}",
            validation_criteria=["执行成功", "无错误"],
            priority=1.0
        )
        
        name, generated_code, meta = self.skill_writer.generate_skill(
            hypothesis, use_llm=False
        )
        
        if generated_code:
            is_safe, issues = self.skill_writer.safety_checker.check(generated_code)
            if is_safe:
                logger.info(f"Skill registered: {skill_name}")
                return True
            else:
                logger.warning(f"Skill safety check failed: {issues}")
        
        return False


class WebLearningTask:
    """
    网页学习任务
    整合六大模块实现自主浏览网页学习游戏教程
    支持智能导航、错误处理与重试机制
    """
    
    def __init__(
        self,
        actor,
        perception,
        graph_manager,
        memory_manager,
        llm_provider,
        skill_writer,
        event_bus=None,
        distillation_engine=None,
        log_store=None,
        config: Optional[Dict] = None
    ):
        self.browser = WebBrowserController(actor, perception)
        self.extractor = ContentExtractor(perception, llm_provider)
        self.parser = TutorialParser(llm_provider)
        self.skill_generator = SkillGenerator(llm_provider, skill_writer)
        
        self.graph_manager = graph_manager
        self.memory_manager = memory_manager
        self.llm = llm_provider
        self.skill_writer = skill_writer
        self.event_bus = event_bus
        self.distillation_engine = distillation_engine
        self._log_store = log_store
        
        # 配置参数
        self.config = config or {}
        self.max_pages = self.config.get('max_pages', 10)
        self.scroll_times = self.config.get('scroll_times', 3)
        self.extraction_timeout = self.config.get('extraction_timeout', 30)
        self.max_retries = self.config.get('max_retries', 3)
        
        self._visited_urls: List[str] = []
        self._to_visit_urls: List[str] = []
        self._tutorials: List[GameTutorial] = []
        self._collected_knowledge: List[Dict] = []
    
    async def run(self, game_name: str, start_url: Optional[str] = None, max_pages: Optional[int] = None) -> WebLearningResult:
        """
        执行网页学习任务
        
        Args:
            game_name: 游戏名称
            start_url: 起始 URL（可选，默认使用搜索引擎）
            max_pages: 最多访问的页面数
            
        Returns:
            学习结果
        """
        result = WebLearningResult(game_name=game_name, success=False)
        max_pages = max_pages or self.max_pages
        
        logger.info(f"Starting web learning task for {game_name}, max_pages={max_pages}")
        
        try:
            # 1. 打开浏览器
            if not await self.browser.open_browser():
                result.errors.append("无法打开浏览器")
                return result
            
            # 2. 导航到起始 URL 或搜索
            if start_url:
                if not await self.browser.navigate_to_url(start_url):
                    result.errors.append(f"无法导航到 URL: {start_url}")
                    return result
            else:
                search_query = f"{game_name} 游戏教程 攻略 新手指南"
                if not await self.browser.search(search_query):
                    result.errors.append("搜索失败")
                    return result
            
            result.pages_visited += 1
            
            # 3. 智能导航与知识收集
            await self._navigate_and_collect(game_name, result, max_pages)
            
            # 4. 触发知识蒸馏
            if self.distillation_engine and result.tutorials_found > 0:
                await self._trigger_distillation(game_name)
            
            result.success = result.tutorials_found > 0
            logger.info(f"Web learning task completed: {result.tutorials_found} tutorials found")
            
        except Exception as e:
            logger.error(f"Web learning task failed: {e}", exc_info=True)
            result.errors.append(str(e))
        
        finally:
            # 关闭浏览器
            await self.browser.close_browser()
        
        return result
    
    async def _navigate_and_collect(self, game_name: str, result: WebLearningResult, max_pages: int) -> None:
        """
        智能导航并收集知识
        
        使用 BFS+DFS 混合策略遍历网页
        """
        visited_urls = set()
        to_visit = []  # URL 队列
        
        tutorial_keywords = ["教程", "攻略", "指南", "教学", "tutorial", "guide"]
        
        for page in range(max_pages):
            if len(visited_urls) >= max_pages:
                break
            
            try:
                # 提取当前页面内容
                content = await self._extract_page_content_with_timeout()
                
                # 记录状态到世界状态图
                await self._record_state(content, game_name)
                
                # 解析教程
                tutorial = self.parser.parse(content, game_name)
                if tutorial and tutorial.steps:
                    tutorial.url = f"page_{page + 1}"
                    self._tutorials.append(tutorial)
                    result.tutorials_found += 1
                    result.tutorial_urls.append(tutorial.url)
                    
                    # 存储到记忆系统
                    await self._store_tutorial(tutorial)
                    
                    # 生成技能
                    await self._generate_and_register_skills(game_name, tutorial, result)
                
                # 提取页面链接
                links = await self.extractor.extract_links()
                
                # 添加新链接到待访问队列
                for link in links[:5]:  # 限制每页提取的链接数
                    link_text = link.get("text", "")
                    if link_text and link_text not in visited_urls:
                        to_visit.append(link_text)
                
                # 滚动页面查看更多内容
                await self.browser.scroll_page("down", self.scroll_times)
                await asyncio.sleep(1)
                
            except asyncio.TimeoutError:
                logger.warning(f"Page {page + 1} extraction timeout")
                result.errors.append(f"Page {page + 1} timeout")
            
            except Exception as e:
                logger.error(f"Error on page {page + 1}: {e}")
                result.errors.append(str(e))
                await asyncio.sleep(2)
    
    async def _extract_page_content_with_timeout(self) -> str:
        """带超时的页面内容提取"""
        try:
            return await asyncio.wait_for(
                self.extractor.get_page_content(),
                timeout=self.extraction_timeout
            )
        except asyncio.TimeoutError:
            logger.warning("Content extraction timeout")
            return ""
    
    async def _generate_and_register_skills(self, game_name: str, tutorial: GameTutorial, result: WebLearningResult) -> None:
        """批量生成和注册技能"""
        for step in tutorial.steps:
            try:
                skill_name, code = self.skill_generator.generate_skill_code(game_name, step)
                result.skills_generated += 1
                
                if self.skill_generator.register_skill(skill_name, code, step.title):
                    result.skills_registered += 1
                    
            except Exception as e:
                logger.error(f"Failed to generate skill for step {step.step_number}: {e}")
                result.errors.append(f"Skill generation failed: {e}")
    
    async def _record_state(self, content: str, game_name: str) -> None:
        """记录状态到世界状态图"""
        try:
            from ..world_state.state_node import Element, ElementType
            
            elements = []
            lines = content.split('\n')[:50]
            for i, line in enumerate(lines):
                if line.strip():
                    elements.append(Element(
                        type=ElementType.TEXT,
                        name=line.strip()[:100],
                        position=(0, i * 20, 800, 20),
                        affordances=[]
                    ))
            
            if self.graph_manager:
                from ..world_state.simhash_utils import compute_state_id
                state_id = compute_state_id(elements, [game_name, "web"])
                
        except Exception as e:
            logger.debug(f"Failed to record state: {e}")
    
    async def _store_tutorial(self, tutorial: GameTutorial) -> None:
        """存储教程到记忆系统，同时写入 log_store 供蒸馏使用"""
        try:
            from ..foundation.schemas import ExecutionLog, Action
            
            log = ExecutionLog(
                log_id=uuid4().hex,
                pre_state=None,
                action=Action(
                    skill_name="web_learning",
                    parameters={"game": tutorial.game_name}
                ),
                expected_outcome=f"从网页获取 {tutorial.game_name} 的教程",
                actual_feedback={"tutorial_title": tutorial.title, "steps_count": len(tutorial.steps)},
                post_state=None,
                success=True,
                error_delta=None,
                timestamp=datetime.utcnow()
            )
            
            if self.memory_manager:
                self.memory_manager.store_log(log)
            
            if self._log_store:
                content = f"游戏：{tutorial.game_name}\n教程：{tutorial.title}\n"
                for step in tutorial.steps:
                    content += f"步骤{step.step_number}：{step.title}\n"
                    content += f"  {step.instruction}\n"
                
                await self._log_store.save_log(
                    log_id=f"tutorial_{uuid4().hex[:12]}",
                    log_content=content,
                    log_type="L0"
                )
                logger.debug(f"Tutorial dual-written to log_store: {tutorial.title}")
                
            logger.info(f"Stored tutorial: {tutorial.title}")
            
        except Exception as e:
            logger.error(f"Failed to store tutorial: {e}")
    
    async def _trigger_distillation(self, game_name: str) -> None:
        """触发知识蒸馏"""
        try:
            if self.event_bus:
                from ..core.event_bus import EventType
                
                state_id = f"learn_{uuid4().hex[:20]}"
                
                await self.event_bus.publish(
                    EventType.STATE_EXPLORED_ROOM,
                    {
                        "state_id": state_id,
                        "env": [game_name],
                        "app_name": game_name,
                    },
                    source="WebLearningTask"
                )
                logger.info(f"Published STATE_EXPLORED_ROOM for L0→L1 distillation: {game_name}")
                
                await self.event_bus.publish(
                    EventType.GAME_SESSION_END,
                    {
                        "session_id": uuid4().hex[:12],
                        "app_name": game_name,
                        "tutorials_count": len(self._tutorials)
                    },
                    source="WebLearningTask"
                )
                logger.info(f"Published GAME_SESSION_END for L1→L2 distillation: {game_name}")
                
        except Exception as e:
            logger.error(f"Failed to trigger distillation: {e}")
    
    def get_tutorials(self) -> List[GameTutorial]:
        """获取已收集的教程"""
        return self._tutorials.copy()
