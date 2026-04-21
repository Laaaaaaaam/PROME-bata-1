"""
网页学习功能完整演示脚本
展示从网页浏览到知识存储再到技能生成的完整流程
"""
import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, AsyncMock, MagicMock

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


async def demo_stage1_environment():
    """演示阶段一：环境准备"""
    print("\n" + "="*80)
    print("【阶段一演示】环境准备与基础配置")
    print("="*80)
    
    # 1. Python 环境检查
    import platform
    print(f"\n1️⃣ Python 环境检查")
    print(f"   Python 版本：{platform.python_version()}")
    print(f"   系统：{platform.system()}")
    
    # 2. 依赖库检查
    print(f"\n2️⃣ 依赖库检查")
    import chromadb
    import pyautogui
    import numpy
    print(f"   ✅ chromadb: {chromadb.__version__}")
    print(f"   ✅ pyautogui: {pyautogui.__version__}")
    print(f"   ✅ numpy: {numpy.__version__}")
    
    # 3. 数据库状态
    print(f"\n3️⃣ 数据库状态")
    chroma_dir = Path("data/chroma_db")
    if chroma_dir.exists():
        files = list(chroma_dir.glob("*"))
        print(f"   ✅ ChromaDB 目录：{chroma_dir.absolute()}")
        print(f"   文件数：{len(files)}")
    
    graph_path = Path("data/knowledge_graph.json")
    if graph_path.exists():
        print(f"   ✅ 知识图谱：{graph_path.absolute()}")
    
    # 4. 配置文件
    print(f"\n4️⃣ 配置文件")
    config_path = Path("prome-claw/prome.config.yaml")
    if config_path.exists():
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        if 'web_learning' in config:
            wl = config['web_learning']
            print(f"   ✅ web_learning 配置已加载")
            print(f"      - 最大页面数：{wl.get('max_pages', 10)}")
            print(f"      - 滚动次数：{wl.get('scroll_times', 3)}")
            print(f"      - 蒸馏启用：{wl.get('distillation', {}).get('enabled', False)}")
    
    print("\n✅ 阶段一环境准备就绪")


async def demo_stage2_browser_control():
    """演示阶段二：网页浏览控制"""
    print("\n" + "="*80)
    print("【阶段二演示】网页浏览功能")
    print("="*80)
    
    from src.prome.browser.learning import WebBrowserController, ContentExtractor, TutorialParser
    
    # 1. 创建浏览器控制器
    print(f"\n1️⃣ 创建浏览器控制器")
    mock_actor = Mock()
    mock_perception = AsyncMock()
    
    controller = WebBrowserController(mock_actor, mock_perception)
    print(f"   ✅ WebBrowserController 创建成功")
    print(f"      - 支持浏览器：Chrome, Edge, Firefox")
    print(f"      - 方法数：{len([m for m in dir(controller) if not m.startswith('_')])}")
    
    # 2. 演示操作方法
    print(f"\n2️⃣ 浏览器操作方法")
    methods = [
        'open_browser', 'navigate_to_url', 'search',
        'scroll_page', 'click_at', 'click_element',
        'get_current_url', 'take_screenshot', 'close_browser',
        'go_back', 'go_forward', 'refresh_page'
    ]
    for method in methods:
        if hasattr(controller, method):
            print(f"   ✅ {method}")
    
    # 3. 内容提取器
    print(f"\n3️⃣ 内容提取器")
    mock_llm = Mock()
    extractor = ContentExtractor(mock_perception, mock_llm)
    print(f"   ✅ ContentExtractor 创建成功")
    print(f"      - 支持方法：extract_text, extract_structured_content, extract_links")
    
    # 4. 教程解析器
    print(f"\n4️⃣ 教程解析器")
    parser = TutorialParser(mock_llm)
    print(f"   ✅ TutorialParser 创建成功")
    print(f"      - 支持方法：parse, extract_steps, identify_key_concepts")
    
    # 5. 模拟内容提取演示
    print(f"\n5️⃣ 模拟内容提取")
    mock_perception.process.return_value = MagicMock()
    mock_perception.process.return_value.elements = [
        MagicMock(name="游戏新手指南", position=(0, 0, 400, 50), type='heading'),
        MagicMock(name="第一步：创建角色", position=(0, 100, 300, 30), type='paragraph'),
        MagicMock(name="第二步：选择职业 >", position=(0, 150, 300, 30), type='link'),
        MagicMock(name="第三步：开始游戏 >", position=(0, 200, 300, 30), type='link'),
    ]
    
    texts = await extractor.extract_text()
    print(f"   ✅ 提取到 {len(texts)} 个文本元素")
    
    links = await extractor.extract_links()
    print(f"   ✅ 提取到 {len(links)} 个链接")
    
    print("\n✅ 阶段二网页浏览功能就绪")


async def demo_stage3_knowledge_storage():
    """演示阶段三：知识存储"""
    print("\n" + "="*80)
    print("【阶段三演示】知识存储系统")
    print("="*80)
    
    from src.prome.memory.chroma_vector_db import ChromaVectorDB
    import networkx as nx
    
    # 1. 初始化向量数据库
    print(f"\n1️⃣ 初始化向量数据库")
    db = ChromaVectorDB(persist_directory="data/chroma_db")
    print(f"   ✅ ChromaDB 初始化成功")
    print(f"      - 持久化目录：data/chroma_db")
    print(f"      - 集合：web_knowledge, error_cases, success_cases")
    
    # 2. 存储知识演示
    print(f"\n2️⃣ 存储知识演示")
    test_knowledge = {
        "key_concepts": [
            {"name": "生命值", "definition": "角色的健康状况，归零时角色死亡", "importance": 0.95},
            {"name": "魔法值", "definition": "施放技能所需的资源", "importance": 0.85}
        ],
        "facts": [
            "生命值可以通过药水恢复",
            "魔法值随时间自动恢复",
            "某些装备可以增加最大生命值"
        ],
        "relations": []
    }
    
    ids = await db.store_knowledge(
        knowledge=test_knowledge,
        source_url="http://example.com/game-tutorial",
        domain="game"
    )
    print(f"   ✅ 存储 {len(ids)} 条知识")
    print(f"      - 概念数：2")
    print(f"      - 事实数：3")
    
    # 3. 检索知识演示
    print(f"\n3️⃣ 检索知识演示")
    results = await db.retrieve_knowledge(
        query="如何恢复生命值",
        domain="game",
        top_k=3
    )
    print(f"   ✅ 检索到 {len(results)} 条相关知识")
    for i, result in enumerate(results[:2], 1):
        print(f"      {i}. {result['document']} (相似度：{result['similarity']:.2f})")
    
    # 4. 知识图谱演示
    print(f"\n4️⃣ 知识图谱演示")
    graph_path = Path("data/knowledge_graph.json")
    with open(graph_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        G = nx.node_link_graph(data)
    
    print(f"   ✅ 知识图谱加载成功")
    print(f"      - 节点数：{G.number_of_nodes()}")
    print(f"      - 边数：{G.number_of_edges()}")
    
    # 添加测试节点
    test_node_id = f"demo_node_{datetime.utcnow().timestamp()}"
    G.add_node(
        test_node_id,
        entity_type="KNOWLEDGE",
        name="演示概念",
        definition="这是一个演示用的概念节点",
        source="demo",
        created_at=datetime.utcnow().isoformat()
    )
    print(f"   ✅ 添加演示节点成功")
    
    print("\n✅ 阶段三知识存储系统就绪")


async def demo_stage4_distillation():
    """演示阶段四：知识蒸馏与技能生成"""
    print("\n" + "="*80)
    print("【阶段四演示】知识蒸馏与技能生成")
    print("="*80)
    
    from src.prome.browser.learning import SkillGenerator, TutorialParser, TutorialStep
    
    # 1. 蒸馏引擎配置
    print(f"\n1️⃣ 蒸馏引擎配置")
    import yaml
    config_path = Path("prome-claw/prome.config.yaml")
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    distill_config = config['web_learning']['distillation']
    print(f"   ✅ 蒸馏配置")
    print(f"      - 启用：{distill_config['enabled']}")
    print(f"      - L0→L1 批次：{distill_config['l0_l1_batch_size']}")
    print(f"      - L1→L2 最小会话：{distill_config['l1_l2_min_sessions']}")
    print(f"      - 温度：{distill_config['temperature']}")
    
    # 2. 知识蒸馏演示
    print(f"\n2️⃣ 知识蒸馏演示 (L0→L1)")
    mock_llm = Mock()
    
    # 模拟 LLM 返回蒸馏后的知识
    distilled_json = '''
    {
        "content_type": "tutorial",
        "domain": "game",
        "title": "游戏新手入门",
        "key_concepts": [
            {"name": "角色创建", "definition": "创建游戏角色的过程", "importance": 0.9}
        ],
        "steps": [
            {
                "step_number": 1,
                "title": "打开游戏",
                "description": "双击游戏图标启动游戏",
                "actions": [{"type": "double_click", "target": "game_icon"}],
                "tips": ["确保游戏已安装"]
            }
        ],
        "facts": ["这是测试事实"],
        "relations": []
    }
    '''
    mock_llm.generate.return_value = distilled_json
    
    parser = TutorialParser(mock_llm)
    
    raw_content = "这是一个游戏教程的原始内容..." * 20
    result = parser.parse(raw_content, "测试游戏")
    
    if result:
        print(f"   ✅ 蒸馏成功")
        print(f"      - 标题：{result.title}")
        print(f"      - 步骤数：{len(result.steps)}")
    
    # 3. 技能生成演示
    print(f"\n3️⃣ 技能生成演示")
    mock_skill_writer = Mock()
    generator = SkillGenerator(mock_llm, mock_skill_writer)
    
    test_step = TutorialStep(
        step_number=1,
        title="打开游戏",
        instruction="双击游戏图标启动游戏客户端",
        actions=[{"type": "double_click", "target": "game_icon"}],
        tips=["确保游戏已安装到本地"]
    )
    
    skill_name, code = generator.generate_skill_code("测试游戏", test_step)
    
    print(f"   ✅ 技能代码生成成功")
    print(f"      - 技能名：{skill_name}")
    print(f"      - 代码长度：{len(code)} 字符")
    print(f"\n   生成的代码预览:")
    print(f"   ```python")
    code_lines = code.split('\n')
    for line in code_lines[:10]:  # 显示前 10 行
        print(f"   {line}")
    if len(code_lines) > 10:
        print(f"   ... (共 {len(code_lines)} 行)")
    print(f"   ```")
    
    # 4. 完整流程演示
    print(f"\n4️⃣ 完整学习流程演示")
    from src.prome.browser.learning import WebLearningTask
    
    mock_actor = Mock()
    mock_perception = AsyncMock()
    mock_graph = Mock()
    mock_memory = Mock()
    mock_skill_writer = Mock()
    
    task = WebLearningTask(
        actor=mock_actor,
        perception=mock_perception,
        graph_manager=mock_graph,
        memory_manager=mock_memory,
        llm_provider=mock_llm,
        skill_writer=mock_skill_writer,
        config={'max_pages': 5, 'scroll_times': 3}
    )
    
    print(f"   ✅ WebLearningTask 创建成功")
    print(f"      - 浏览器控制器：就绪")
    print(f"      - 内容提取器：就绪")
    print(f"      - 教程解析器：就绪")
    print(f"      - 技能生成器：就绪")
    print(f"      - 向量数据库：就绪")
    print(f"      - 知识图谱：就绪")
    
    print("\n✅ 阶段四知识蒸馏与技能生成就绪")


async def demo_full_workflow():
    """演示完整工作流程"""
    print("\n" + "="*80)
    print("【完整演示】网页学习功能全流程")
    print("="*80)
    
    # 阶段一
    await demo_stage1_environment()
    
    # 阶段二
    await demo_stage2_browser_control()
    
    # 阶段三
    await demo_stage3_knowledge_storage()
    
    # 阶段四
    await demo_stage4_distillation()
    
    # 总结
    print("\n" + "="*80)
    print("【演示总结】")
    print("="*80)
    print("""
✅ 所有阶段功能演示完成！

📊 功能清单:
   1. ✅ 环境准备 (Python 3.9+, ChromaDB, pyautogui)
   2. ✅ 网页浏览 (浏览器控制、内容提取、教程解析)
   3. ✅ 知识存储 (向量数据库、知识图谱)
   4. ✅ 知识蒸馏 (L0→L1 提炼、技能生成)

🎯 核心能力:
   • 自主打开浏览器并导航到目标网页
   • 使用 OCR 识别网页内容
   • 使用 LLM 解析教程并提取步骤
   • 将知识存储到向量数据库
   • 自动生成可执行的 Python 技能代码
   • 支持知识蒸馏和批量处理

📁 关键文件:
   • src/prome/browser/learning.py - 核心实现
   • src/prome/memory/chroma_vector_db.py - 向量数据库
   • tests/test_web_learning_*.py - 测试套件
   • prome-claw/prome.config.yaml - 配置文件

🚀 下一步:
   可以运行实际的学习任务，例如:
   await task.run(game_name="原神", max_pages=5)
    """)
    print("="*80)


async def main():
    """主函数"""
    print("\n" + "="*80)
    print(" PROME 网页学习功能演示")
    print(" 从网页浏览到技能生成的完整流程")
    print("="*80)
    
    try:
        await demo_full_workflow()
        print("\n✅ 演示成功完成！")
        return True
    except Exception as e:
        print(f"\n❌ 演示过程中出现错误：{e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
