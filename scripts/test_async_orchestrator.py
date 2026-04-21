"""
异步任务调度系统单元测试
测试核心功能：任务提交、调度、执行、重试、依赖管理等
"""
import pytest
import time
import asyncio
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from prome.core.async_schemas import (
    AsyncTask, TaskPriority, TaskStatus, TaskType,
    RetryPolicy, TaskDependency, SchedulerConfig, PoolConfig
)
from prome.core.task_queue import (
    PriorityTaskQueue, DependencyResolver, TaskScheduler
)
from prome.core.resource_pool import DynamicPool, ResourcePoolManager
from prome.core.performance_monitor import MetricsCollector, PerformanceMonitor
from prome.core.async_orchestrator import AsyncOrchestrator, get_orchestrator


class TestAsyncTask:
    """AsyncTask数据模型测试"""
    
    def test_task_creation(self):
        """测试任务创建"""
        task = AsyncTask(
            name="test_task",
            task_type=TaskType.COMPUTE,
            priority=TaskPriority.HIGH
        )
        
        assert task.name == "test_task"
        assert task.task_type == TaskType.COMPUTE
        assert task.priority == TaskPriority.HIGH
        assert task.status == TaskStatus.PENDING
        assert task.retry_count == 0
    
    def test_task_is_ready_no_dependencies(self):
        """测试无依赖任务的就绪检查"""
        task = AsyncTask(name="test_task")
        assert task.is_ready(set())
    
    def test_task_is_ready_with_dependencies(self):
        """测试有依赖任务的就绪检查"""
        from uuid import uuid4
        dep_task_id = uuid4()
        task = AsyncTask(
            name="test_task",
            dependencies=[
                TaskDependency(depends_on_task_id=dep_task_id)
            ]
        )
        
        assert not task.is_ready(set())
        assert task.is_ready({str(dep_task_id)})
    
    def test_task_can_retry(self):
        """测试任务重试检查"""
        task = AsyncTask(
            name="test_task",
            status=TaskStatus.FAILED,
            retry_policy=RetryPolicy(max_retries=3)
        )
        
        assert task.can_retry()
        
        task.retry_count = 3
        assert not task.can_retry()
    
    def test_task_get_next_retry_delay(self):
        """测试重试延迟计算"""
        task = AsyncTask(
            name="test_task",
            retry_policy=RetryPolicy(
                retry_delay=1.0,
                exponential_backoff=True,
                max_delay=60.0
            )
        )
        
        task.retry_count = 0
        assert task.get_next_retry_delay() == 1.0
        
        task.retry_count = 1
        assert task.get_next_retry_delay() == 2.0
        
        task.retry_count = 2
        assert task.get_next_retry_delay() == 4.0
    
    def test_task_execution_time(self):
        """测试执行时间计算"""
        task = AsyncTask(name="test_task")
        
        assert task.get_execution_time() == 0.0
        
        task.started_at = datetime.utcnow()
        time.sleep(0.1)
        assert task.get_execution_time() > 0


class TestPriorityTaskQueue:
    """优先级任务队列测试"""
    
    def test_queue_enqueue_dequeue(self):
        """测试任务入队和出队"""
        queue = PriorityTaskQueue(max_size=100)
        
        task1 = AsyncTask(name="task1", priority=TaskPriority.LOW)
        task2 = AsyncTask(name="task2", priority=TaskPriority.HIGH)
        task3 = AsyncTask(name="task3", priority=TaskPriority.MEDIUM)
        
        queue.enqueue(task1)
        queue.enqueue(task2)
        queue.enqueue(task3)
        
        assert queue.size() == 3
        
        dequeued = queue.dequeue(timeout=0.1)
        assert dequeued.name == "task2"
        
        dequeued = queue.dequeue(timeout=0.1)
        assert dequeued.name == "task3"
        
        dequeued = queue.dequeue(timeout=0.1)
        assert dequeued.name == "task1"
    
    def test_queue_priority_order(self):
        """测试优先级排序"""
        queue = PriorityTaskQueue()
        
        priorities = [
            TaskPriority.BACKGROUND,
            TaskPriority.LOW,
            TaskPriority.MEDIUM,
            TaskPriority.HIGH,
            TaskPriority.CRITICAL
        ]
        
        for p in priorities:
            queue.enqueue(AsyncTask(name=f"task_{p.name}", priority=p))
        
        expected_order = [
            TaskPriority.CRITICAL,
            TaskPriority.HIGH,
            TaskPriority.MEDIUM,
            TaskPriority.LOW,
            TaskPriority.BACKGROUND
        ]
        
        for expected in expected_order:
            task = queue.dequeue(timeout=0.1)
            assert task.priority == expected
    
    def test_queue_max_size(self):
        """测试队列最大容量"""
        queue = PriorityTaskQueue(max_size=3)
        
        assert queue.enqueue(AsyncTask(name="task1"))
        assert queue.enqueue(AsyncTask(name="task2"))
        assert queue.enqueue(AsyncTask(name="task3"))
        assert not queue.enqueue(AsyncTask(name="task4"))
    
    def test_queue_remove(self):
        """测试任务移除"""
        queue = PriorityTaskQueue()
        
        task = AsyncTask(name="test_task")
        queue.enqueue(task)
        
        assert queue.size() == 1
        
        removed = queue.remove(str(task.task_id))
        assert removed is not None
        assert queue.size() == 0
    
    def test_queue_stats(self):
        """测试队列统计"""
        queue = PriorityTaskQueue()
        
        queue.enqueue(AsyncTask(name="task1"))
        queue.enqueue(AsyncTask(name="task2"))
        
        stats = queue.get_stats()
        assert stats["total_enqueued"] == 2
        assert stats["current_size"] == 2


class TestDependencyResolver:
    """依赖解析器测试"""
    
    def test_add_task_with_dependencies(self):
        """测试添加带依赖的任务"""
        resolver = DependencyResolver()
        
        dep_id = "dep-123"
        task = AsyncTask(
            name="test_task",
            dependencies=[
                TaskDependency(depends_on_task_id=dep_id)
            ]
        )
        
        resolver.add_task(task)
        
        assert not resolver.is_ready(task)
    
    def test_mark_completed(self):
        """测试标记任务完成"""
        resolver = DependencyResolver()
        
        dep_id = "dep-123"
        task = AsyncTask(
            name="test_task",
            dependencies=[
                TaskDependency(depends_on_task_id=dep_id)
            ]
        )
        
        resolver.add_task(task)
        assert not resolver.is_ready(task)
        
        unblocked = resolver.mark_completed(dep_id)
        assert resolver.is_ready(task)
    
    def test_mark_failed(self):
        """测试标记任务失败"""
        resolver = DependencyResolver()
        
        dep_id = "dep-123"
        task = AsyncTask(
            name="test_task",
            dependencies=[
                TaskDependency(depends_on_task_id=dep_id)
            ]
        )
        
        resolver.add_task(task)
        
        to_cancel = resolver.mark_failed(dep_id)
        assert str(task.task_id) in to_cancel
    
    def test_get_blocked_tasks(self):
        """测试获取阻塞任务"""
        resolver = DependencyResolver()
        
        task1 = AsyncTask(
            name="task1",
            dependencies=[TaskDependency(depends_on_task_id="dep1")]
        )
        task2 = AsyncTask(
            name="task2",
            dependencies=[TaskDependency(depends_on_task_id="dep2")]
        )
        
        resolver.add_task(task1)
        resolver.add_task(task2)
        
        blocked = resolver.get_blocked_tasks()
        assert len(blocked) == 2


class TestTaskScheduler:
    """任务调度器测试"""
    
    def test_submit_task(self):
        """测试任务提交"""
        scheduler = TaskScheduler()
        
        task = AsyncTask(name="test_task")
        success = scheduler.submit(task)
        
        assert success
        assert scheduler.get_queue_size() == 1
    
    def test_get_next_task(self):
        """测试获取下一个任务"""
        scheduler = TaskScheduler()
        
        task = AsyncTask(name="test_task", priority=TaskPriority.HIGH)
        scheduler.submit(task)
        
        next_task = scheduler.get_next_task(timeout=0.1)
        assert next_task is not None
        assert next_task.name == "test_task"
    
    def test_submit_with_dependencies(self):
        """测试带依赖的任务提交"""
        scheduler = TaskScheduler(enable_dependencies=True)
        
        dep_task = AsyncTask(name="dep_task")
        scheduler.submit(dep_task)
        
        task = AsyncTask(
            name="test_task",
            dependencies=[
                TaskDependency(depends_on_task_id=str(dep_task.task_id))
            ]
        )
        scheduler.submit(task)
        
        assert scheduler.get_waiting_count() == 1
        assert scheduler.get_queue_size() == 1
    
    def test_notify_task_completed(self):
        """测试通知任务完成"""
        scheduler = TaskScheduler(enable_dependencies=True)
        
        dep_task = AsyncTask(name="dep_task")
        scheduler.submit(dep_task)
        
        task = AsyncTask(
            name="test_task",
            dependencies=[
                TaskDependency(depends_on_task_id=str(dep_task.task_id))
            ]
        )
        scheduler.submit(task)
        
        assert scheduler.get_waiting_count() == 1
        
        unblocked = scheduler.notify_task_completed(str(dep_task.task_id))
        assert len(unblocked) == 1
        assert scheduler.get_waiting_count() == 0
    
    def test_cancel_task(self):
        """测试取消任务"""
        scheduler = TaskScheduler()
        
        task = AsyncTask(name="test_task")
        scheduler.submit(task)
        
        cancelled = scheduler.cancel_task(str(task.task_id))
        assert cancelled is not None
        assert cancelled.status == TaskStatus.CANCELLED


class TestDynamicPool:
    """动态资源池测试"""
    
    def test_pool_creation(self):
        """测试资源池创建"""
        config = PoolConfig(
            pool_name="test_pool",
            pool_type="thread",
            min_workers=2,
            max_workers=5
        )
        
        pool = DynamicPool(config)
        
        stats = pool.get_stats()
        assert stats["current_workers"] == 2
        
        pool.shutdown()
    
    def test_pool_submit_task(self):
        """测试提交任务到资源池"""
        config = PoolConfig(
            pool_name="test_pool",
            pool_type="thread",
            min_workers=2,
            max_workers=5,
            auto_scale=False
        )
        
        pool = DynamicPool(config)
        
        def simple_task():
            return 42
        
        task = AsyncTask(name="test_task")
        future = pool.submit(task, simple_task)
        
        result = future.result(timeout=5)
        assert result == 42
        
        pool.shutdown()
    
    def test_pool_utilization(self):
        """测试资源利用率"""
        config = PoolConfig(
            pool_name="test_pool",
            pool_type="thread",
            min_workers=4,
            max_workers=10,
            auto_scale=False
        )
        
        pool = DynamicPool(config)
        
        assert pool.get_utilization() == 0.0
        
        def long_task():
            time.sleep(1)
            return True
        
        task1 = AsyncTask(name="task1")
        task2 = AsyncTask(name="task2")
        
        pool.submit(task1, long_task)
        pool.submit(task2, long_task)
        
        time.sleep(0.1)
        assert pool.get_utilization() > 0
        
        pool.shutdown()


class TestResourcePoolManager:
    """资源池管理器测试"""
    
    def test_get_or_create_pool(self):
        """测试获取或创建资源池"""
        manager = ResourcePoolManager()
        
        pool1 = manager.get_or_create_pool("thread")
        assert pool1 is not None
        
        pool2 = manager.get_or_create_pool("thread")
        assert pool1 == pool2
        
        manager.shutdown_all()
    
    def test_select_pool_for_task(self):
        """测试为任务选择资源池"""
        manager = ResourcePoolManager()
        
        compute_task = AsyncTask(
            name="compute_task",
            task_type=TaskType.COMPUTE
        )
        pool = manager.select_pool_for_task(compute_task)
        assert pool is not None
        
        io_task = AsyncTask(
            name="io_task",
            task_type=TaskType.IO_BOUND
        )
        pool = manager.select_pool_for_task(io_task)
        assert pool is not None
        
        manager.shutdown_all()


class TestMetricsCollector:
    """指标采集器测试"""
    
    def test_counter(self):
        """测试计数器"""
        collector = MetricsCollector()
        
        collector.increment_counter("tasks.submitted")
        assert collector.get_counter("tasks.submitted") == 1
        
        collector.increment_counter("tasks.submitted", 5)
        assert collector.get_counter("tasks.submitted") == 6
    
    def test_gauge(self):
        """测试仪表"""
        collector = MetricsCollector()
        
        collector.set_gauge("queue.size", 10)
        assert collector.get_gauge("queue.size") == 10
        
        collector.set_gauge("queue.size", 20)
        assert collector.get_gauge("queue.size") == 20
    
    def test_histogram(self):
        """测试直方图"""
        collector = MetricsCollector()
        
        for i in range(10):
            collector.record_histogram("execution_time", float(i))
        
        stats = collector.get_histogram_stats("execution_time")
        assert stats["min"] == 0
        assert stats["max"] == 9
        assert stats["count"] == 10
        assert 4.0 <= stats["avg"] <= 5.0
    
    def test_timer(self):
        """测试计时器"""
        collector = MetricsCollector()
        
        timer_id = collector.start_timer("task")
        time.sleep(0.1)
        elapsed = collector.stop_timer(timer_id)
        
        assert elapsed >= 0.1


class TestPerformanceMonitor:
    """性能监控器测试"""
    
    def test_record_task_events(self):
        """测试记录任务事件"""
        monitor = PerformanceMonitor()
        
        task = AsyncTask(name="test_task")
        
        monitor.record_task_submitted(task)
        monitor.record_task_started(task)
        monitor.record_task_completed(task)
        
        metrics = monitor.get_performance_metrics()
        assert metrics.total_tasks_submitted == 1
        assert metrics.total_tasks_completed == 1
    
    def test_failure_rate(self):
        """测试失败率计算"""
        monitor = PerformanceMonitor()
        
        for i in range(10):
            task = AsyncTask(name=f"task_{i}")
            monitor.record_task_submitted(task)
            monitor.record_task_started(task)
            
            if i < 3:
                monitor.record_task_failed(task, "error")
            else:
                monitor.record_task_completed(task)
        
        assert monitor.get_failure_rate() == pytest.approx(0.3, rel=0.01)
    
    def test_alerts(self):
        """测试告警"""
        monitor = PerformanceMonitor()
        
        for i in range(100):
            task = AsyncTask(name=f"task_{i}")
            monitor.record_task_submitted(task)
            monitor.record_task_started(task)
            monitor.record_task_failed(task, "error")
        
        time.sleep(0.5)
        
        alerts = monitor.get_alerts()
        assert len(alerts) > 0


class TestAsyncOrchestrator:
    """异步编排器测试"""
    
    def test_orchestrator_creation(self):
        """测试编排器创建"""
        config = SchedulerConfig(
            max_concurrent_tasks=5
        )
        
        orchestrator = AsyncOrchestrator(config)
        
        assert orchestrator.config.max_concurrent_tasks == 5
    
    def test_submit_task(self):
        """测试提交任务"""
        orchestrator = AsyncOrchestrator()
        
        def simple_task():
            return 42
        
        task_id = orchestrator.submit(simple_task, name="test_task")
        
        assert task_id is not None
        assert orchestrator.get_task(task_id) is not None
    
    def test_get_result(self):
        """测试获取结果"""
        config = SchedulerConfig(
            max_concurrent_tasks=5
        )
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        def simple_task():
            time.sleep(0.1)
            return 42
        
        task_id = orchestrator.submit(simple_task, name="test_task")
        
        result = orchestrator.wait_for_result(task_id, timeout=5)
        assert result.success
        assert result.result == 42
        
        orchestrator.stop()
    
    def test_task_priority(self):
        """测试任务优先级"""
        config = SchedulerConfig(max_concurrent_tasks=1)
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        results = []
        
        def task_func(value):
            time.sleep(0.1)
            results.append(value)
            return value
        
        orchestrator.submit(
            task_func, 3,
            name="low_task",
            priority=TaskPriority.LOW
        )
        orchestrator.submit(
            task_func, 1,
            name="critical_task",
            priority=TaskPriority.CRITICAL
        )
        orchestrator.submit(
            task_func, 2,
            name="high_task",
            priority=TaskPriority.HIGH
        )
        
        time.sleep(0.5)
        
        assert results[0] == 1
        
        orchestrator.stop()
    
    def test_task_retry(self):
        """测试任务重试"""
        config = SchedulerConfig(
            max_concurrent_tasks=5,
            default_retry_policy=RetryPolicy(
                max_retries=2,
                retry_delay=0.1
            )
        )
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        attempt_count = [0]
        
        def failing_task():
            attempt_count[0] += 1
            if attempt_count[0] < 3:
                raise ValueError("Intentional failure")
            return "success"
        
        task_id = orchestrator.submit(
            failing_task,
            name="retry_task",
            retry_policy=RetryPolicy(max_retries=3, retry_delay=0.1)
        )
        
        result = orchestrator.wait_for_result(task_id, timeout=10)
        assert result.success
        assert result.result == "success"
        assert result.retry_count == 2
        
        orchestrator.stop()
    
    def test_task_dependencies(self):
        """测试任务依赖"""
        config = SchedulerConfig(
            max_concurrent_tasks=5,
            enable_dependency_resolution=True
        )
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        execution_order = []
        
        def task_a():
            execution_order.append("A")
            return "A"
        
        def task_b():
            execution_order.append("B")
            return "B"
        
        def task_c():
            execution_order.append("C")
            return "C"
        
        task_a_id = orchestrator.submit(task_a, name="task_a")
        task_b_id = orchestrator.submit(task_b, name="task_b")
        task_c_id = orchestrator.submit(
            task_c,
            name="task_c",
            dependencies=[task_a_id, task_b_id]
        )
        
        orchestrator.wait_for_result(task_c_id, timeout=5)
        
        assert "A" in execution_order
        assert "B" in execution_order
        assert "C" in execution_order
        assert execution_order.index("C") > execution_order.index("A")
        assert execution_order.index("C") > execution_order.index("B")
        
        orchestrator.stop()
    
    def test_cancel_task(self):
        """测试取消任务"""
        config = SchedulerConfig(max_concurrent_tasks=1)
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        def long_task():
            time.sleep(10)
            return "done"
        
        task_id = orchestrator.submit(long_task, name="long_task")
        
        time.sleep(0.1)
        
        cancelled = orchestrator.cancel(task_id)
        
        assert cancelled or orchestrator.get_task(task_id).status == TaskStatus.RUNNING
        
        orchestrator.stop()
    
    def test_get_status(self):
        """测试获取状态"""
        orchestrator = AsyncOrchestrator()
        orchestrator.start()
        
        def simple_task():
            return 42
        
        task_id = orchestrator.submit(simple_task, name="test_task")
        
        status = orchestrator.get_status()
        
        assert "total_tasks" in status
        assert "active_tasks" in status
        assert "queue_size" in status
        
        orchestrator.stop()
    
    def test_performance_metrics(self):
        """测试性能指标"""
        orchestrator = AsyncOrchestrator()
        orchestrator.start()
        
        for i in range(5):
            orchestrator.submit(lambda: i, name=f"task_{i}")
        
        time.sleep(0.5)
        
        metrics = orchestrator.get_performance_metrics()
        
        assert "total_tasks_submitted" in metrics
        assert "throughput_per_minute" in metrics
        
        orchestrator.stop()
    
    def test_callbacks(self):
        """测试回调函数"""
        orchestrator = AsyncOrchestrator()
        orchestrator.start()
        
        events = []
        
        def on_submitted(task):
            events.append(("submitted", task.name))
        
        def on_completed(task):
            events.append(("completed", task.name))
        
        orchestrator.on_task_submitted(on_submitted)
        orchestrator.on_task_completed(on_completed)
        
        orchestrator.submit(lambda: 42, name="test_task")
        
        time.sleep(0.5)
        
        assert ("submitted", "test_task") in events
        assert ("completed", "test_task") in events
        
        orchestrator.stop()


class TestConcurrency:
    """并发测试"""
    
    def test_concurrent_execution(self):
        """测试并发执行"""
        config = SchedulerConfig(max_concurrent_tasks=10)
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        start_time = time.time()
        task_ids = []
        
        def sleep_task(duration):
            time.sleep(duration)
            return duration
        
        for i in range(10):
            task_id = orchestrator.submit(
                sleep_task, 0.5,
                name=f"task_{i}"
            )
            task_ids.append(task_id)
        
        for task_id in task_ids:
            orchestrator.wait_for_result(task_id, timeout=10)
        
        elapsed = time.time() - start_time
        
        assert elapsed < 2.0
        
        orchestrator.stop()
    
    def test_max_concurrent_limit(self):
        """测试最大并发限制"""
        config = SchedulerConfig(max_concurrent_tasks=3)
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        concurrent_count = [0]
        max_concurrent = [0]
        
        def counting_task():
            concurrent_count[0] += 1
            max_concurrent[0] = max(max_concurrent[0], concurrent_count[0])
            time.sleep(0.2)
            concurrent_count[0] -= 1
            return True
        
        task_ids = []
        for i in range(10):
            task_id = orchestrator.submit(
                counting_task,
                name=f"task_{i}"
            )
            task_ids.append(task_id)
        
        for task_id in task_ids:
            orchestrator.wait_for_result(task_id, timeout=10)
        
        assert max_concurrent[0] <= 3
        
        orchestrator.stop()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
