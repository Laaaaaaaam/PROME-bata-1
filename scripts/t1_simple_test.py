"""
T1 简化测试 - 快速验证打开记事本功能
"""
import sys
import os
import asyncio
import logging

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(name)s:%(message)s')

async def run_t1_test():
    print("=" * 60)
    print("T1: 打开记事本（简化测试）")
    print("=" * 60)
    
    from prome.meta.controller import MetaController, MetaConfig
    
    cfg = MetaConfig(
        env=["desktop"],
        max_loop_hz=2.0,
        goal_check_interval=3,
    )
    
    controller = MetaController(cfg)
    
    task1 = await controller.run_task("打开记事本", max_steps=10)
    print(f"\nT1 结果:")
    print(f"  状态: {task1.status.value}")
    print(f"  步数: {task1.steps_executed}")
    print(f"  耗时: {task1.elapsed_seconds():.1f}s")
    
    if task1.execution_log:
        print(f"\n执行日志（前 5 步）:")
        for i, log in enumerate(task1.execution_log[:5]):
            print(f"  Step {i}: {log}")
    
    if task1.reflection:
        print(f"\n反思: {task1.reflection[:200]}")

asyncio.run(run_t1_test())
