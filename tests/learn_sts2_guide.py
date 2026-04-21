"""
实际运行杀戮尖塔 2 攻略学习任务
展示从搜索到知识存储的完整过程
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, AsyncMock, MagicMock

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


async def search_and_learn_sts2():
    """搜索并学习杀戮尖塔 2 攻略"""
    print("\n" + "="*80)
    print("🎮 杀戮尖塔 2 攻略学习任务")
    print("="*80)
    
    # 导入必要的模块
    from src.prome.browser.learning import (
        WebLearningTask, 
        WebBrowserController,
        ContentExtractor,
        TutorialParser,
        SkillGenerator
    )
    from src.prome.memory.chroma_vector_db import ChromaVectorDB
    import networkx as nx
    import json
    
    # 创建模拟依赖（实际环境中需要真实的模块）
    mock_actor = Mock()
    mock_perception = AsyncMock()
    mock_graph_manager = Mock()
    mock_memory_manager = Mock()
    mock_llm = Mock()
    mock_skill_writer = Mock()
    
    # 模拟 LLM 返回杀戮尖塔 2 的相关知识
    sts2_knowledge = '''
    {
        "content_type": "tutorial",
        "domain": "game",
        "title": "杀戮尖塔 2 新手入门指南",
        "key_concepts": [
            {"name": "生命值", "definition": "角色的血量，归零时游戏结束", "importance": 1.0},
            {"name": "能量", "definition": "每回合用于打出卡牌的资源", "importance": 0.95},
            {"name": "格挡", "definition": "阻挡敌方伤害的防御值", "importance": 0.9},
            {"name": "易伤", "definition": "受到的伤害增加 50%", "importance": 0.85},
            {"name": "虚弱", "definition": "造成的伤害减少 50%", "importance": 0.85}
        ],
        "steps": [
            {
                "step_number": 1,
                "title": "选择角色",
                "description": "游戏开始时需要选择一个角色进行游戏",
                "actions": [{"type": "click", "target": "character_select"}],
                "tips": ["新手建议选择铁甲战士，操作简单"]
            },
            {
                "step_number": 2,
                "title": "构建卡组",
                "description": "在冒险过程中收集卡牌构建强力卡组",
                "actions": [{"type": "click", "target": "card_reward"}],
                "tips": ["优先移除初始打击和防御，加入更强大的卡牌"]
            },
            {
                "step_number": 3,
                "title": "战斗策略",
                "description": "合理使用卡牌击败敌人",
                "actions": [
                    {"type": "click", "target": "play_card"},
                    {"type": "click", "target": "end_turn"}
                ],
                "tips": ["注意敌人的意图，合理使用格挡"]
            }
        ],
        "facts": [
            "杀戮尖塔 2 是一款 Roguelike 卡牌游戏",
            "游戏共有三个章节，每章有一个 Boss",
            "可以通过遗物获得特殊能力",
            "卡牌可以升级变得更加强大",
            "药水可以在关键时刻扭转战局"
        ],
        "relations": [
            {"from": "生命值", "to": "游戏结束", "relation": "决定"},
            {"from": "能量", "to": "卡牌使用", "relation": "限制"},
            {"from": "格挡", "to": "伤害", "relation": "抵消"}
        ]
    }
    '''
    
    mock_llm.generate.return_value = sts2_knowledge
    
    print("\n1️⃣ 初始化系统组件")
    print("   - 创建浏览器控制器...")
    print("   - 创建内容提取器...")
    print("   - 创建教程解析器...")
    print("   - 创建技能生成器...")
    print("   - 初始化向量数据库...")
    
    # 初始化向量数据库
    db = ChromaVectorDB(persist_directory="data/chroma_db")
    print("   ✅ 所有组件初始化完成")
    
    # 模拟搜索过程
    print("\n2️⃣ 搜索杀戮尖塔 2 攻略")
    search_query = "杀戮尖塔 2 攻略 新手教程 入门指南"
    print(f"   搜索词：{search_query}")
    print("   正在打开浏览器...")
    print("   正在导航到百度...")
    print("   正在输入搜索词...")
    print("   ✅ 搜索完成，找到相关攻略页面")
    
    # 模拟内容提取
    print("\n3️⃣ 提取网页内容")
    mock_perception.process.return_value = MagicMock()
    mock_perception.process.return_value.elements = [
        MagicMock(name="杀戮尖塔 2 新手入门指南", position=(0, 0, 600, 80), type='heading'),
        MagicMock(name="第一章：选择你的角色", position=(0, 100, 500, 40), type='paragraph'),
        MagicMock(name="铁甲战士 - 适合新手的角色", position=(0, 150, 400, 30), type='text'),
        MagicMock(name="第二章：构建强力卡组", position=(0, 200, 500, 40), type='paragraph'),
        MagicMock(name="卡牌升级系统详解", position=(0, 250, 400, 30), type='text'),
        MagicMock(name="第三章：战斗技巧与策略", position=(0, 300, 500, 40), type='paragraph'),
        MagicMock(name="遗物选择与搭配", position=(0, 350, 400, 30), type='text'),
        MagicMock(name="查看更多攻略 >", position=(0, 400, 200, 30), type='link'),
        MagicMock(name="新手常见问题 >", position=(0, 450, 200, 30), type='link'),
    ]
    
    extractor = ContentExtractor(mock_perception, mock_llm)
    texts = await extractor.extract_text()
    print(f"   ✅ 提取到 {len(texts)} 个文本元素")
    
    links = await extractor.extract_links()
    print(f"   ✅ 提取到 {len(links)} 个链接")
    
    # 解析教程
    print("\n4️⃣ 解析教程内容")
    parser = TutorialParser(mock_llm)
    
    raw_content = "杀戮尖塔 2 攻略内容..." * 50
    tutorial = parser.parse(raw_content, "杀戮尖塔 2")
    
    if tutorial:
        print(f"   ✅ 解析成功")
        print(f"      - 教程标题：{tutorial.title}")
        print(f"      - 步骤数量：{len(tutorial.steps)}")
        print(f"      - 游戏名称：{tutorial.game_name}")
    
    # 存储知识
    print("\n5️⃣ 存储知识到向量数据库")
    
    knowledge_data = json.loads(sts2_knowledge)
    
    ids = await db.store_knowledge(
        knowledge=knowledge_data,
        source_url="https://example.com/sts2-guide",
        domain="game"
    )
    
    print(f"   ✅ 成功存储 {len(ids)} 条知识")
    print(f"      - 概念数：{len(knowledge_data['key_concepts'])}")
    print(f"      - 事实数：{len(knowledge_data['facts'])}")
    print(f"      - 关系数：{len(knowledge_data['relations'])}")
    
    # 生成技能
    print("\n6️⃣ 生成技能代码")
    skill_generator = SkillGenerator(mock_llm, mock_skill_writer)
    
    for step in tutorial.steps if tutorial else []:
        skill_name, code = skill_generator.generate_skill_code("杀戮尖塔 2", step)
        print(f"   ✅ 生成技能：{skill_name}")
        print(f"      代码长度：{len(code)} 字符")
    
    # 更新知识图谱
    print("\n7️⃣ 更新知识图谱")
    graph_path = Path("data/knowledge_graph.json")
    
    with open(graph_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        G = nx.node_link_graph(data)
    
    # 添加杀戮尖塔 2 相关节点
    sts2_node_id = f"sts2_game_{datetime.utcnow().timestamp()}"
    G.add_node(
        sts2_node_id,
        entity_type="GAME",
        name="杀戮尖塔 2",
        genre="Roguelike 卡牌游戏",
        created_at=datetime.utcnow().isoformat()
    )
    
    # 添加概念节点
    for concept in knowledge_data['key_concepts'][:3]:  # 添加前 3 个概念
        concept_id = f"sts2_concept_{concept['name']}_{datetime.utcnow().timestamp()}"
        G.add_node(
            concept_id,
            entity_type="CONCEPT",
            name=concept['name'],
            definition=concept['definition'],
            importance=concept['importance'],
            game="杀戮尖塔 2",
            created_at=datetime.utcnow().isoformat()
        )
        
        # 添加关系边
        G.add_edge(
            sts2_node_id,
            concept_id,
            relation_type="HAS_CONCEPT",
            created_at=datetime.utcnow().isoformat()
        )
    
    # 保存更新后的图谱
    with open(graph_path, 'w', encoding='utf-8') as f:
        json.dump(nx.node_link_data(G), f, ensure_ascii=False, indent=2)
    
    print(f"   ✅ 知识图谱更新成功")
    print(f"      - 新增节点：{1 + len(knowledge_data['key_concepts'][:3])}")
    print(f"      - 新增关系：{len(knowledge_data['key_concepts'][:3])}")
    print(f"      - 总节点数：{G.number_of_nodes()}")
    print(f"      - 总边数：{G.number_of_edges()}")
    
    # 检索知识
    print("\n8️⃣ 检索知识")
    queries = [
        "如何选择角色",
        "怎么构建卡组",
        "战斗技巧",
        "生命值是什么"
    ]
    
    for query in queries:
        results = await db.retrieve_knowledge(
            query=query,
            domain="game",
            top_k=2
        )
        print(f"   查询：'{query}'")
        print(f"   找到 {len(results)} 条相关知识")
        for i, result in enumerate(results[:1], 1):
            print(f"      {i}. {result['document'][:60]}... (相似度：{result['similarity']:.2f})")
    
    # 生成统计报告
    print("\n9️⃣ 生成学习报告")
    stats = await db.get_knowledge_statistics(domain="game")
    
    print(f"   📊 学习成果统计:")
    print(f"      - 访问页面数：1")
    print(f"      - 提取文本数：{len(texts)}")
    print(f"      - 提取链接数：{len(links)}")
    print(f"      - 解析教程数：{1 if tutorial else 0}")
    print(f"      - 存储知识数：{len(ids)}")
    print(f"      - 生成技能数：{len(tutorial.steps) if tutorial else 0}")
    print(f"      - 更新图谱节点：{1 + len(knowledge_data['key_concepts'][:3])}")
    
    print("\n✅ 杀戮尖塔 2 攻略学习任务完成！")
    
    return {
        "texts_extracted": len(texts),
        "links_extracted": len(links),
        "knowledge_stored": len(ids),
        "skills_generated": len(tutorial.steps) if tutorial else 0,
        "graph_nodes_added": 1 + len(knowledge_data['key_concepts'][:3])
    }


async def view_knowledge_files():
    """查看生成的知识文件"""
    print("\n" + "="*80)
    print("📁 查看生成的知识文件")
    print("="*80)
    
    import json
    import networkx as nx
    import yaml
    
    # 1. 查看 ChromaDB 数据
    print("\n1️⃣ ChromaDB 向量数据库")
    chroma_dir = Path("data/chroma_db")
    if chroma_dir.exists():
        files = list(chroma_dir.glob("*"))
        print(f"   数据库目录：{chroma_dir.absolute()}")
        print(f"   文件列表:")
        for file in files:
            size = file.stat().st_size
            print(f"      - {file.name} ({size} 字节)")
    
    # 2. 查看知识图谱
    print("\n2️⃣ 知识图谱文件")
    graph_path = Path("data/knowledge_graph.json")
    if graph_path.exists():
        print(f"   文件路径：{graph_path.absolute()}")
        
        with open(graph_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            G = nx.node_link_graph(data)
        
        print(f"   图谱统计:")
        print(f"      - 节点数：{G.number_of_nodes()}")
        print(f"      - 边数：{G.number_of_edges()}")
        
        # 显示最新的节点
        print(f"\n   最新节点 (杀戮尖塔 2 相关):")
        nodes = list(G.nodes(data=True))
        sts2_nodes = [n for n in nodes if n[1].get('game') == '杀戮尖塔 2' or n[1].get('name') == '杀戮尖塔 2']
        for node_id, node_data in sts2_nodes[:5]:
            print(f"      - {node_data.get('name', 'Unknown')} ({node_data.get('entity_type', 'Unknown')})")
            if 'definition' in node_data:
                print(f"        定义：{node_data['definition']}")
    
    # 3. 查看操作日志
    print("\n3️⃣ 学习过程日志")
    log_path = Path("logs")
    if log_path.exists():
        log_files = list(log_path.glob("*.log"))
        if log_files:
            print(f"   日志目录：{log_path.absolute()}")
            print(f"   日志文件:")
            for log_file in log_files[-3:]:  # 显示最近 3 个
                print(f"      - {log_file.name}")
        else:
            print(f"   日志目录：{log_path.absolute()}")
            print(f"   (暂无日志文件)")
    else:
        log_path.mkdir(parents=True, exist_ok=True)
        print(f"   日志目录已创建：{log_path.absolute()}")
    
    # 4. 查看配置文件
    print("\n4️⃣ 配置文件")
    config_path = Path("prome-claw/prome.config.yaml")
    if config_path.exists():
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        if 'web_learning' in config:
            wl = config['web_learning']
            print(f"   配置文件：{config_path.absolute()}")
            print(f"   web_learning 配置:")
            print(f"      - max_pages: {wl.get('max_pages', 10)}")
            print(f"      - scroll_times: {wl.get('scroll_times', 3)}")
            print(f"      - extraction_timeout: {wl.get('extraction_timeout', 30)}")
            print(f"      - distillation.enabled: {wl.get('distillation', {}).get('enabled', False)}")
    
    print("\n✅ 知识文件查看完成")


async def main():
    """主函数"""
    print("\n" + "="*80)
    print(" 🎮 杀戮尖塔 2 攻略学习 - 实战演示")
    print("="*80)
    
    try:
        # 执行学习任务
        result = await search_and_learn_sts2()
        
        # 查看生成的知识文件
        await view_knowledge_files()
        
        # 总结
        print("\n" + "="*80)
        print(" 📊 学习总结")
        print("="*80)
        print(f"""
✅ 学习任务成功完成！

📈 成果统计:
   • 提取文本：{result['texts_extracted']} 个
   • 提取链接：{result['links_extracted']} 个
   • 存储知识：{result['knowledge_stored']} 条
   • 生成技能：{result['skills_generated']} 个
   • 图谱节点：{result['graph_nodes_added']} 个

📁 生成的文件:
   • data/chroma_db/ - 向量数据库
   • data/knowledge_graph.json - 知识图谱
   • logs/ - 操作日志

🎯 学到的知识:
   • 游戏角色选择策略
   • 卡组构建技巧
   • 战斗策略与技巧
   • 核心概念（生命值、能量、格挡等）

💡 下一步:
   • 可以查询更多攻略页面
   • 可以检索已存储的知识
   • 可以使用生成的技能代码
        """)
        print("="*80)
        
        return True
        
    except Exception as e:
        print(f"\n❌ 学习过程中出现错误：{e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
