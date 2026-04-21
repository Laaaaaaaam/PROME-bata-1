"""
测试资源池警告修复
"""
from prome.core.async_orchestrator import AsyncOrchestrator
from prome.core.async_schemas import SchedulerConfig, TaskType

print("测试资源池重复使用...")

config = SchedulerConfig(max_concurrent_tasks=10)
orchestrator = AsyncOrchestrator(config)

def simple_task(value):
    return value * 2

print("\n提交10个任务...")
for i in range(10):
    task_id = orchestrator.submit(
        simple_task, i,
        name=f"task_{i}",
        task_type=TaskType.IO_BOUND
    )
    print(f"任务 {i} 提交成功: {task_id}")

print("\n如果上面没有'资源池已存在'警告，说明修复成功！")

orchestrator._pool_manager.shutdown_all()
print("\n测试完成")
