"""
展示PROME提炼的知识
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prome.memory.chroma_vector_db import ChromaVectorDB
from prome.world_state.sqlite_store import SQLiteStore


async def main():
    print("=" * 70)
    print("PROME 提炼的知识展示")
    print("=" * 70)
    print()
    
    # 1. 查看世界状态图中的状态
    print("[1] 世界状态图 - 已探索的状态")
    print("-" * 50)
    
    store = SQLiteStore("data/world_state.db")
    await store.initialize()
    
    states = await store.get_all_states()
    print(f"  总状态数: {len(states)}")
    
    if states:
        print()
        print("  最近5个状态:")
        for i, state in enumerate(states[:5]):
            print(f"    {i+1}. ID: {state.state_id[:16]}...")
            print(f"       环境: {state.env}")
            print(f"       元素数: {len(state.elements)}")
            print(f"       探索比例: {state.explored_ratio:.2%}")
            print()
    
    # 2. 查看记忆系统中的知识
    print("[2] 记忆系统 - 向量存储的知识")
    print("-" * 50)
    
    chroma = ChromaVectorDB("data/chroma_db")
    
    # 错误案例
    errors = chroma.error_collection.get(limit=5)
    print(f"  错误案例: {len(errors['ids'])} 条")
    if errors['ids']:
        for i, doc in enumerate(errors['documents'][:3]):
            print(f"    {i+1}. {doc[:100]}...")
    
    print()
    
    # 成功案例
    successes = chroma.success_collection.get(limit=5)
    print(f"  成功案例: {len(successes['ids'])} 条")
    if successes['ids']:
        for i, doc in enumerate(successes['documents'][:3]):
            print(f"    {i+1}. {doc[:100]}...")
    
    print()
    
    # 假设
    hypotheses = chroma.hypothesis_collection.get(limit=5)
    print(f"  假设记录: {len(hypotheses['ids'])} 条")
    if hypotheses['ids']:
        for i, doc in enumerate(hypotheses['documents'][:3]):
            print(f"    {i+1}. {doc[:100]}...")
    
    print()
    
    # 3. 查看日志
    print("[3] 执行日志 - L0原始日志")
    print("-" * 50)
    
    try:
        logs = await store.get_logs("any", "L0")
        print(f"  L0日志数: {len(logs)}")
        if logs:
            for i, log in enumerate(logs[:3]):
                print(f"    {i+1}. {log[:100]}...")
    except Exception as e:
        print(f"  查询失败: {e}")
    
    print()
    
    # 4. 查看边（动作）
    print("[4] 世界状态图 - 动作边")
    print("-" * 50)
    
    if states:
        edges = await store.get_edges_from(states[0].state_id)
        print(f"  从状态 {states[0].state_id[:16]}... 出发的边: {len(edges)} 条")
        for i, edge in enumerate(edges[:3]):
            print(f"    {i+1}. 动作: {edge.action}")
            print(f"       访问次数: {edge.visits}")
            print(f"       平均奖励: {edge.avg_reward:.2f}")
    
    print()
    print("=" * 70)
    print("知识展示完成")
    print("=" * 70)
    
    await store.close()


if __name__ == "__main__":
    asyncio.run(main())
