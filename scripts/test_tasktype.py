"""快速测试 TaskType 修复"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prome.sandbox.environment import TaskType, SimulationEnvironment

print("测试 TaskType.WEB_LEARNING...")
print(f"  TaskType.WEB_LEARNING = {TaskType.WEB_LEARNING}")
print(f"  TaskType.WEB_LEARNING.value = {TaskType.WEB_LEARNING.value}")

print("\n创建 SimulationEnvironment...")
env = SimulationEnvironment(task_type=TaskType.WEB_LEARNING)
print(f"  任务类型: {env.task_type.value}")
print(f"  目标: {env.goal.description}")
print(f"  对象数: {len(env.objects)}")

print("\n✓ TaskType 修复成功!")
