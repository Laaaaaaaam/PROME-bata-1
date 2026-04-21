"""
异步任务调度系统使用示例
演示如何使用AsyncOrchestrator进行任务调度
"""
import time
import asyncio
from prome.core import (
    AsyncOrchestrator,
    SchedulerConfig,
    PoolConfig,
    TaskPriority,
    TaskType,
    RetryPolicy
)


def example_basic_usage():
    """基本使用示例"""
    print("\n" + "="*70)
    print("示例1: 基本任务提交和执行")
    print("="*70)
    
    config = SchedulerConfig(
        max_concurrent_tasks=5
    )
    
    orchestrator = AsyncOrchestrator(config)
    orchestrator.start()
    
    def compute_task(x, y):
        """计算任务"""
        time.sleep(0.5)
        return x + y
    
    task_id = orchestrator.submit(
        compute_task, 10, 20,
        name="compute_example",
        priority=TaskPriority.HIGH
    )
    
    print(f"任务已提交: {task_id}")
    
    result = orchestrator.wait_for_result(task_id, timeout=10)
    
    print(f"任务结果: {result.result}")
    print(f"执行时间: {result.execution_time:.2f}s")
    
    orchestrator.stop()


def example_priority_queue():
    """优先级队列示例"""
    print("\n" + "="*70)
    print("示例2: 任务优先级调度")
    print("="*70)
    
    config = SchedulerConfig(
        max_concurrent_tasks=1,
        enable_priority_queue=True
    )
    
    orchestrator = AsyncOrchestrator(config)
    orchestrator.start()
    
    execution_order = []
    
    def record_task(name):
        execution_order.append(name)
        time.sleep(0.2)
        return name
    
    orchestrator.submit(record_task, "LOW", name="low_task", priority=TaskPriority.LOW)
    orchestrator.submit(record_task, "CRITICAL", name="critical_task", priority=TaskPriority.CRITICAL)
    orchestrator.submit(record_task, "HIGH", name="high_task", priority=TaskPriority.HIGH)
    orchestrator.submit(record_task, "MEDIUM", name="medium_task", priority=TaskPriority.MEDIUM)
    
    time.sleep(1.5)
    
    print(f"执行顺序: {execution_order}")
    print("说明: 高优先级任务优先执行")
    
    orchestrator.stop()


def example_retry_mechanism():
    """重试机制示例"""
    print("\n" + "="*70)
    print("示例3: 失败重试机制")
    print("="*70)
    
    config = SchedulerConfig(
        max_concurrent_tasks=5,
        default_retry_policy=RetryPolicy(
            max_retries=3,
            retry_delay=0.5,
            exponential_backoff=True
        )
    )
    
    orchestrator = AsyncOrchestrator(config)
    orchestrator.start()
    
    attempt_count = [0]
    
    def flaky_task():
        """模拟不稳定任务"""
        attempt_count[0] += 1
        print(f"  尝试次数: {attempt_count[0]}")
        
        if attempt_count[0] < 3:
            raise ConnectionError("模拟连接失败")
        
        return "成功!"
    
    task_id = orchestrator.submit(
        flaky_task,
        name="flaky_task",
        retry_policy=RetryPolicy(max_retries=5, retry_delay=0.3)
    )
    
    result = orchestrator.wait_for_result(task_id, timeout=15)
    
    print(f"最终结果: {result.result}")
    print(f"重试次数: {result.retry_count}")
    
    orchestrator.stop()


def example_dependencies():
    """任务依赖示例"""
    print("\n" + "="*70)
    print("示例4: 任务依赖关系")
    print("="*70)
    
    config = SchedulerConfig(
        max_concurrent_tasks=5,
        enable_dependency_resolution=True
    )
    
    orchestrator = AsyncOrchestrator(config)
    orchestrator.start()
    
    execution_log = []
    
    def task_a():
        execution_log.append("A")
        time.sleep(0.3)
        return "A完成"
    
    def task_b():
        execution_log.append("B")
        time.sleep(0.3)
        return "B完成"
    
    def task_c():
        execution_log.append("C")
        time.sleep(0.3)
        return "C完成(依赖A和B)"
    
    task_a_id = orchestrator.submit(task_a, name="task_A")
    task_b_id = orchestrator.submit(task_b, name="task_B")
    
    task_c_id = orchestrator.submit(
        task_c,
        name="task_C",
        dependencies=[task_a_id, task_b_id]
    )
    
    print("等待所有任务完成...")
    
    result_a = orchestrator.wait_for_result(task_a_id, timeout=10)
    result_b = orchestrator.wait_for_result(task_b_id, timeout=10)
    result_c = orchestrator.wait_for_result(task_c_id, timeout=10)
    
    print(f"执行顺序: {' -> '.join(execution_log)}")
    print(f"任务A结果: {result_a.result}")
    print(f"任务B结果: {result_b.result}")
    print(f"任务C结果: {result_c.result}")
    
    orchestrator.stop()


def example_concurrent_execution():
    """并发执行示例"""
    print("\n" + "="*70)
    print("示例5: 并发任务执行")
    print("="*70)
    
    config = SchedulerConfig(
        max_concurrent_tasks=10
    )
    
    orchestrator = AsyncOrchestrator(config)
    orchestrator.start()
    
    def concurrent_task(task_id):
        time.sleep(0.5)
        return f"任务{task_id}完成"
    
    start_time = time.time()
    task_ids = []
    
    for i in range(10):
        task_id = orchestrator.submit(
            concurrent_task, i,
            name=f"concurrent_task_{i}"
        )
        task_ids.append(task_id)
    
    print(f"已提交 {len(task_ids)} 个任务")
    
    results = []
    for task_id in task_ids:
        result = orchestrator.wait_for_result(task_id, timeout=10)
        results.append(result)
    
    elapsed = time.time() - start_time
    
    print(f"所有任务完成，总耗时: {elapsed:.2f}s")
    print(f"平均每个任务耗时: {elapsed/10:.2f}s")
    print(f"实际并发执行，比串行快约: {5/elapsed:.1f}倍")
    
    orchestrator.stop()


def example_performance_monitoring():
    """性能监控示例"""
    print("\n" + "="*70)
    print("示例6: 性能监控")
    print("="*70)
    
    config = SchedulerConfig(
        max_concurrent_tasks=10,
        metrics_collection_interval=1.0
    )
    
    orchestrator = AsyncOrchestrator(config)
    orchestrator.start()
    
    def monitored_task(x):
        time.sleep(0.1)
        return x * 2
    
    for i in range(20):
        orchestrator.submit(
            monitored_task, i,
            name=f"monitored_task_{i}"
        )
    
    time.sleep(3)
    
    status = orchestrator.get_status()
    metrics = orchestrator.get_performance_metrics()
    
    print("\n编排器状态:")
    print(f"  总任务数: {status['total_tasks']}")
    print(f"  活跃任务: {status['active_tasks']}")
    print(f"  队列大小: {status['queue_size']}")
    
    print("\n性能指标:")
    print(f"  提交任务数: {metrics['total_tasks_submitted']}")
    print(f"  完成任务数: {metrics['total_tasks_completed']}")
    print(f"  失败任务数: {metrics['total_tasks_failed']}")
    print(f"  吞吐量: {metrics['throughput_per_minute']:.2f} 任务/分钟")
    print(f"  成功率: {metrics['success_rate']:.2%}")
    
    orchestrator.stop()


def example_callbacks():
    """回调函数示例"""
    print("\n" + "="*70)
    print("示例7: 任务回调")
    print("="*70)
    
    orchestrator = AsyncOrchestrator()
    orchestrator.start()
    
    events = []
    
    def on_submitted(task):
        events.append(f"[提交] {task.name}")
    
    def on_completed(task):
        events.append(f"[完成] {task.name}, 结果: {task.result}")
    
    def on_failed(task):
        events.append(f"[失败] {task.name}, 错误: {task.error}")
    
    orchestrator.on_task_submitted(on_submitted)
    orchestrator.on_task_completed(on_completed)
    orchestrator.on_task_failed(on_failed)
    
    def callback_task(x):
        return x * 2
    
    task_id = orchestrator.submit(
        callback_task, 21,
        name="callback_example"
    )
    
    orchestrator.wait_for_result(task_id, timeout=5)
    
    time.sleep(0.5)
    
    print("事件记录:")
    for event in events:
        print(f"  {event}")
    
    orchestrator.stop()


def example_resource_pools():
    """资源池配置示例"""
    print("\n" + "="*70)
    print("示例8: 自定义资源池")
    print("="*70)
    
    config = SchedulerConfig(
        max_concurrent_tasks=20,
        thread_pool_config=PoolConfig(
            pool_name="custom_thread_pool",
            pool_type="thread",
            min_workers=5,
            max_workers=30,
            auto_scale=True,
            scale_up_threshold=0.7,
            scale_down_threshold=0.3
        )
    )
    
    orchestrator = AsyncOrchestrator(config)
    orchestrator.start()
    
    def resource_task(task_id):
        time.sleep(0.2)
        return task_id
    
    task_ids = []
    for i in range(30):
        task_id = orchestrator.submit(
            resource_task, i,
            name=f"resource_task_{i}",
            task_type=TaskType.IO_BOUND
        )
        task_ids.append(task_id)
    
    time.sleep(1)
    
    status = orchestrator.get_status()
    pool_stats = status['pool_stats']
    
    print("资源池状态:")
    for pool_name, stats in pool_stats.items():
        print(f"\n  池名称: {pool_name}")
        print(f"    当前工作数: {stats['current_workers']}")
        print(f"    最大工作数: {stats['config']['max_workers']}")
        print(f"    活跃任务: {stats['active_tasks']}")
        print(f"    利用率: {stats['utilization']:.2%}")
    
    for task_id in task_ids:
        orchestrator.wait_for_result(task_id, timeout=10)
    
    orchestrator.stop()


def example_complex_workflow():
    """复杂工作流示例"""
    print("\n" + "="*70)
    print("示例9: 复杂工作流")
    print("="*70)
    
    config = SchedulerConfig(
        max_concurrent_tasks=10,
        enable_priority_queue=True,
        enable_dependency_resolution=True,
        enable_auto_retry=True
    )
    
    orchestrator = AsyncOrchestrator(config)
    orchestrator.start()
    
    results = {}
    
    def data_fetch(source):
        time.sleep(0.3)
        return f"数据来自{source}"
    
    def data_process(data):
        time.sleep(0.2)
        return f"处理后的{data}"
    
    def data_aggregate(*datas):
        time.sleep(0.1)
        return f"聚合结果: {', '.join(datas)}"
    
    fetch_1 = orchestrator.submit(
        data_fetch, "源A",
        name="fetch_A",
        priority=TaskPriority.HIGH
    )
    fetch_2 = orchestrator.submit(
        data_fetch, "源B",
        name="fetch_B",
        priority=TaskPriority.HIGH
    )
    
    process_1 = orchestrator.submit(
        data_process, "数据A",
        name="process_A",
        priority=TaskPriority.MEDIUM,
        dependencies=[fetch_1]
    )
    process_2 = orchestrator.submit(
        data_process, "数据B",
        name="process_B",
        priority=TaskPriority.MEDIUM,
        dependencies=[fetch_2]
    )
    
    aggregate = orchestrator.submit(
        data_aggregate, "结果A", "结果B",
        name="aggregate",
        priority=TaskPriority.LOW,
        dependencies=[process_1, process_2]
    )
    
    print("工作流执行中...")
    
    result_fetch_1 = orchestrator.wait_for_result(fetch_1, timeout=10)
    result_fetch_2 = orchestrator.wait_for_result(fetch_2, timeout=10)
    result_process_1 = orchestrator.wait_for_result(process_1, timeout=10)
    result_process_2 = orchestrator.wait_for_result(process_2, timeout=10)
    result_aggregate = orchestrator.wait_for_result(aggregate, timeout=10)
    
    print("\n工作流结果:")
    print(f"  获取数据A: {result_fetch_1.result}")
    print(f"  获取数据B: {result_fetch_2.result}")
    print(f"  处理数据A: {result_process_1.result}")
    print(f"  处理数据B: {result_process_2.result}")
    print(f"  最终聚合: {result_aggregate.result}")
    
    orchestrator.stop()


def main():
    """运行所有示例"""
    print("\n" + "#"*70)
    print("# 异步任务调度系统使用示例")
    print("#"*70)
    
    example_basic_usage()
    example_priority_queue()
    example_retry_mechanism()
    example_dependencies()
    example_concurrent_execution()
    example_performance_monitoring()
    example_callbacks()
    example_resource_pools()
    example_complex_workflow()
    
    print("\n" + "#"*70)
    print("# 所有示例执行完成")
    print("#"*70)


if __name__ == "__main__":
    main()
