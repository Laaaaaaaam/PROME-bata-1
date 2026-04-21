"""
测试网页学习功能
使用PROME六大核心模块自主浏览网页学习杀戮尖塔2教程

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
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prome.meta.controller import MetaController, MetaConfig

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """主函数：测试网页学习功能"""
    
    print("=" * 70)
    print("PROME 网页学习测试 - 杀戮尖塔2教程")
    print("=" * 70)
    print()
    print("六大模块协作流程：")
    print("1. 感知管道 - 截屏、OCR识别网页内容")
    print("2. 三脑架构(Actor) - 模拟键鼠操作浏览器")
    print("3. 世界状态图 - 记录浏览状态和页面关系")
    print("4. 记忆系统 - 存储教程内容")
    print("5. LLM - 理解教程内容、生成技能代码")
    print("6. 四级蒸馏 - 提炼知识")
    print()
    print("-" * 70)
    print()
    
    cfg = MetaConfig(
        db_path="data/world_state.db",
        chroma_path="data/chroma_db",
        env=["web_learning", "slay_the_spire_2"],
        max_loop_hz=10.0,
        llm_timeout=30.0
    )
    
    ctrl = MetaController(cfg)
    
    try:
        print("[1/3] 初始化MetaController...")
        await ctrl.start()
        print("      ✓ MetaController已启动")
        print()
        
        print("[2/3] 开始网页学习任务...")
        print("      目标游戏: 杀戮尖塔2 (Slay the Spire 2)")
        print("      搜索关键词: 杀戮尖塔2 教程 攻略 新手指南")
        print()
        
        result = await ctrl.learn_from_web(
            game_name="杀戮尖塔2",
            max_pages=3
        )
        
        print("-" * 70)
        print()
        print("[3/3] 学习结果:")
        print()
        print(f"  成功状态: {'✓ 成功' if result['success'] else '✗ 失败'}")
        print(f"  游戏名称: {result['game_name']}")
        print(f"  访问页面: {result['pages_visited']} 页")
        print(f"  发现教程: {result['tutorials_found']} 个")
        print(f"  生成技能: {result['skills_generated']} 个")
        print(f"  注册技能: {result['skills_registered']} 个")
        print()
        
        if result['tutorial_urls']:
            print("  教程来源:")
            for url in result['tutorial_urls']:
                print(f"    - {url}")
            print()
        
        if result['errors']:
            print("  错误信息:")
            for err in result['errors']:
                print(f"    - {err}")
            print()
        
        print("-" * 70)
        print()
        
        if result['success']:
            print("✓ 网页学习任务完成！")
            print()
            print("知识已通过四级蒸馏系统提炼：")
            print("  L0 (原始日志) → L1 (房间知识) → L2 (会话知识) → L3 (跨游戏原则)")
        else:
            print("✗ 网页学习任务未完成，请检查错误信息")
        
    except Exception as e:
        logger.error(f"测试失败: {e}", exc_info=True)
        print(f"\n✗ 错误: {e}")
    
    finally:
        print()
        print("正在停止MetaController...")
        await ctrl.stop()
        print("✓ MetaController已停止")
    
    print()
    print("=" * 70)
    print("测试结束")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
