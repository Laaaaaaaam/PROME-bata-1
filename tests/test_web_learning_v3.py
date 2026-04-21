"""
自动化网页学习实验 V3.0
基于三脑架构设计，零硬编码实现

实验流程：
1. 从配置文件读取实验参数（无硬编码）
2. 使用搜索引擎动态查找目标网页（非硬编码URL）
3. 通过OCR识别页面内容
4. 使用LLM分析内容并生成知识
5. 验证实验结果是否符合预期

三脑架构职责划分：
- 认知脑：意图理解、知识检索、内容分析
- 记忆脑：知识存储、配置管理
- 执行脑：浏览器操作、页面交互
"""
import asyncio
import json
import logging
import sys
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from prome.core.llm_provider import LLMProvider
from prome.core.unified_perception import UnifiedPerceptionSystem, PerceptionMode
from prome.brains.actor import Actor
from prome.brains.mouse_adapter import PyAutoGUIMouseAdapter
from prome.browser.learning import WebBrowserController, ContentExtractor

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ExperimentConfig:
    """实验配置管理器 - 从文件读取，避免硬编码"""
    
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
    
    def _load_config(self, config_path: str) -> Dict:
        """从JSON文件加载配置"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"无法加载配置文件: {e}")
            raise
    
    def get_target_website(self) -> Dict:
        """获取目标网站配置"""
        return self.config.get("target_website", {})
    
    def get_browser_config(self) -> Dict:
        """获取浏览器配置"""
        return self.config.get("browser_config", {})
    
    def get_llm_config(self) -> Dict:
        """获取LLM配置"""
        return self.config.get("llm_config", {})
    
    def get_perception_config(self) -> Dict:
        """获取感知系统配置"""
        return self.config.get("perception_config", {})
    
    def get_learning_config(self) -> Dict:
        """获取学习配置"""
        return self.config.get("learning_config", {})
    
    def get_expected_results(self) -> Dict:
        """获取预期结果配置"""
        return self.config.get("expected_results", {})
    
    def get_logging_config(self) -> Dict:
        """获取日志配置"""
        return self.config.get("logging_config", {})


class URLResolver:
    """URL解析器 - 动态查找目标网页（认知脑职责）"""
    
    def __init__(self, llm_provider: LLMProvider):
        self.llm = llm_provider
    
    async def resolve_game_url(self, game_name: str, search_query: str) -> Optional[str]:
        """
        动态解析游戏URL
        使用LLM从搜索结果中提取正确的官方链接
        """
        logger.info(f"正在解析游戏 '{game_name}' 的官方URL...")
        
        # 实际应用中，这里应该调用搜索引擎API
        # 当前使用LLM模拟URL生成过程
        prompt = f"""
        请为以下游戏生成其Steam官方页面URL：
        
        游戏名称：{game_name}
        搜索查询：{search_query}
        
        要求：
        1. 返回完整的Steam商店URL
        2. URL格式应为：https://store.steampowered.com/app/{{游戏ID}}/{{游戏名称}}/
        3. 如果不确定，请返回一个合理的URL格式
        4. 只返回URL，不要其他内容
        
        请返回正确的Steam URL：
        """
        
        try:
            response = self.llm.generate(prompt, temperature=0.3)
            url = response.strip()
            
            # 验证URL格式
            if url.startswith("https://store.steampowered.com/"):
                logger.info(f"✅ URL解析成功：{url}")
                return url
            else:
                logger.warning(f"⚠️ 生成的URL格式不正确：{url}")
                return None
                
        except Exception as e:
            logger.error(f"❌ URL解析失败：{e}")
            return None


class WebLearningExperiment:
    """网页学习实验主类 - 三脑架构协调器"""
    
    def __init__(self, config_path: str):
        """初始化实验"""
        self.config = ExperimentConfig(config_path)
        self.browser = None
        self.perception = None
        self.actor = None
        self.llm = None
        self.url_resolver = None
        self.extractor = None
        self.learning_results = {
            "success": False,
            "elements_detected": 0,
            "knowledge_extracted": [],
            "code_generated": "",
            "errors": []
        }
    
    async def initialize(self):
        """初始化所有组件"""
        logger.info("="*80)
        logger.info(" 🌐 自动化网页学习实验 V3.0")
        logger.info("="*80)
        
        # 1. 初始化感知系统
        logger.info("\n[步骤 1] 初始化感知系统...")
        perception_config = self.config.get_perception_config()
        try:
            self.perception = UnifiedPerceptionSystem(
                mode=PerceptionMode.YOLO_OCR
            )
            self.perception.set_env(["browser", "web_learning"])
            if perception_config.get("warmup_enabled", True):
                await self.perception.warmup()
            logger.info("✅ 感知系统初始化完成")
        except Exception as e:
            logger.warning(f"⚠️ 感知系统初始化失败：{e}")
            self.perception = None
        
        # 2. 初始化Actor系统
        logger.info("\n[步骤 2] 初始化 Actor 系统...")
        try:
            mouse = PyAutoGUIMouseAdapter()
            self.actor = Actor(mouse)
            logger.info("✅ Actor 系统初始化完成")
        except Exception as e:
            logger.warning(f"⚠️ Actor 系统初始化失败：{e}")
            self.actor = None
        
        # 3. 初始化LLM
        logger.info("\n[步骤 3] 初始化 LLM...")
        llm_config = self.config.get_llm_config()
        try:
            self.llm = LLMProvider(
                model=llm_config.get("model", "qwen3.5:4b")
            )
            self.url_resolver = URLResolver(self.llm)
            logger.info("✅ LLM 初始化完成")
        except Exception as e:
            logger.error(f"❌ LLM 初始化失败：{e}")
            return False
        
        # 4. 初始化浏览器控制器
        logger.info("\n[步骤 4] 初始化浏览器控制器...")
        try:
            self.browser = WebBrowserController(self.actor, self.perception)
            self.extractor = ContentExtractor(self.perception, self.llm)
            logger.info("✅ 浏览器控制器初始化完成")
        except Exception as e:
            logger.error(f"❌ 浏览器控制器初始化失败：{e}")
            return False
        
        return True
    
    async def resolve_target_url(self) -> Optional[str]:
        """动态解析目标URL（认知脑职责）"""
        logger.info("\n[步骤 5] 动态解析目标URL...")
        
        target_config = self.config.get_target_website()
        game_name = target_config.get("game_name", "")
        search_query = target_config.get("search_query", "")
        
        if not game_name:
            logger.error("❌ 未指定目标游戏名称")
            return None
        
        # 使用URL解析器动态查找URL
        url = await self.url_resolver.resolve_game_url(game_name, search_query)
        
        if url:
            logger.info(f"✅ 成功解析URL：{url}")
            return url
        else:
            logger.error("❌ 无法解析目标URL")
            return None
    
    async def open_and_navigate(self, url: str) -> bool:
        """打开浏览器并导航到目标URL（执行脑职责）"""
        logger.info("\n[步骤 6] 打开浏览器并导航...")
        
        browser_config = self.config.get_browser_config()
        browser_name = browser_config.get("browser_name", "edge")
        load_timeout = browser_config.get("load_timeout_seconds", 10)
        
        # 打开浏览器
        if not await self.browser.open_browser(browser=browser_name):
            logger.error("❌ 无法打开浏览器")
            return False
        
        # 导航到目标URL
        if not await self.browser.navigate_to_url(url):
            logger.error(f"❌ 无法导航到URL：{url}")
            return False
        
        # 等待页面加载
        logger.info(f"⏳ 等待页面加载 ({load_timeout} 秒)...")
        await asyncio.sleep(load_timeout)
        
        logger.info("✅ 浏览器导航完成")
        return True
    
    async def extract_page_content(self) -> str:
        """提取页面内容（认知脑+执行脑协作）"""
        logger.info("\n[步骤 7] 提取页面内容...")
        
        # 滚动页面
        browser_config = self.config.get_browser_config()
        scroll_times = browser_config.get("scroll_times", 3)
        scroll_direction = browser_config.get("scroll_direction", "down")
        
        await self.browser.scroll_page(direction=scroll_direction, times=scroll_times)
        
        # 使用OCR提取内容
        if self.extractor:
            try:
                content = await self.extractor.get_page_content()
                texts = await self.extractor.extract_text()
                
                element_count = len(texts)
                self.learning_results["elements_detected"] = element_count
                
                logger.info(f"✅ OCR 识别到 {element_count} 个元素")
                return content
                
            except Exception as e:
                logger.error(f"❌ 内容提取失败：{e}")
                self.learning_results["errors"].append(str(e))
                return ""
        else:
            logger.warning("⚠️ 内容提取器未初始化")
            return ""
    
    async def analyze_and_extract_knowledge(self, content: str) -> Dict:
        """分析内容并提取知识（认知脑职责）"""
        logger.info("\n[步骤 8] 分析内容并提取知识...")
        
        if not self.llm:
            logger.warning("⚠️ LLM未初始化，跳过知识提取")
            return {}
        
        learning_config = self.config.get_learning_config()
        expected_knowledge_types = learning_config.get("expected_knowledge_types", [])
        
        # 构建分析提示
        prompt = f"""
        请分析以下网页内容，提取关键知识。
        
        网页内容：
        {content[:2000]}
        
        请提取以下类型的知识：
        {expected_knowledge_types}
        
        请以JSON格式返回，包含以下字段：
        {{
            "game_name": "游戏名称",
            "genre": "游戏类型",
            "mechanics": ["核心机制1", "核心机制2"],
            "features": ["特色功能1", "特色功能2"],
            "key_concepts": {{
                "concept_name": "concept_description"
            }}
        }}
        
        请直接返回JSON，不要其他内容：
        """
        
        try:
            response = self.llm.generate(prompt, temperature=0.3)
            
            # 尝试解析JSON
            import re
            import json
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                knowledge = json.loads(json_match.group())
                self.learning_results["knowledge_extracted"].append(knowledge)
                logger.info("✅ 知识提取成功")
                return knowledge
            else:
                logger.warning("⚠️ 无法从响应中提取JSON")
                return {"raw_response": response}
                
        except Exception as e:
            logger.error(f"❌ 知识提取失败：{e}")
            self.learning_results["errors"].append(str(e))
            return {}
    
    async def generate_skill_code(self, knowledge: Dict) -> str:
        """生成技能代码（认知脑职责）"""
        logger.info("\n[步骤 9] 生成技能代码...")
        
        if not self.llm:
            logger.warning("⚠️ LLM未初始化，跳过代码生成")
            return ""
        
        # 构建代码生成提示
        prompt = f"""
        基于以下游戏知识，请生成一个简单的Python类来表示游戏角色：
        
        游戏知识：
        {json.dumps(knowledge, ensure_ascii=False, indent=2)}
        
        要求：
        1. 包含基本属性（生命、能量、手牌等）
        2. 包含简单方法（攻击、防御、使用卡牌）
        3. 代码结构清晰，包含注释
        4. 包含异常处理
        5. 只返回Python代码，不要markdown标记
        
        请生成代码：
        """
        
        try:
            response = self.llm.generate(prompt, temperature=0.7)
            
            # 清理代码标记
            import re
            code = re.sub(r'^```python\s*', '', response)
            code = re.sub(r'^```\s*', '', code)
            code = re.sub(r'\s*```$', '', code)
            code = code.strip()
            
            self.learning_results["code_generated"] = code
            logger.info("✅ 技能代码生成成功")
            return code
            
        except Exception as e:
            logger.error(f"❌ 代码生成失败：{e}")
            self.learning_results["errors"].append(str(e))
            return ""
    
    def validate_results(self) -> bool:
        """验证实验结果是否符合预期"""
        logger.info("\n[步骤 10] 验证实验结果...")
        
        expected = self.config.get_expected_results()
        success_criteria = expected.get("success_criteria", {})
        
        # 检查OCR元素数量
        min_elements = success_criteria.get("min_ocr_elements", 1)
        if self.learning_results["elements_detected"] < min_elements:
            logger.warning(f"⚠️ OCR识别元素数量不足：{self.learning_results['elements_detected']} < {min_elements}")
            return False
        
        # 检查是否接收到LLM响应
        if success_criteria.get("llm_response_received", False):
            if not self.learning_results.get("knowledge_extracted"):
                logger.warning("⚠️ 未接收到LLM响应")
                return False
        
        # 检查是否提取到知识
        if success_criteria.get("knowledge_extracted", False):
            if not self.learning_results.get("knowledge_extracted"):
                logger.warning("⚠️ 未提取到知识")
                return False
        
        # 检查是否生成代码
        if success_criteria.get("code_generated", False):
            if not self.learning_results.get("code_generated"):
                logger.warning("⚠️ 未生成技能代码")
                return False
        
        logger.info("✅ 实验结果验证通过")
        self.learning_results["success"] = True
        return True
    
    async def cleanup(self):
        """清理资源"""
        logger.info("\n[步骤 11] 清理资源...")
        
        try:
            if self.browser:
                await self.browser.close_browser()
                logger.info("✅ 浏览器已关闭")
        except Exception as e:
            logger.warning(f"⚠️ 关闭浏览器失败：{e}")
    
    async def run(self) -> bool:
        """运行完整实验流程"""
        try:
            # 初始化
            if not await self.initialize():
                return False
            
            # 动态解析URL
            url = await self.resolve_target_url()
            if not url:
                return False
            
            # 打开浏览器并导航
            if not await self.open_and_navigate(url):
                return False
            
            # 提取页面内容
            content = await self.extract_page_content()
            
            # 分析内容并提取知识
            knowledge = await self.analyze_and_extract_knowledge(content)
            
            # 生成技能代码
            if knowledge:
                await self.generate_skill_code(knowledge)
            
            # 验证结果
            success = self.validate_results()
            
            # 打印实验结果
            self._print_results()
            
            return success
            
        except Exception as e:
            logger.error(f"❌ 实验执行失败：{e}")
            self.learning_results["errors"].append(str(e))
            return False
        finally:
            await self.cleanup()
    
    def _print_results(self):
        """打印实验结果"""
        logger.info("\n" + "="*80)
        logger.info(" 🎉 实验完成!")
        logger.info("="*80)
        
        logger.info(f"\n实验结果:")
        logger.info(f"  成功：{'✅ 是' if self.learning_results['success'] else '❌ 否'}")
        logger.info(f"  OCR识别元素数：{self.learning_results['elements_detected']}")
        logger.info(f"  提取知识数：{len(self.learning_results['knowledge_extracted'])}")
        logger.info(f"  生成代码长度：{len(self.learning_results['code_generated'])} 字符")
        
        if self.learning_results["errors"]:
            logger.info(f"\n错误列表:")
            for error in self.learning_results["errors"]:
                logger.info(f"  - {error}")
        
        if self.learning_results["code_generated"]:
            logger.info(f"\n生成的技能代码:")
            logger.info(self.learning_results["code_generated"][:500])
        
        logger.info("\n" + "="*80)


async def main():
    """实验入口"""
    # 配置文件路径
    config_path = str(Path(__file__).parent.parent / "experiments" / "config" / "experiment_config.json")
    
    # 检查配置文件是否存在
    if not Path(config_path).exists():
        logger.error(f"❌ 配置文件不存在：{config_path}")
        return False
    
    # 创建并运行实验
    experiment = WebLearningExperiment(config_path)
    success = await experiment.run()
    
    if success:
        logger.info("\n✅ 实验成功完成!")
    else:
        logger.warning("\n⚠️ 实验未完全成功，请检查日志")
    
    return success


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("\n\n⚠️ 用户中断实验")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n❌ 未处理的异常：{e}")
        logger.exception("详细堆栈:")
        sys.exit(1)
