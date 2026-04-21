"""
命令行网页学习模块（轻量版）
不使用 OCR 和键鼠操作，直接通过 requests 获取 HTML 内容
然后通过 LLM 理解和提取知识

流程:
1. 命令行打开浏览器（可选，仅供用户查看）
2. requests 获取网页 HTML
3. BeautifulSoup 解析内容
4. LLM 理解内容并提取知识
5. 存储到记忆系统
"""
import asyncio
import logging
import subprocess
import time
import re
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from uuid import uuid4

import requests
from bs4 import BeautifulSoup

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


class HTMLContentFetcher:
    """HTML 内容获取器 - 通过 requests 直接获取网页内容"""
    
    def __init__(self, user_agent: str = None):
        self.user_agent = user_agent or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.user_agent})
        self.session.timeout = 15
    
    def fetch(self, url: str) -> Optional[str]:
        """获取网页 HTML 内容"""
        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            # 自动检测编码
            response.encoding = response.apparent_encoding
            html = response.text
            
            logger.info(f"Fetched {len(html)} bytes from {url}")
            return html
            
        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching {url}")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch {url}: {e}")
            return None


class HTMLContentExtractor:
    """HTML 内容提取器 - 使用 BeautifulSoup 解析网页"""
    
    def __init__(self, max_text_length: int = 10000):
        self.max_text_length = max_text_length
    
    def extract_text(self, html: str) -> str:
        """从 HTML 中提取纯文本"""
        soup = BeautifulSoup(html, "html.parser")
        
        # 移除不需要标签
        for tag in soup(["script", "style", "nav", "footer", "header", "iframe", "noscript"]):
            tag.decompose()
        
        # 获取文本
        text = soup.get_text(separator="\n", strip=True)
        
        # 清理多余空白行
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        text = "\n".join(lines)
        
        # 截断
        if len(text) > self.max_text_length:
            text = text[:self.max_text_length] + "\n...[内容截断]..."
        
        return text
    
    def extract_title(self, html: str) -> str:
        """提取网页标题"""
        soup = BeautifulSoup(html, "html.parser")
        title_tag = soup.find("title")
        return title_tag.get_text(strip=True) if title_tag else ""
    
    def extract_links(self, html: str, base_url: str = "") -> List[Dict[str, str]]:
        """提取页面中的链接"""
        soup = BeautifulSoup(html, "html.parser")
        links = []
        
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            text = a_tag.get_text(strip=True)
            
            # 忽略空链接和锚点
            if not text or href.startswith(("#", "javascript:")):
                continue
            
            # 处理相对链接
            if href.startswith("/"):
                from urllib.parse import urljoin
                href = urljoin(base_url, href)
            
            # 只保留 http/https 链接
            if href.startswith(("http://", "https://")):
                links.append({"text": text, "url": href})
        
        return links
    
    def extract_keywords(self, html: str) -> List[str]:
        """提取页面关键词"""
        soup = BeautifulSoup(html, "html.parser")
        keywords = []
        
        # 从 meta keywords 提取
        meta_keywords = soup.find("meta", attrs={"name": "keywords"})
        if meta_keywords:
            content = meta_keywords.get("content", "")
            keywords.extend([k.strip() for k in content.split(",") if k.strip()])
        
        # 从 meta description 提取
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if meta_desc:
            content = meta_desc.get("content", "")
            keywords.extend(content.split()[:10])
        
        return keywords


class SimpleBrowserOpener:
    """简单浏览器打开器 - 通过命令行打开浏览器"""
    
    def __init__(self):
        self._browser_process = None
    
    def open(self, url: str = "", browser: str = "chrome") -> bool:
        """打开浏览器并导航到 URL"""
        try:
            browser_cmds = {
                "chrome": ["chrome", "google-chrome", "google chrome"],
                "edge": ["msedge", "microsoft edge", "edge"],
                "firefox": ["firefox", "firefox.exe"],
            }
            
            cmd_names = browser_cmds.get(browser, [browser])
            
            for cmd in cmd_names:
                try:
                    if url:
                        self._browser_process = subprocess.Popen(
                            [cmd, url],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL
                        )
                    else:
                        self._browser_process = subprocess.Popen(
                            [cmd],
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL
                        )
                    logger.info(f"Opened {browser} browser")
                    return True
                except FileNotFoundError:
                    continue
            
            # 使用系统默认浏览器
            if url:
                import webbrowser
                webbrowser.open(url)
                logger.info(f"Opened URL in default browser: {url}")
                return True
            
            logger.warning(f"Could not find browser: {browser}")
            return False
            
        except Exception as e:
            logger.error(f"Failed to open browser: {e}")
            return False
    
    def close(self) -> None:
        """关闭浏览器"""
        if self._browser_process:
            try:
                self._browser_process.terminate()
            except Exception:
                pass


class CommandBasedWebLearningTask:
    """
    命令行网页学习任务（轻量版）
    
    不使用 OCR 和键鼠操作，直接获取 HTML 内容
    """
    
    def __init__(
        self,
        llm_provider,
        memory_manager=None,
        skill_writer=None,
        event_bus=None,
        distillation_engine=None,
        log_store=None,
        config: Optional[Dict] = None
    ):
        self.fetcher = HTMLContentFetcher()
        self.extractor = HTMLContentExtractor()
        self.browser_opener = SimpleBrowserOpener()
        
        self.llm = llm_provider
        self.memory_manager = memory_manager
        self.skill_writer = skill_writer
        self.event_bus = event_bus
        self.distillation_engine = distillation_engine
        self._log_store = log_store
        
        self.config = config or {}
        self.max_pages = self.config.get('max_pages', 5)
        self.open_browser = self.config.get('open_browser', True)  # 是否打开浏览器
        
        self._tutorials: List[GameTutorial] = []
    
    async def run(self, game_name: str, start_url: Optional[str] = None, max_pages: Optional[int] = None) -> WebLearningResult:
        """执行网页学习任务"""
        result = WebLearningResult(game_name=game_name, success=False)
        max_pages = max_pages or self.max_pages
        
        logger.info(f"Starting command-based web learning for {game_name}")
        
        try:
            # 1. 确定搜索关键词
            search_query = start_url or f"{game_name} 游戏教程 攻略"
            
            # 2. 搜索获取教程 URL
            if not start_url:
                tutorial_urls = await self._search_tutorials(search_query, max_results=max_pages)
            else:
                tutorial_urls = [start_url]
            
            if not tutorial_urls:
                result.errors.append("没有找到教程 URL")
                return result
            
            logger.info(f"Found {len(tutorial_urls)} tutorial URLs")
            
            # 3. 可选：打开浏览器供用户查看
            if self.open_browser and tutorial_urls:
                self.browser_opener.open(tutorial_urls[0])
                await asyncio.sleep(2)
            
            # 4. 逐个获取并处理教程
            for i, url in enumerate(tutorial_urls):
                if i >= max_pages:
                    break
                
                tutorial = await self._process_url(url, game_name)
                if tutorial:
                    self._tutorials.append(tutorial)
                    result.tutorials_found += 1
                    result.tutorial_urls.append(url)
                    result.pages_visited += 1
                    
                    # 存储到记忆系统
                    await self._store_tutorial(tutorial)
                    
                    logger.info(f"Processed tutorial {i+1}/{len(tutorial_urls)}: {tutorial.title}")
            
            result.success = result.tutorials_found > 0
            logger.info(f"Web learning completed: {result.tutorials_found} tutorials found")
            
        except Exception as e:
            logger.error(f"Web learning failed: {e}", exc_info=True)
            result.errors.append(str(e))
        
        finally:
            # 可选：关闭浏览器
            if self.open_browser:
                self.browser_opener.close()
        
        return result
    
    async def _search_tutorials(self, query: str, max_results: int = 5) -> List[str]:
        """使用搜索引擎查找教程 URL"""
        search_engine = self.config.get("search_engine", "bing")
        
        if search_engine == "bing":
            return await self._bing_search(query, max_results)
        elif search_engine == "google":
            return await self._google_search(query, max_results)
        else:
            return await self._bing_search(query, max_results)
    
    async def _bing_search(self, query: str, max_results: int) -> List[str]:
        """使用 Bing 搜索（无 API，直接解析搜索结果页）"""
        urls = []
        try:
            search_url = f"https://www.bing.com/search?q={query.replace(' ', '+')}&count={max_results}"
            html = self.fetcher.fetch(search_url)
            
            if html:
                links = self.extractor.extract_links(html, search_url)
                # 过滤教程相关链接
                tutorial_keywords = ["教程", "攻略", "guide", "tutorial", "walkthrough", "wiki", "百科"]
                for link in links:
                    if any(kw in link["text"].lower() for kw in tutorial_keywords):
                        urls.append(link["url"])
                    elif len(urls) < max_results:
                        urls.append(link["url"])
                
                urls = list(dict.fromkeys(urls))[:max_results]  # 去重
                
        except Exception as e:
            logger.warning(f"Bing search failed: {e}")
        
        return urls
    
    async def _google_search(self, query: str, max_results: int) -> List[str]:
        """使用 Google 搜索（直接解析搜索结果页）"""
        urls = []
        try:
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}&num={max_results}"
            html = self.fetcher.fetch(search_url)
            
            if html:
                links = self.extractor.extract_links(html, search_url)
                # Google 搜索结果通常第一个就是
                for link in links[:max_results]:
                    if link["url"] not in urls:
                        urls.append(link["url"])
                        
        except Exception as e:
            logger.warning(f"Google search failed: {e}")
        
        return urls
    
    async def _process_url(self, url: str, game_name: str) -> Optional[GameTutorial]:
        """处理单个 URL，获取内容并解析教程"""
        try:
            # 1. 获取 HTML
            html = self.fetcher.fetch(url)
            if not html:
                return None
            
            # 2. 提取文本内容
            text = self.extractor.extract_text(html)
            title = self.extractor.extract_title(html)
            
            if not text or len(text) < 100:
                logger.warning(f"Content too short from {url}")
                return None
            
            # 3. 使用 LLM 解析教程
            tutorial = await self._parse_tutorial_with_llm(text, game_name, title, url)
            return tutorial
            
        except Exception as e:
            logger.error(f"Failed to process URL {url}: {e}")
            return None
    
    async def _parse_tutorial_with_llm(self, text: str, game_name: str, title: str, url: str) -> Optional[GameTutorial]:
        """使用 LLM 解析教程内容"""
        prompt = f"""你是一个专业的游戏教程解析专家。请分析以下网页内容，提取游戏教学知识。

游戏名称: {game_name}
网页标题: {title}

网页内容:
{text[:5000]}

请提取以下信息并以 JSON 格式返回:
{{
    "is_tutorial": true/false,
    "title": "教程标题",
    "summary": "内容摘要",
    "key_concepts": [
        {{"name": "概念名", "definition": "定义", "importance": 0.9}}
    ],
    "steps": [
        {{
            "step_number": 1,
            "title": "步骤标题",
            "instruction": "详细说明",
            "tips": ["提示 1"]
        }}
    ]
}}

如果内容不是教程，返回 "is_tutorial": false。
直接返回 JSON，不要其他内容:"""
        
        try:
            response = await self._llm_chat(prompt)
            
            # 提取 JSON
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                import json
                data = json.loads(json_match.group())
                
                if not data.get("is_tutorial"):
                    logger.debug(f"Not tutorial content from {url}")
                    return None
                
                steps = []
                for s in data.get("steps", []):
                    steps.append(TutorialStep(
                        step_number=s.get("step_number", len(steps) + 1),
                        title=s.get("title", ""),
                        instruction=s.get("instruction", ""),
                        tips=s.get("tips", [])
                    ))
                
                return GameTutorial(
                    game_name=game_name,
                    title=data.get("title", title),
                    url=url,
                    steps=steps,
                    raw_content=text
                )
                
        except Exception as e:
            logger.error(f"Failed to parse tutorial with LLM: {e}")
        
        return None
    
    async def _llm_chat(self, prompt: str) -> str:
        """调用 LLM"""
        try:
            from ..llm.provider import LLMProvider
            provider = LLMProvider()
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, lambda: provider.generate(prompt, temperature=0.0)
            )
            return response
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            return ""
    
    async def _store_tutorial(self, tutorial: GameTutorial) -> None:
        """存储教程到记忆系统"""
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
                actual_feedback={
                    "tutorial_title": tutorial.title,
                    "steps_count": len(tutorial.steps),
                    "url": tutorial.url
                },
                post_state=None,
                success=True,
                error_delta=None,
                timestamp=datetime.utcnow()
            )
            
            if self.memory_manager:
                self.memory_manager.store_log(log)
            
            # 写入 log_store 供蒸馏使用
            if self._log_store:
                content = f"游戏：{tutorial.game_name}\n教程：{tutorial.title}\n来源：{tutorial.url}\n"
                for step in tutorial.steps:
                    content += f"步骤{step.step_number}：{step.title}\n"
                    content += f"  {step.instruction}\n"
                
                await self._log_store.save_log(
                    log_id=f"tutorial_{uuid4().hex[:12]}",
                    log_content=content,
                    log_type="L0"
                )
            
            logger.info(f"Stored tutorial: {tutorial.title}")
            
        except Exception as e:
            logger.error(f"Failed to store tutorial: {e}")
    
    def get_tutorials(self) -> List[GameTutorial]:
        """获取已收集的教程"""
        return self._tutorials.copy()
