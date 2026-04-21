"""
真实场景闭环测试
测试目标: run_task() 在真实桌面场景中的完整执行
任务:
  T1: 打开记事本
  T2: 在记事本中输入 hello
  T3: 关闭记事本
"""
import sys
import os
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

async def run_real_test():
    print("=" * 60)
    print("真实场景闭环测试")
    print("=" * 60)
    
    from prome.meta.controller import MetaController, MetaConfig
    
    cfg = MetaConfig(
        env=["desktop"],
        max_loop_hz=2.0,  # 降低频率，避免 LLM 调用过快
        goal_check_interval=3,  # 每 3 帧检测一次目标
    )
    
    controller = MetaController(cfg)
    
    # T1: 打开记事本
    print("\n" + "=" * 60)
    print("T1: 打开记事本")
    print("=" * 60)
    task1 = await controller.run_task("打开记事本", max_steps=20)
    print(f"\nT1 结果:\n{task1.summary()}")
    
    await asyncio.sleep(2)  # 短暂休息
    
    # T2: 在记事本中输入 hello
    print("\n" + "=" * 60)
    print("T2: 在记事本中输入 hello")
    print("=" * 60)
    task2 = await controller.run_task("在记事本中输入 hello", max_steps=25)
    print(f"\nT2 结果:\n{task2.summary()}")
    
    await asyncio.sleep(2)
    
    # T3: 关闭记事本
    print("\n" + "=" * 60)
    print("T3: 关闭记事本")
    print("=" * 60)
    task3 = await controller.run_task("关闭记事本", max_steps=20)
    print(f"\nT3 结果:\n{task3.summary()}")
    
    # 总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    for i, t in enumerate([task1, task2, task3], 1):
        status = "✅" if t.status.value == "completed" else "❌"
        print(f"  T{i}: {status} {t.goal} — {t.status.value}, {t.steps_executed} 步, {t.elapsed_seconds():.1f}s")
        if t.reflection:
            print(f"     反思: {t.reflection[:100]}...")

asyncio.run(run_real_test())
