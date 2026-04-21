"""
OPT-006 简化测试套件
专注于验证核心功能，避免超时和复杂场景
"""
import time
import json
from datetime import datetime
from typing import Dict, Any
from uuid import uuid4


class SimpleTestResults:
    """简单测试结果收集器"""
    
    def __init__(self):
        self.results = {}
        self.defects = []
        self.passed = 0
        self.failed = 0
    
    def add_pass(self, test_id: str, message: str):
        """添加通过的测试"""
        self.results[test_id] = {"status": "PASS", "message": message}
        self.passed += 1
        print(f"  ✅ PASS - {message}")
    
    def add_fail(self, test_id: str, error: str):
        """添加失败的测试"""
        self.results[test_id] = {"status": "FAIL", "error": error}
        self.failed += 1
        self.defects.append({"test_id": test_id, "error": error})
        print(f"  ❌ FAIL - {error}")
    
    def get_summary(self) -> Dict[str, Any]:
        """获取测试摘要"""
        total = self.passed + self.failed
        return {
            "total": total,
            "passed": self.passed,
            "failed": self.failed,
            "pass_rate": (self.passed / total * 100) if total > 0 else 0,
            "defects": len(self.defects)
        }


results = SimpleTestResults()


def test_unit_priority_queue():
    """单元测试: 优先级队列"""
    print("\n[UT-001] 测试优先级队列...")
    
    try:
        from prome.core.task_queue import PriorityTaskQueue
        from prome.core.async_schemas import AsyncTask, TaskPriority
        
        queue = PriorityTaskQueue(max_size=100)
        
        task1 = AsyncTask(name="low", priority=TaskPriority.LOW)
        task2 = AsyncTask(name="high", priority=TaskPriority.HIGH)
        task3 = AsyncTask(name="critical", priority=TaskPriority.CRITICAL)
        
        queue.enqueue(task1)
        queue.enqueue(task2)
        queue.enqueue(task3)
        
        assert queue.size() == 3, "队列大小不正确"
        
        dequeued = queue.dequeue(timeout=0.1)
        assert dequeued.name == "critical", "优先级排序错误"
        
        results.add_pass("UT-001", "优先级队列工作正常")
        
    except Exception as e:
        results.add_fail("UT-001", str(e))


def test_unit_dependency_resolver():
    """单元测试: 依赖解析器"""
    print("\n[UT-002] 测试依赖解析器...")
    
    try:
        from prome.core.task_queue import DependencyResolver
        from prome.core.async_schemas import AsyncTask, TaskDependency
        
        resolver = DependencyResolver()
        
        dep_id = uuid4()
        task = AsyncTask(
            name="test_task",
            dependencies=[TaskDependency(depends_on_task_id=dep_id)]
        )
        
        resolver.add_task(task)
        assert not resolver.is_ready(task), "有依赖的任务不应该就绪"
        
        resolver.mark_completed(str(dep_id))
        assert resolver.is_ready(task), "依赖完成后任务应该就绪"
        
        results.add_pass("UT-002", "依赖解析器工作正常")
        
    except Exception as e:
        results.add_fail("UT-002", str(e))


def test_unit_resource_pool():
    """单元测试: 资源池"""
    print("\n[UT-003] 测试资源池...")
    
    try:
        from prome.core.resource_pool import ResourcePoolManager
        
        manager1 = ResourcePoolManager()
        manager2 = ResourcePoolManager()
        
        assert manager1 is manager2, "资源池管理器应该是单例"
        
        results.add_pass("UT-003", "资源池单例模式正常")
        
    except Exception as e:
        results.add_fail("UT-003", str(e))


def test_unit_metrics_collector():
    """单元测试: 指标收集器"""
    print("\n[UT-004] 测试指标收集器...")
    
    try:
        from prome.core.performance_monitor import MetricsCollector
        
        collector = MetricsCollector()
        
        collector.increment_counter("test.counter")
        assert collector.get_counter("test.counter") == 1, "计数器失败"
        
        collector.set_gauge("test.gauge", 42.0)
        assert collector.get_gauge("test.gauge") == 42.0, "仪表失败"
        
        results.add_pass("UT-004", "指标收集器工作正常")
        
    except Exception as e:
        results.add_fail("UT-004", str(e))


def test_integration_orchestrator():
    """集成测试: 编排器"""
    print("\n[IT-001] 测试编排器...")
    
    try:
        from prome.core.async_orchestrator import AsyncOrchestrator
        from prome.core.async_schemas import SchedulerConfig, TaskType
        
        config = SchedulerConfig(max_concurrent_tasks=10)
        orchestrator = AsyncOrchestrator(config)
        
        assert orchestrator is not None, "编排器创建失败"
        assert orchestrator.config.max_concurrent_tasks == 10, "配置不正确"
        
        orchestrator._pool_manager.shutdown_all()
        
        results.add_pass("IT-001", "编排器创建正常")
        
    except Exception as e:
        results.add_fail("IT-001", str(e))


def test_integration_task_execution():
    """集成测试: 任务执行"""
    print("\n[IT-002] 测试任务执行...")
    
    try:
        from prome.core.async_orchestrator import AsyncOrchestrator
        from prome.core.async_schemas import SchedulerConfig, TaskType
        
        config = SchedulerConfig(max_concurrent_tasks=10)
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        time.sleep(0.1)
        
        def simple_task(value):
            return value * 2
        
        task_id = orchestrator.submit(
            simple_task, 21,
            name="test_task",
            task_type=TaskType.IO_BOUND
        )
        
        result = orchestrator.wait_for_result(task_id, timeout=10)
        
        orchestrator.stop()
        
        assert result.success, "任务执行失败"
        assert result.result == 42, f"结果不正确: {result.result}"
        
        results.add_pass("IT-002", "任务执行正常")
        
    except Exception as e:
        results.add_fail("IT-002", str(e))


def test_performance_submit_time():
    """性能测试: 提交时间"""
    print("\n[PERF-001] 测试提交时间...")
    
    try:
        from prome.core.async_orchestrator import AsyncOrchestrator
        from prome.core.async_schemas import SchedulerConfig, TaskType
        
        config = SchedulerConfig(max_concurrent_tasks=10)
        orchestrator = AsyncOrchestrator(config)
        
        def simple_task(value):
            return value
        
        submit_times = []
        
        for i in range(20):
            start = time.time()
            task_id = orchestrator.submit(
                simple_task, i,
                name=f"task_{i}",
                task_type=TaskType.IO_BOUND
            )
            elapsed = (time.time() - start) * 1000
            submit_times.append(elapsed)
        
        orchestrator._pool_manager.shutdown_all()
        
        avg_time = sum(submit_times) / len(submit_times)
        
        assert avg_time < 1.0, f"提交时间过长: {avg_time:.2f}ms"
        
        results.add_pass("PERF-001", f"平均提交时间: {avg_time:.2f}ms")
        
    except Exception as e:
        results.add_fail("PERF-001", str(e))


def test_edge_case_queue_full():
    """边缘情况测试: 队列满"""
    print("\n[EC-001] 测试队列满...")
    
    try:
        from prome.core.task_queue import PriorityTaskQueue
        from prome.core.async_schemas import AsyncTask
        
        queue = PriorityTaskQueue(max_size=3)
        
        assert queue.enqueue(AsyncTask(name="task1")), "任务1应该成功"
        assert queue.enqueue(AsyncTask(name="task2")), "任务2应该成功"
        assert queue.enqueue(AsyncTask(name="task3")), "任务3应该成功"
        assert not queue.enqueue(AsyncTask(name="task4")), "任务4应该失败"
        
        results.add_pass("EC-001", "队列满处理正常")
        
    except Exception as e:
        results.add_fail("EC-001", str(e))


def test_edge_case_task_failure():
    """边缘情况测试: 任务失败"""
    print("\n[EC-002] 测试任务失败...")
    
    try:
        from prome.core.async_orchestrator import AsyncOrchestrator, AsyncTaskError
        from prome.core.async_schemas import SchedulerConfig, TaskType, RetryPolicy
        
        config = SchedulerConfig(max_concurrent_tasks=10)
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        time.sleep(0.1)
        
        def failing_task():
            raise ValueError("Intentional failure")
        
        task_id = orchestrator.submit(
            failing_task,
            name="failing_task",
            task_type=TaskType.IO_BOUND,
            retry_policy=RetryPolicy(max_retries=0)
        )
        
        try:
            result = orchestrator.wait_for_result(task_id, timeout=10)
            orchestrator.stop()
            
            if not result.success and result.error:
                results.add_pass("EC-002", "任务失败处理正常")
            else:
                results.add_fail("EC-002", "任务应该失败但没有失败")
        except AsyncTaskError as e:
            orchestrator.stop()
            results.add_pass("EC-002", "任务失败处理正常")
        
    except Exception as e:
        results.add_fail("EC-002", str(e))


def run_all_tests():
    """运行所有测试"""
    print("=" * 80)
    print("OPT-006 简化测试套件")
    print("=" * 80)
    
    start_time = datetime.utcnow()
    
    # 单元测试
    print("\n" + "=" * 80)
    print("阶段一: 单元测试")
    print("=" * 80)
    
    test_unit_priority_queue()
    test_unit_dependency_resolver()
    test_unit_resource_pool()
    test_unit_metrics_collector()
    
    # 集成测试
    print("\n" + "=" * 80)
    print("阶段二: 集成测试")
    print("=" * 80)
    
    test_integration_orchestrator()
    test_integration_task_execution()
    
    # 性能测试
    print("\n" + "=" * 80)
    print("阶段三: 性能测试")
    print("=" * 80)
    
    test_performance_submit_time()
    
    # 边缘情况测试
    print("\n" + "=" * 80)
    print("阶段四: 边缘情况测试")
    print("=" * 80)
    
    test_edge_case_queue_full()
    test_edge_case_task_failure()
    
    end_time = datetime.utcnow()
    
    # 生成报告
    print("\n" + "=" * 80)
    print("测试报告")
    print("=" * 80)
    
    summary = results.get_summary()
    
    print(f"\n测试时间: {start_time.isoformat()}")
    print(f"测试时长: {(end_time - start_time).total_seconds():.2f}秒")
    print(f"\n总测试数: {summary['total']}")
    print(f"通过测试: {summary['passed']}")
    print(f"失败测试: {summary['failed']}")
    print(f"通过率: {summary['pass_rate']:.2f}%")
    print(f"缺陷数量: {summary['defects']}")
    
    # 保存报告
    report = {
        "timestamp": start_time.isoformat(),
        "duration_seconds": (end_time - start_time).total_seconds(),
        "summary": summary,
        "results": results.results,
        "defects": results.defects
    }
    
    with open("docs/optimization/opt-006-simple-test-report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\n测试报告已保存到: docs/optimization/opt-006-simple-test-report.json")
    
    # 验收判断
    if summary['pass_rate'] >= 80 and summary['defects'] == 0:
        print("\n✅ 验收通过")
    elif summary['pass_rate'] >= 80:
        print(f"\n⚠️ 有条件通过 (存在 {summary['defects']} 个缺陷)")
    else:
        print(f"\n❌ 验收失败 (通过率 {summary['pass_rate']:.2f}% < 80%)")
    
    print("\n" + "=" * 80)
    print("测试完成")
    print("=" * 80)


if __name__ == "__main__":
    run_all_tests()
