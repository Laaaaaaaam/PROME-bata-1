print("开始导入...")
import time
start = time.time()

print("导入task_queue...")
from prome.core.task_queue import TaskScheduler

print(f"导入完成，耗时: {(time.time() - start)*1000:.2f}ms")

print("创建调度器...")
start = time.time()
scheduler = TaskScheduler()
print(f"创建完成，耗时: {(time.time() - start)*1000:.2f}ms")

print("测试完成")
