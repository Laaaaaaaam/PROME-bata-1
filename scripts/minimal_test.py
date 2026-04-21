"""
最简单的性能测试
"""
import time
from prome.core.task_queue import TaskScheduler
from prome.core.async_schemas import AsyncTask, TaskPriority

print("测试调度器性能...")
scheduler = TaskScheduler()

times = []
for i in range(10):
    task = AsyncTask(name=f"task_{i}", priority=TaskPriority.MEDIUM)
    start = time.time()
    scheduler.submit(task)
    elapsed = (time.time() - start) * 1000
    times.append(elapsed)
    print(f"提交时间: {elapsed:.2f}ms")

print(f"\n平均: {sum(times)/len(times):.2f}ms")
print(f"最大: {max(times):.2f}ms")
print(f"最小: {min(times):.2f}ms")
