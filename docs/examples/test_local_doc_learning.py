"""
测试本地文档学习源
运行: python docs/examples/test_local_doc_learning.py
"""
import asyncio
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.prome.learning.sources.local_doc_learning import LocalDocLearningSource
from src.prome.learning.types import LearningTask, LearningTaskType


async def test_doc_learning():
    """测试文档学习功能"""
    print("=" * 60)
    print("测试本地文档学习源")
    print("=" * 60)
    
    # 创建学习源
    source = LocalDocLearningSource(llm_provider=None)
    print(f"\n✅ 学习源创建成功: {source.source_type}")
    
    # 文档路径
    doc_path = os.path.join(os.path.dirname(__file__), "test-game-guide.md")
    print(f"📄 测试文档: {doc_path}")
    
    # 创建学习任务
    task = LearningTask(
        task_id="test_doc_001",
        description="从Markdown文档学习游戏操作",
        learning_type=LearningTaskType.DOCUMENTATION.value,
        target_name="测试游戏",
        local_path=doc_path
    )
    
    # 检查是否能处理
    can_handle = await source.can_handle(task)
    print(f"🔍 能否处理: {'✅ 是' if can_handle else '❌ 否'}")
    
    if can_handle:
        # 执行学习
        print("\n📚 开始学习...")
        result = await source.learn(task)
        
        print(f"\n{'=' * 60}")
        print("学习结果")
        print(f"{'=' * 60}")
        print(f"✅ 成功: {result.success}")
        print(f"🎯 目标: {result.target_name}")
        print(f"📖 知识点数量: {len(result.knowledge_items)}")
        print(f"🔧 生成技能数: {result.skills_generated}")
        print(f"⏱️  耗时: {result.duration_seconds:.2f}s")
        
        if result.knowledge_items:
            print(f"\n📋 学习到的知识点:")
            for i, item in enumerate(result.knowledge_items, 1):
                print(f"\n  {i}. {item.get('title', '未知')}")
                if 'steps' in item:
                    for j, step in enumerate(item['steps'], 1):
                        print(f"     {j}. {step}")
        
        if result.errors:
            print(f"\n❌ 错误:")
            for error in result.errors:
                print(f"   - {error}")
        
        print(f"\n{'=' * 60}")
        
    else:
        print("❌ 学习源无法处理此任务")


if __name__ == "__main__":
    asyncio.run(test_doc_learning())
