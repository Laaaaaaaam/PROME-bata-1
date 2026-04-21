import sys
import os
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'prome-claw'))

from sandbox import (
    SimulationEnvironment,
    TaskType,
    EnvironmentPool,
    PhysicsEngine,
    SimulationSandboxImpl
)
from core.types import Action, Hypothesis


async def demo_environment():
    print("=" * 60)
    print("演示 1: 基础环境使用")
    print("=" * 60)
    
    env = SimulationEnvironment(task_type=TaskType.SORTING)
    print(f"\n任务类型: {env.task_type.value}")
    print(f"任务描述: {env.get_task_description()}")
    print(f"可用动作: {env.get_available_actions()}")
    
    print("\n执行观察动作:")
    action = Action(skill_name="observe", parameters={"target": "all"})
    state, reward, done, info = env.step(action)
    print(f"  成功: {info['success']}")
    print(f"  奖励: {reward}")
    print(f"  步数: {info['step']}")
    
    print("\n执行移动动作:")
    action = Action(skill_name="move", parameters={"destination": {"x": 1.0, "y": 0.0, "z": 0.0}})
    state, reward, done, info = env.step(action)
    print(f"  成功: {info['success']}")
    print(f"  位置: {state.features['agent_position']}")


async def demo_all_task_types():
    print("\n" + "=" * 60)
    print("演示 2: 所有任务类型")
    print("=" * 60)
    
    task_types = [
        TaskType.SORTING,
        TaskType.NAVIGATION,
        TaskType.ASSEMBLY,
        TaskType.DATA_PROCESSING,
        TaskType.OBJECT_MANIPULATION
    ]
    
    for task_type in task_types:
        env = SimulationEnvironment(task_type=task_type)
        print(f"\n{task_type.value.upper()}:")
        print(f"  描述: {env.get_task_description()}")
        print(f"  对象数量: {len(env.objects)}")
        print(f"  最大步数: {env.max_steps}")


async def demo_environment_pool():
    print("\n" + "=" * 60)
    print("演示 3: 环境池使用")
    print("=" * 60)
    
    pool = EnvironmentPool(max_size=5, task_types=[TaskType.SORTING, TaskType.NAVIGATION])
    
    print("\n从池中获取环境:")
    env1 = await pool.acquire(TaskType.SORTING)
    print(f"  获取 SORTING 环境: {env1.task_type.value}")
    
    env2 = await pool.acquire(TaskType.NAVIGATION)
    print(f"  获取 NAVIGATION 环境: {env2.task_type.value}")
    
    print("\n释放环境回池:")
    await pool.release(env1)
    await pool.release(env2)
    print("  环境已释放")
    
    stats = pool.get_stats()
    print(f"\n池统计:")
    print(f"  总获取次数: {stats['total_acquired']}")
    print(f"  总释放次数: {stats['total_released']}")
    print(f"  池命中率: {stats['hit_rate']*100:.1f}%")
    
    print(f"\n池大小:")
    sizes = pool.get_pool_sizes()
    for task_type, size in sizes.items():
        print(f"  {task_type}: {size}")


async def demo_physics_engine():
    print("\n" + "=" * 60)
    print("演示 4: 物理引擎")
    print("=" * 60)
    
    engine = PhysicsEngine(config={"gravity": -9.81, "friction": 0.5})
    print(f"\n物理引擎配置:")
    config = engine.get_config()
    for key, value in config.items():
        print(f"  {key}: {value}")
    
    objects = [
        {"id": "obj1", "position": {"x": 0, "y": 10, "z": 0}},
        {"id": "obj2", "position": {"x": 5, "y": 10, "z": 0}}
    ]
    
    print("\n应用物理模拟:")
    processed = engine.apply_forces(objects)
    for obj in processed:
        print(f"  {obj['id']}: 位置={obj['position']}, 速度={obj.get('velocity', 'N/A')}")


async def demo_sandbox():
    print("\n" + "=" * 60)
    print("演示 5: 沙盒模拟器")
    print("=" * 60)
    
    sandbox = SimulationSandboxImpl()
    
    print("\n初始化沙盒环境:")
    sandbox.setup_environment({"initial_state": "test"})
    print("  环境已初始化")
    
    print("\n执行动作:")
    action = Action(skill_name="test", parameters={"param": "value"})
    result = sandbox.step(action)
    print(f"  成功: {result['success']}")
    
    print("\n沙盒统计:")
    stats = sandbox.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")


async def demo_complete_workflow():
    print("\n" + "=" * 60)
    print("演示 6: 完整工作流")
    print("=" * 60)
    
    pool = EnvironmentPool(max_size=3, task_types=[TaskType.SORTING])
    
    print("\n步骤 1: 从池中获取环境")
    env = await pool.acquire(TaskType.SORTING)
    print(f"  环境: {env.task_type.value}")
    
    print("\n步骤 2: 执行一系列动作")
    actions = [
        Action(skill_name="observe", parameters={"target": "all"}),
        Action(skill_name="move", parameters={"destination": {"x": 0, "y": 0, "z": 0}}),
        Action(skill_name="grab", parameters={"target_id": "obj_0"}),
    ]
    
    for i, action in enumerate(actions, 1):
        state, reward, done, info = env.step(action)
        print(f"  动作 {i}: {action.skill_name} -> 成功={info['success']}, 奖励={reward:.2f}")
        if done:
            break
    
    print("\n步骤 3: 重置环境")
    env.reset()
    print(f"  环境已重置，步数={env.step_count}")
    
    print("\n步骤 4: 释放回池")
    await pool.release(env)
    print("  环境已释放")
    
    print("\n步骤 5: 查看池状态")
    health = await pool.health_check()
    print(f"  健康状态: {health['status']}")
    print(f"  池利用率: {health['pools']['sorting']['utilization']*100:.0f}%")


async def main():
    print("\n" + "=" * 60)
    print("PROME 沙盒环境使用演示")
    print("=" * 60)
    
    await demo_environment()
    await demo_all_task_types()
    await demo_environment_pool()
    await demo_physics_engine()
    await demo_sandbox()
    await demo_complete_workflow()
    
    print("\n" + "=" * 60)
    print("演示完成！")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
