"""
T1/T2/T3 测试脚本
"""
import asyncio
from src.prome.meta.controller import MetaController, MetaConfig

async def test():
    cfg = MetaConfig(max_loop_hz=2.0, goal_check_interval=2)
    ctrl = MetaController(cfg)
    
    t1 = await ctrl.run_task('打开记事本', max_steps=10)
    print(f'T1: {t1.status.value}, steps={t1.steps_executed}, time={t1.elapsed_seconds():.1f}s')
    
    t2 = await ctrl.run_task('在记事本中输入 hello', max_steps=20)
    print(f'T2: {t2.status.value}, steps={t2.steps_executed}, time={t2.elapsed_seconds():.1f}s')
    
    t3 = await ctrl.run_task('关闭记事本', max_steps=10)
    print(f'T3: {t3.status.value}, steps={t3.steps_executed}, time={t3.elapsed_seconds():.1f}s')

asyncio.run(test())
