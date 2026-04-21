"""
真实环境学习示例 - 无需浏览器和 OCR
仅使用 LLM 进行知识学习

使用方法:
1. 配置 LLM（本地 Ollama 或云端 API）
2. 运行：python tests/real_simple_learning.py
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))


async def test_with_mock_llm():
    """使用模拟 LLM 测试流程（无需配置）"""
    print("\n" + "="*80)
    print("🧪 模拟 LLM 测试 - 验证流程")
    print("="*80)
    
    from unittest.mock import Mock
    from src.prome.browser.learning import TutorialParser, SkillGenerator
    from src.prome.memory.chroma_vector_db import ChromaVectorDB
    
    # 1. 创建模拟 LLM
    print("\n1️⃣ 创建模拟 LLM")
    mock_llm = Mock()
    
    # 模拟 LLM 返回
    mock_response = '''
    {
        "content_type": "tutorial",
        "domain": "game",
        "title": "杀戮尖塔 2 新手指南",
        "key_concepts": [
            {"name": "生命值", "definition": "角色的血量，归零时失败", "importance": 1.0},
            {"name": "能量", "definition": "每回合用于出牌的资源", "importance": 0.95},
            {"name": "格挡", "definition": "阻挡伤害的防御值", "importance": 0.9}
        ],
        "steps": [
            {
                "step_number": 1,
                "title": "选择角色",
                "description": "游戏开始时选择一名角色",
                "actions": [{"type": "click", "target": "character"}],
                "tips": ["新手推荐铁甲战士"]
            },
            {
                "step_number": 2,
                "title": "构建卡组",
                "description": "在冒险中收集卡牌",
                "actions": [{"type": "click", "target": "card"}],
                "tips": ["优先移除打击和防御"]
            }
        ],
        "facts": [
            "杀戮尖塔 2 是 Roguelike 卡牌游戏",
            "游戏有三个章节",
            "可以通过遗物获得特殊能力"
        ],
        "relations": []
    }
    '''
    mock_llm.generate.return_value = mock_response
    
    print("   ✅ 模拟 LLM 创建成功")
    
    # 2. 初始化组件
    print("\n2️⃣ 初始化组件")
    
    parser = TutorialParser(mock_llm)
    generator = SkillGenerator(mock_llm, None)
    db = ChromaVectorDB(persist_directory="data/chroma_db")
    
    print("   ✅ TutorialParser 就绪")
    print("   ✅ SkillGenerator 就绪")
    print("   ✅ ChromaDB 就绪")
    
    # 3. 解析教程
    print("\n3️⃣ 解析教程内容")
    
    sample_content = "杀戮尖塔 2 攻略内容..." * 20
    tutorial = parser.parse(sample_content, "杀戮尖塔 2")
    
    if tutorial:
        print(f"   ✅ 解析成功")
        print(f"      标题：{tutorial.title}")
        print(f"      步骤数：{len(tutorial.steps)}")
        print(f"      游戏：{tutorial.game_name}")
    else:
        print("   ⚠️  解析失败")
        return False
    
    # 4. 存储知识
    print("\n4️⃣ 存储知识到数据库")
    
    knowledge = {
        "key_concepts": [
            {"name": "生命值", "definition": "角色的血量，归零时失败", "importance": 1.0},
            {"name": "能量", "definition": "每回合用于出牌的资源", "importance": 0.95},
            {"name": "格挡", "definition": "阻挡伤害的防御值", "importance": 0.9}
        ],
        "facts": [
            "杀戮尖塔 2 是 Roguelike 卡牌游戏",
            "游戏有三个章节",
            "可以通过遗物获得特殊能力"
        ],
        "relations": []
    }
    
    ids = await db.store_knowledge(
        knowledge=knowledge,
        source_url="https://example.com/sts2-guide",
        domain="game"
    )
    
    print(f"   ✅ 存储成功：{len(ids)} 条知识")
    
    # 5. 生成技能
    print("\n5️⃣ 生成技能代码")
    
    for step in tutorial.steps:
        skill_name, code = generator.generate_skill_code("杀戮尖塔 2", step)
        print(f"   ✅ {skill_name}")
        print(f"      代码长度：{len(code)} 字符")
    
    # 6. 检索知识
    print("\n6️⃣ 检索知识")
    
    queries = ["生命值是什么", "如何构建卡组"]
    for query in queries:
        results = await db.retrieve_knowledge(
            query=query,
            domain="game",
            top_k=2
        )
        print(f"   查询：'{query}'")
        print(f"   找到 {len(results)} 条结果")
        if results:
            print(f"      最佳匹配：{results[0]['document'][:50]}...")
    
    print("\n✅ 模拟测试完成！")
    return True


async def test_with_real_llm():
    """使用真实 LLM 测试（需要配置）"""
    print("\n" + "="*80)
    print("🤖 真实 LLM 测试")
    print("="*80)
    
    try:
        from src.prome.core.llm_provider import LLMProvider
        from src.prome.browser.learning import TutorialParser, SkillGenerator
        from src.prome.memory.chroma_vector_db import ChromaVectorDB
        
        print("\n1️⃣ 初始化真实 LLM")
        
        llm = LLMProvider()
        print(f"   ✅ LLM 初始化成功")
        print(f"      模型：{llm.model}")
        
        # 测试 LLM
        print("\n2️⃣ 测试 LLM 连接")
        
        test_prompt = "请用一句话介绍杀戮尖塔 2"
        print(f"   问题：{test_prompt}")
        
        response = llm.generate(test_prompt)
        print(f"   回答：{response[:100]}...")
        
        # 初始化其他组件
        print("\n3️⃣ 初始化其他组件")
        
        parser = TutorialParser(llm)
        generator = SkillGenerator(llm, None)
        db = ChromaVectorDB(persist_directory="data/chroma_db")
        
        print("   ✅ 所有组件就绪")
        
        # 解析真实内容
        print("\n4️⃣ 解析教程内容")
        
        sample_content = """
        杀戮尖塔 2 新手入门指南
        
        第一章：选择你的角色
        游戏开始时，你需要选择一个角色。推荐新手选择铁甲战士，他的卡牌简单易懂。
        
        第二章：构建卡组
        在冒险过程中，你会获得新的卡牌。优先移除初始的打击和防御，加入更强大的卡牌。
        
        第三章：战斗技巧
        注意敌人的意图，合理使用格挡。能量管理很重要，不要浪费每回合的能量。
        """
        
        tutorial = parser.parse(sample_content, "杀戮尖塔 2")
        
        if tutorial:
            print(f"   ✅ 解析成功")
            print(f"      标题：{tutorial.title}")
            print(f"      步骤数：{len(tutorial.steps)}")
        else:
            print("   ⚠️  解析失败")
        
        # 生成技能
        print("\n5️⃣ 生成技能代码")
        
        if tutorial and tutorial.steps:
            for step in tutorial.steps[:2]:
                skill_name, code = generator.generate_skill_code("杀戮尖塔 2", step)
                print(f"   ✅ {skill_name}")
        
        print("\n✅ 真实 LLM 测试完成！")
        return True
        
    except ImportError:
        print("\n❌ LLMProvider 未配置")
        print("\n请配置 LLM:")
        print("   方案 1: 本地 Ollama")
        print("      ollama pull qwen2.5:7b")
        print("      ollama serve")
        print("\n   方案 2: 云端 API")
        print("      设置环境变量：OPENAI_API_KEY 或 ZHIPUAI_API_KEY")
        print("\n然后重新运行此脚本")
        return False
    
    except Exception as e:
        print(f"\n❌ 错误：{e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """主函数"""
    print("\n" + "="*80)
    print(" 🎮 真实环境学习示例")
    print(" 从模拟到真实的完整指南")
    print("="*80)
    
    # 1. 先运行模拟测试
    print("\n【第一部分】模拟 LLM 测试")
    mock_success = await test_with_mock_llm()
    
    # 2. 再运行真实测试
    print("\n\n【第二部分】真实 LLM 测试")
    real_success = await test_with_real_llm()
    
    # 3. 总结
    print("\n" + "="*80)
    print(" 📊 测试总结")
    print("="*80)
    
    if mock_success:
        print("✅ 模拟测试：成功")
    else:
        print("❌ 模拟测试：失败")
    
    if real_success:
        print("✅ 真实测试：成功")
    else:
        print("⚠️  真实测试：未配置 LLM（正常）")
    
    print("\n" + "="*80)
    print(" 📚 下一步")
    print("="*80)
    print("""
    1. 查看配置指南:
       docs/real-environment-guide.md
    
    2. 配置 LLM:
       - 本地：安装 Ollama (ollama.ai)
       - 云端：申请 API Key (智谱/OpenAI)
    
    3. 运行真实学习:
       python tests/real_sts2_learning.py
    
    4. 自定义任务:
       编辑 tests/real_sts2_learning.py 中的参数
    """)
    print("="*80)


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
