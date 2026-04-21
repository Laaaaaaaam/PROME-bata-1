"""
OPT-006 简化性能测试
直接测试核心功能，定位性能瓶颈
"""
import time
import threading
from prome.core.async_orchestrator import AsyncOrchestrator
from prome.core.async_schemas import SchedulerConfig, TaskType


def simple_task(value):
    """简单任务"""
    return value * 2


def test_submit_performance():
    """测试任务提交性能"""
    print("\n=== 测试任务提交性能 ===")
    
    config = SchedulerConfig(
        max_concurrent_tasks=10,
        enable_priority_queue=True,
        enable_dependency_resolution=False
    )
    
    orchestrator = AsyncOrchestrator(config)
    
    submit_times = []
    
    for i in range(10):
        start = time.time()
        task_id = orchestrator.submit(
            simple_task, i,
            name=f"test_task_{i}",
            task_type=TaskType.IO_BOUND
        )
        elapsed = (time.time() - start) * 1000
        submit_times.append(elapsed)
        print(f"任务 {i} 提交时间: {elapsed:.2f}ms")
    
    avg_time = sum(submit_times) / len(submit_times)
    print(f"\n平均提交时间: {avg_time:.2f}ms")
    print(f"最大提交时间: {max(submit_times):.2f}ms")
    print(f"最小提交时间: {min(submit_times):.2f}ms")
    
    orchestrator._pool_manager.shutdown_all()


def test_execution_performance():
    """测试任务执行性能"""
    print("\n=== 测试任务执行性能 ===")
    
    config = SchedulerConfig(
        max_concurrent_tasks=10,
        enable_priority_queue=True,
        enable_dependency_resolution=False
    )
    
    orchestrator = AsyncOrchestrator(config)
    orchestrator.start()
    
    task_ids = []
    start_time = time.time()
    
    for i in range(10):
        task_id = orchestrator.submit(
            simple_task, i,
            name=f"test_task_{i}",
            task_type=TaskType.IO_BOUND
        )
        task_ids.append(task_id)
        print(f"提交任务 {i}: {task_id}")
    
    print(f"\n等待任务完成...")
    
    for i, task_id in enumerate(task_ids):
        try:
            result = orchestrator.wait_for_result(task_id, timeout=10)
            print(f"任务 {i} 完成: {result.result}, 耗时: {result.execution_time:.2f}s")
        except Exception as e:
            print(f"任务 {i} 失败: {e}")
    
    total_time = time.time() - start_time
    print(f"\n总耗时: {total_time:.2f}s")
    print(f"吞吐量: {len(task_ids) / total_time:.2f} tasks/s")
    
    orchestrator.stop()


def test_scheduler_performance():
    """测试调度器性能"""
    print("\n=== 测试调度器性能 ===")
    
    from prome.core.task_queue import TaskScheduler
    from prome.core.async_schemas import AsyncTask, TaskPriority
    
    scheduler = TaskScheduler(
        max_queue_size=1000,
        enable_priority=True,
        enable_dependencies=False
    )
    
    submit_times = []
    
    for i in range(100):
        task = AsyncTask(
            name=f"test_task_{i}",
            priority=TaskPriority.MEDIUM
        )
        
        start = time.time()
        success = scheduler.submit(task)
        elapsed = (time.time() - start) * 1000
        submit_times.append(elapsed)
    
    avg_time = sum(submit_times) / len(submit_times)
    print(f"调度器平均提交时间: {avg_time:.2f}ms")
    print(f"调度器最大提交时间: {max(submit_times):.2f}ms")
    print(f"调度器最小提交时间: {min(submit_times):.2f}ms")


def test_pool_performance():
    """测试资源池性能"""
    print("\n=== 测试资源池性能 ===")
    
    from prome.core.resource_pool import DynamicPool, PoolConfig
    from prome.core.async_schemas import AsyncTask
    
    config = PoolConfig(
        pool_name="test_pool",
        pool_type="thread",
        min_workers=4,
        max_workers=10,
        auto_scale=False
    )
    
    pool = DynamicPool(config)
    
    submit_times = []
    
    for i in range(10):
        task = AsyncTask(name=f"test_task_{i}")
        
        start = time.time()
        future = pool.submit(task, simple_task, i)
        elapsed = (time.time() - start) * 1000
        submit_times.append(elapsed)
        
        result = future.result(timeout=5)
        print(f"任务 {i} 结果: {result}")
    
    avg_time = sum(submit_times) / len(submit_times)
    print(f"\n资源池平均提交时间: {avg_time:.2f}ms")
    print(f"资源池最大提交时间: {max(submit_times):.2f}ms")
    print(f"资源池最小提交时间: {min(submit_times):.2f}ms")
    
    pool.shutdown()


if __name__ == "__main__":
    print("=" * 60)
    print("OPT-006 简化性能测试")
    print("=" * 60)
    
    test_submit_performance()
    test_scheduler_performance()
    test_pool_performance()
    test_execution_performance()
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
