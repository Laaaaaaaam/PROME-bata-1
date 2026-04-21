"""
批量测试STS2文档学习
验证所有创建的文档都能被学习系统正确解析
运行: python docs/examples/test_sts2_docs_learning.py
"""
import asyncio
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.prome.learning.sources.local_doc_learning import LocalDocLearningSource
from src.prome.learning.types import LearningTask, LearningTaskType


# 测试文档列表
TEST_DOCS = [
    {
        "name": "基础游戏机制",
        "file": "sts2-basic-mechanics.md",
        "description": "从基础机制文档学习"
    },
    {
        "name": "卡牌与遗物系统",
        "file": "sts2-cards-relics.md",
        "description": "从卡牌系统文档学习"
    },
    {
        "name": "角色与卡组构建",
        "file": "sts2-characters-builds.md",
        "description": "从角色指南文档学习"
    },
    {
        "name": "战斗策略与技巧",
        "file": "sts2-battle-strategy.md",
        "description": "从战斗策略文档学习"
    },
]


async def test_single_doc(source, doc_info):
    """测试单个文档的学习"""
    doc_path = os.path.join(os.path.dirname(__file__), doc_info["file"])
    
    print(f"\n{'=' * 60}")
    print(f"📄 测试文档: {doc_info['name']}")
    print(f"📂 文件路径: {doc_path}")
    print(f"{'=' * 60}")
    
    # 检查文件是否存在
    if not os.path.exists(doc_path):
        print(f"❌ 文件不存在: {doc_path}")
        return False
    
    # 创建学习任务
    task = LearningTask(
        task_id=f"sts2_{doc_info['file'].replace('.md', '')}",
        description=doc_info["description"],
        learning_type=LearningTaskType.DOCUMENTATION.value,
        target_name="杀戮尖塔2",
        local_path=doc_path
    )
    
    # 检查是否能处理
    can_handle = await source.can_handle(task)
    print(f"🔍 能否处理: {'✅ 是' if can_handle else '❌ 否'}")
    
    if not can_handle:
        print("❌ 学习源无法处理此任务")
        return False
    
    # 执行学习
    print("\n📚 开始学习...")
    result = await source.learn(task)
    
    print(f"\n📊 学习结果:")
    print(f"  ✅ 成功: {result.success}")
    print(f"  🎯 目标: {result.target_name}")
    print(f"  📖 知识点数量: {len(result.knowledge_items)}")
    print(f"  🔧 生成技能数: {result.skills_generated}")
    print(f"  ⏱️  耗时: {result.duration_seconds:.3f}s")
    
    if result.knowledge_items:
        print(f"\n  📋 学习到的知识点:")
        for i, item in enumerate(result.knowledge_items, 1):
            steps_count = len(item.get('steps', []))
            print(f"    {i}. {item.get('title', '未知')} ({steps_count}个步骤)")
    
    if result.errors:
        print(f"\n  ❌ 错误:")
        for error in result.errors:
            print(f"     - {error}")
    
    return result.success


async def test_all_docs():
    """批量测试所有文档"""
    print("=" * 60)
    print("批量测试《杀戮尖塔2》文档学习")
    print("=" * 60)
    
    # 创建学习源
    source = LocalDocLearningSource(llm_provider=None)
    print(f"\n✅ 学习源创建成功: {source.source_type}")
    
    # 统计结果
    results = []
    for doc_info in TEST_DOCS:
        success = await test_single_doc(source, doc_info)
        results.append({
            "name": doc_info["name"],
            "success": success
        })
    
    # 汇总结果
    print(f"\n{'=' * 60}")
    print("📊 测试汇总")
    print(f"{'=' * 60}")
    
    total = len(results)
    passed = sum(1 for r in results if r["success"])
    failed = total - passed
    
    for r in results:
        status = "✅ 通过" if r["success"] else "❌ 失败"
        print(f"  {status} - {r['name']}")
    
    print(f"\n总计: {total}个文档, {passed}个通过, {failed}个失败")
    
    if failed == 0:
        print("\n🎉 所有文档学习测试通过！")
    else:
        print(f"\n⚠️ 有{failed}个文档学习失败")


if __name__ == "__main__":
    asyncio.run(test_all_docs())
