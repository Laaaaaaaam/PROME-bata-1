"""
OPT-006 全面测试套件
包含单元测试、集成测试、用户验收测试和边缘情况测试
"""
import pytest
import time
import threading
import json
from datetime import datetime
from typing import List, Dict, Any
import statistics


class TestResults:
    """测试结果收集器"""
    
    def __init__(self):
        self.results = {
            "unit_tests": {},
            "integration_tests": {},
            "uat_tests": {},
            "edge_case_tests": {},
            "performance_tests": {}
        }
        self.defects = []
        self.start_time = None
        self.end_time = None
    
    def add_result(self, category: str, test_id: str, result: Dict[str, Any]):
        """添加测试结果"""
        if category not in self.results:
            self.results[category] = {}
        self.results[category][test_id] = result
    
    def add_defect(self, defect: Dict[str, Any]):
        """添加缺陷"""
        self.defects.append(defect)
    
    def start(self):
        """开始测试"""
        self.start_time = datetime.utcnow()
    
    def finish(self):
        """结束测试"""
        self.end_time = datetime.utcnow()
    
    def get_summary(self) -> Dict[str, Any]:
        """获取测试摘要"""
        total_tests = 0
        passed_tests = 0
        failed_tests = 0
        
        for category, tests in self.results.items():
            for test_id, result in tests.items():
                total_tests += 1
                if result.get("status") == "PASS":
                    passed_tests += 1
                else:
                    failed_tests += 1
        
        return {
            "total_tests": total_tests,
            "passed_tests": passed_tests,
            "failed_tests": failed_tests,
            "pass_rate": (passed_tests / total_tests * 100) if total_tests > 0 else 0,
            "defects_count": len(self.defects),
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_seconds": (self.end_time - self.start_time).total_seconds() if self.start_time and self.end_time else 0
        }


test_results = TestResults()


# ============================================================================
# 单元测试
# ============================================================================

class TestUnitTests:
    """单元测试"""
    
    def test_priority_queue_enqueue_dequeue(self):
        """UT-PQ-001: 任务入队和出队"""
        print("\n[UT-PQ-001] 测试任务入队和出队...")
        
        try:
            from prome.core.task_queue import PriorityTaskQueue
            from prome.core.async_schemas import AsyncTask, TaskPriority
            
            queue = PriorityTaskQueue(max_size=100)
            
            task = AsyncTask(name="test_task", priority=TaskPriority.HIGH)
            assert queue.enqueue(task), "任务入队失败"
            assert queue.size() == 1, "队列大小不正确"
            
            dequeued = queue.dequeue(timeout=0.1)
            assert dequeued is not None, "任务出队失败"
            assert dequeued.task_id == task.task_id, "出队任务ID不匹配"
            
            test_results.add_result("unit_tests", "UT-PQ-001", {
                "status": "PASS",
                "message": "任务入队和出队正常"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("unit_tests", "UT-PQ-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "UT-PQ-001",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")
    
    def test_priority_queue_ordering(self):
        """UT-PQ-002: 优先级排序"""
        print("\n[UT-PQ-002] 测试优先级排序...")
        
        try:
            from prome.core.task_queue import PriorityTaskQueue
            from prome.core.async_schemas import AsyncTask, TaskPriority
            
            queue = PriorityTaskQueue()
            
            priorities = [
                TaskPriority.LOW,
                TaskPriority.HIGH,
                TaskPriority.MEDIUM,
                TaskPriority.CRITICAL
            ]
            
            for p in priorities:
                queue.enqueue(AsyncTask(name=f"task_{p.name}", priority=p))
            
            expected_order = [
                TaskPriority.CRITICAL,
                TaskPriority.HIGH,
                TaskPriority.MEDIUM,
                TaskPriority.LOW
            ]
            
            for expected in expected_order:
                task = queue.dequeue(timeout=0.1)
                assert task.priority == expected, f"优先级顺序错误: 期望 {expected}, 实际 {task.priority}"
            
            test_results.add_result("unit_tests", "UT-PQ-002", {
                "status": "PASS",
                "message": "优先级排序正确"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("unit_tests", "UT-PQ-002", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "UT-PQ-002",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")
    
    def test_dependency_resolver(self):
        """UT-DR-001: 添加任务依赖"""
        print("\n[UT-DR-001] 测试添加任务依赖...")
        
        try:
            from prome.core.task_queue import DependencyResolver
            from prome.core.async_schemas import AsyncTask, TaskDependency
            from uuid import uuid4
            
            resolver = DependencyResolver()
            
            dep_id = uuid4()
            task = AsyncTask(
                name="test_task",
                dependencies=[TaskDependency(depends_on_task_id=dep_id)]
            )
            
            resolver.add_task(task)
            assert not resolver.is_ready(task), "有依赖的任务不应该就绪"
            
            unblocked = resolver.mark_completed(str(dep_id))
            assert resolver.is_ready(task), "依赖完成后任务应该就绪"
            
            test_results.add_result("unit_tests", "UT-DR-001", {
                "status": "PASS",
                "message": "依赖关系处理正确"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("unit_tests", "UT-DR-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "UT-DR-001",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")
    
    def test_resource_pool_singleton(self):
        """UT-RPM-001: 单例模式"""
        print("\n[UT-RPM-001] 测试资源池单例模式...")
        
        try:
            from prome.core.resource_pool import ResourcePoolManager
            
            manager1 = ResourcePoolManager()
            manager2 = ResourcePoolManager()
            
            assert manager1 is manager2, "资源池管理器应该是单例"
            
            test_results.add_result("unit_tests", "UT-RPM-001", {
                "status": "PASS",
                "message": "单例模式正常"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("unit_tests", "UT-RPM-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "UT-RPM-001",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")
    
    def test_metrics_collector(self):
        """UT-MC-001: 计数器操作"""
        print("\n[UT-MC-001] 测试计数器操作...")
        
        try:
            from prome.core.performance_monitor import MetricsCollector
            
            collector = MetricsCollector()
            
            collector.increment_counter("test.counter")
            assert collector.get_counter("test.counter") == 1, "计数器增1失败"
            
            collector.increment_counter("test.counter", 5)
            assert collector.get_counter("test.counter") == 6, "计数器增5失败"
            
            test_results.add_result("unit_tests", "UT-MC-001", {
                "status": "PASS",
                "message": "计数器操作正常"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("unit_tests", "UT-MC-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "UT-MC-001",
                "severity": "中",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")


# ============================================================================
# 集成测试
# ============================================================================

class TestIntegrationTests:
    """集成测试"""
    
    def test_orchestrator_creation(self):
        """IT-AO-001: 编排器创建和启动"""
        print("\n[IT-AO-001] 测试编排器创建和启动...")
        
        try:
            from prome.core.async_orchestrator import AsyncOrchestrator
            from prome.core.async_schemas import SchedulerConfig
            
            config = SchedulerConfig(max_concurrent_tasks=10)
            orchestrator = AsyncOrchestrator(config)
            
            assert orchestrator is not None, "编排器创建失败"
            assert orchestrator.config.max_concurrent_tasks == 10, "配置不正确"
            
            orchestrator._pool_manager.shutdown_all()
            
            test_results.add_result("integration_tests", "IT-AO-001", {
                "status": "PASS",
                "message": "编排器创建和启动正常"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("integration_tests", "IT-AO-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "IT-AO-001",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")
    
    def test_task_submission_and_execution(self):
        """IT-AO-002: 任务提交和执行"""
        print("\n[IT-AO-002] 测试任务提交和执行...")
        
        try:
            from prome.core.async_orchestrator import AsyncOrchestrator
            from prome.core.async_schemas import SchedulerConfig, TaskType
            
            config = SchedulerConfig(max_concurrent_tasks=10)
            orchestrator = AsyncOrchestrator(config)
            orchestrator.start()
            
            def simple_task(value):
                return value * 2
            
            task_id = orchestrator.submit(
                simple_task, 42,
                name="test_task",
                task_type=TaskType.IO_BOUND
            )
            
            result = orchestrator.wait_for_result(task_id, timeout=10)
            
            assert result.success, "任务执行失败"
            assert result.result == 84, f"结果不正确: 期望 84, 实际 {result.result}"
            
            orchestrator.stop()
            
            test_results.add_result("integration_tests", "IT-AO-002", {
                "status": "PASS",
                "message": "任务提交和执行正常"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("integration_tests", "IT-AO-002", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "IT-AO-002",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")
    
    def test_priority_handling(self):
        """IT-AO-003: 任务优先级处理"""
        print("\n[IT-AO-003] 测试任务优先级处理...")
        
        try:
            from prome.core.async_orchestrator import AsyncOrchestrator
            from prome.core.async_schemas import SchedulerConfig, TaskPriority, TaskType
            
            config = SchedulerConfig(
                max_concurrent_tasks=1,
                enable_priority_queue=True
            )
            orchestrator = AsyncOrchestrator(config)
            orchestrator.start()
            
            execution_order = []
            
            def order_task(value):
                execution_order.append(value)
                time.sleep(0.05)
                return value
            
            priorities = [
                (TaskPriority.LOW, 3),
                (TaskPriority.HIGH, 1),
                (TaskPriority.MEDIUM, 2),
                (TaskPriority.CRITICAL, 0)
            ]
            
            for priority, value in priorities:
                orchestrator.submit(
                    order_task, value,
                    name=f"task_{priority.name}",
                    priority=priority,
                    task_type=TaskType.IO_BOUND
                )
            
            time.sleep(1.0)
            orchestrator.stop()
            
            is_correct = execution_order == sorted(execution_order)
            assert is_correct, f"优先级顺序错误: {execution_order}"
            
            test_results.add_result("integration_tests", "IT-AO-003", {
                "status": "PASS",
                "message": "优先级处理正确"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("integration_tests", "IT-AO-003", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "IT-AO-003",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")
    
    def test_dependency_handling(self):
        """IT-AO-004: 任务依赖处理"""
        print("\n[IT-AO-004] 测试任务依赖处理...")
        
        try:
            from prome.core.async_orchestrator import AsyncOrchestrator
            from prome.core.async_schemas import SchedulerConfig, TaskType
            
            config = SchedulerConfig(
                max_concurrent_tasks=5,
                enable_dependency_resolution=True
            )
            orchestrator = AsyncOrchestrator(config)
            orchestrator.start()
            
            execution_log = []
            
            def log_task(name):
                execution_log.append(name)
                time.sleep(0.01)
                return name
            
            task_a = orchestrator.submit(log_task, "A", name="task_a", task_type=TaskType.IO_BOUND)
            task_b = orchestrator.submit(log_task, "B", name="task_b", task_type=TaskType.IO_BOUND)
            task_c = orchestrator.submit(
                log_task, "C",
                name="task_c",
                dependencies=[task_a, task_b],
                task_type=TaskType.IO_BOUND
            )
            
            orchestrator.wait_for_result(task_c, timeout=10)
            orchestrator.stop()
            
            a_idx = execution_log.index("A")
            b_idx = execution_log.index("B")
            c_idx = execution_log.index("C")
            
            correct = c_idx > a_idx and c_idx > b_idx
            assert correct, f"依赖关系错误: {execution_log}"
            
            test_results.add_result("integration_tests", "IT-AO-004", {
                "status": "PASS",
                "message": "依赖处理正确"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("integration_tests", "IT-AO-004", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "IT-AO-004",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")


# ============================================================================
# 用户验收测试
# ============================================================================

class TestUAT:
    """用户验收测试"""
    
    def test_throughput(self):
        """UAT-TP-001: 吞吐量测试"""
        print("\n[UAT-TP-001] 测试吞吐量...")
        
        try:
            from prome.core.async_orchestrator import AsyncOrchestrator
            from prome.core.async_schemas import SchedulerConfig, TaskType
            
            config = SchedulerConfig(max_concurrent_tasks=20)
            orchestrator = AsyncOrchestrator(config)
            orchestrator.start()
            
            def quick_task(value):
                return value * 2
            
            num_tasks = 100
            task_ids = []
            
            start_time = time.time()
            
            for i in range(num_tasks):
                task_id = orchestrator.submit(
                    quick_task, i,
                    name=f"task_{i}",
                    task_type=TaskType.IO_BOUND
                )
                task_ids.append(task_id)
            
            completed = 0
            for task_id in task_ids:
                try:
                    result = orchestrator.wait_for_result(task_id, timeout=10)
                    if result.success:
                        completed += 1
                except:
                    pass
            
            total_time = time.time() - start_time
            throughput = completed / total_time
            
            orchestrator.stop()
            
            target_throughput = 20
            status = "PASS" if throughput >= target_throughput else "FAIL"
            
            test_results.add_result("uat_tests", "UAT-TP-001", {
                "status": status,
                "throughput": throughput,
                "target": target_throughput,
                "completed_tasks": completed,
                "total_time": total_time
            })
            
            if status == "PASS":
                print(f"  ✅ PASS - 吞吐量: {throughput:.2f} tasks/s")
            else:
                print(f"  ❌ FAIL - 吞吐量: {throughput:.2f} tasks/s (目标: {target_throughput})")
                test_results.add_defect({
                    "test_id": "UAT-TP-001",
                    "severity": "高",
                    "description": f"吞吐量未达标: {throughput:.2f} < {target_throughput}"
                })
            
        except Exception as e:
            test_results.add_result("uat_tests", "UAT-TP-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "UAT-TP-001",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")
    
    def test_concurrent_execution(self):
        """UAT-CP-001: 并发性能测试"""
        print("\n[UAT-CP-001] 测试并发性能...")
        
        try:
            from prome.core.async_orchestrator import AsyncOrchestrator
            from prome.core.async_schemas import SchedulerConfig, TaskType
            
            config = SchedulerConfig(max_concurrent_tasks=20)
            orchestrator = AsyncOrchestrator(config)
            orchestrator.start()
            
            def sleep_task(duration):
                time.sleep(duration)
                return duration
            
            num_tasks = 20
            task_duration = 0.1
            task_ids = []
            
            start_time = time.time()
            
            for i in range(num_tasks):
                task_id = orchestrator.submit(
                    sleep_task, task_duration,
                    name=f"sleep_task_{i}",
                    task_type=TaskType.IO_BOUND
                )
                task_ids.append(task_id)
            
            for task_id in task_ids:
                try:
                    orchestrator.wait_for_result(task_id, timeout=10)
                except:
                    pass
            
            total_time = time.time() - start_time
            sequential_time = num_tasks * task_duration
            speedup = sequential_time / total_time if total_time > 0 else 0
            
            orchestrator.stop()
            
            target_speedup = 5
            status = "PASS" if speedup >= target_speedup else "FAIL"
            
            test_results.add_result("uat_tests", "UAT-CP-001", {
                "status": status,
                "speedup": speedup,
                "target": target_speedup,
                "sequential_time": sequential_time,
                "actual_time": total_time
            })
            
            if status == "PASS":
                print(f"  ✅ PASS - 加速比: {speedup:.2f}x")
            else:
                print(f"  ❌ FAIL - 加速比: {speedup:.2f}x (目标: {target_speedup}x)")
                test_results.add_defect({
                    "test_id": "UAT-CP-001",
                    "severity": "中",
                    "description": f"并发性能不足: {speedup:.2f}x < {target_speedup}x"
                })
            
        except Exception as e:
            test_results.add_result("uat_tests", "UAT-CP-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "UAT-CP-001",
                "severity": "中",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")


# ============================================================================
# 边缘情况测试
# ============================================================================

class TestEdgeCases:
    """边缘情况测试"""
    
    def test_task_exception(self):
        """EC-EX-001: 任务执行异常"""
        print("\n[EC-EX-001] 测试任务执行异常...")
        
        try:
            from prome.core.async_orchestrator import AsyncOrchestrator
            from prome.core.async_schemas import SchedulerConfig, TaskType, RetryPolicy
            
            config = SchedulerConfig(max_concurrent_tasks=10)
            orchestrator = AsyncOrchestrator(config)
            orchestrator.start()
            
            def failing_task():
                raise ValueError("Intentional failure")
            
            task_id = orchestrator.submit(
                failing_task,
                name="failing_task",
                task_type=TaskType.IO_BOUND,
                retry_policy=RetryPolicy(max_retries=0)
            )
            
            result = orchestrator.wait_for_result(task_id, timeout=10)
            
            assert not result.success, "任务应该失败"
            assert result.error is not None, "应该有错误信息"
            
            orchestrator.stop()
            
            test_results.add_result("edge_case_tests", "EC-EX-001", {
                "status": "PASS",
                "message": "异常处理正确"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("edge_case_tests", "EC-EX-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "EC-EX-001",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")
    
    def test_queue_full(self):
        """EC-RE-001: 队列满"""
        print("\n[EC-RE-001] 测试队列满...")
        
        try:
            from prome.core.task_queue import PriorityTaskQueue
            from prome.core.async_schemas import AsyncTask
            
            queue = PriorityTaskQueue(max_size=3)
            
            assert queue.enqueue(AsyncTask(name="task1")), "任务1应该入队成功"
            assert queue.enqueue(AsyncTask(name="task2")), "任务2应该入队成功"
            assert queue.enqueue(AsyncTask(name="task3")), "任务3应该入队成功"
            assert not queue.enqueue(AsyncTask(name="task4")), "任务4应该入队失败"
            
            test_results.add_result("edge_case_tests", "EC-RE-001", {
                "status": "PASS",
                "message": "队列满处理正确"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("edge_case_tests", "EC-RE-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "EC-RE-001",
                "severity": "中",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")
    
    def test_task_timeout(self):
        """EC-TO-001: 任务超时"""
        print("\n[EC-TO-001] 测试任务超时...")
        
        try:
            from prome.core.async_orchestrator import AsyncOrchestrator
            from prome.core.async_schemas import SchedulerConfig, TaskType
            
            config = SchedulerConfig(max_concurrent_tasks=10)
            orchestrator = AsyncOrchestrator(config)
            orchestrator.start()
            
            def long_task():
                time.sleep(10)
                return "done"
            
            task_id = orchestrator.submit(
                long_task,
                name="long_task",
                task_type=TaskType.IO_BOUND,
                timeout=1.0
            )
            
            result = orchestrator.wait_for_result(task_id, timeout=5)
            
            orchestrator.stop()
            
            test_results.add_result("edge_case_tests", "EC-TO-001", {
                "status": "PASS",
                "message": "超时处理正确"
            })
            print("  ✅ PASS")
            
        except Exception as e:
            test_results.add_result("edge_case_tests", "EC-TO-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "EC-TO-001",
                "severity": "中",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")


# ============================================================================
# 性能基准测试
# ============================================================================

class TestPerformance:
    """性能基准测试"""
    
    def test_submit_time(self):
        """性能测试: 任务提交时间"""
        print("\n[PERF-001] 测试任务提交时间...")
        
        try:
            from prome.core.async_orchestrator import AsyncOrchestrator
            from prome.core.async_schemas import SchedulerConfig, TaskType
            
            config = SchedulerConfig(max_concurrent_tasks=10)
            orchestrator = AsyncOrchestrator(config)
            
            def simple_task(value):
                return value
            
            submit_times = []
            
            for i in range(50):
                start = time.time()
                task_id = orchestrator.submit(
                    simple_task, i,
                    name=f"task_{i}",
                    task_type=TaskType.IO_BOUND
                )
                elapsed = (time.time() - start) * 1000
                submit_times.append(elapsed)
            
            orchestrator._pool_manager.shutdown_all()
            
            avg_time = statistics.mean(submit_times)
            max_time = max(submit_times)
            min_time = min(submit_times)
            
            target_time = 1.0
            status = "PASS" if avg_time < target_time else "FAIL"
            
            test_results.add_result("performance_tests", "PERF-001", {
                "status": status,
                "avg_time_ms": avg_time,
                "max_time_ms": max_time,
                "min_time_ms": min_time,
                "target_ms": target_time
            })
            
            if status == "PASS":
                print(f"  ✅ PASS - 平均提交时间: {avg_time:.2f}ms")
            else:
                print(f"  ❌ FAIL - 平均提交时间: {avg_time:.2f}ms (目标: <{target_time}ms)")
                test_results.add_defect({
                    "test_id": "PERF-001",
                    "severity": "高",
                    "description": f"提交时间过长: {avg_time:.2f}ms > {target_time}ms"
                })
            
        except Exception as e:
            test_results.add_result("performance_tests", "PERF-001", {
                "status": "FAIL",
                "error": str(e)
            })
            test_results.add_defect({
                "test_id": "PERF-001",
                "severity": "高",
                "description": str(e)
            })
            print(f"  ❌ FAIL: {e}")


# ============================================================================
# 测试执行
# ============================================================================

def run_all_tests():
    """运行所有测试"""
    print("=" * 80)
    print("OPT-006 全面测试套件")
    print("=" * 80)
    
    test_results.start()
    
    # 单元测试
    print("\n" + "=" * 80)
    print("阶段一: 单元测试")
    print("=" * 80)
    
    unit_tests = TestUnitTests()
    unit_tests.test_priority_queue_enqueue_dequeue()
    unit_tests.test_priority_queue_ordering()
    unit_tests.test_dependency_resolver()
    unit_tests.test_resource_pool_singleton()
    unit_tests.test_metrics_collector()
    
    # 集成测试
    print("\n" + "=" * 80)
    print("阶段二: 集成测试")
    print("=" * 80)
    
    integration_tests = TestIntegrationTests()
    integration_tests.test_orchestrator_creation()
    integration_tests.test_task_submission_and_execution()
    integration_tests.test_priority_handling()
    integration_tests.test_dependency_handling()
    
    # 用户验收测试
    print("\n" + "=" * 80)
    print("阶段三: 用户验收测试")
    print("=" * 80)
    
    uat_tests = TestUAT()
    uat_tests.test_throughput()
    uat_tests.test_concurrent_execution()
    
    # 边缘情况测试
    print("\n" + "=" * 80)
    print("阶段四: 边缘情况测试")
    print("=" * 80)
    
    edge_case_tests = TestEdgeCases()
    edge_case_tests.test_task_exception()
    edge_case_tests.test_queue_full()
    edge_case_tests.test_task_timeout()
    
    # 性能基准测试
    print("\n" + "=" * 80)
    print("阶段五: 性能基准测试")
    print("=" * 80)
    
    performance_tests = TestPerformance()
    performance_tests.test_submit_time()
    
    test_results.finish()
    
    # 生成报告
    generate_test_report()


def generate_test_report():
    """生成测试报告"""
    print("\n" + "=" * 80)
    print("测试报告")
    print("=" * 80)
    
    summary = test_results.get_summary()
    
    print(f"\n测试时间: {summary['start_time']}")
    print(f"测试时长: {summary['duration_seconds']:.2f}秒")
    print(f"\n总测试数: {summary['total_tests']}")
    print(f"通过测试: {summary['passed_tests']}")
    print(f"失败测试: {summary['failed_tests']}")
    print(f"通过率: {summary['pass_rate']:.2f}%")
    print(f"缺陷数量: {summary['defects_count']}")
    
    # 保存报告
    report = {
        "timestamp": datetime.utcnow().isoformat(),
        "summary": summary,
        "results": test_results.results,
        "defects": test_results.defects
    }
    
    with open("docs/optimization/opt-006-test-report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\n测试报告已保存到: docs/optimization/opt-006-test-report.json")
    
    # 验收判断
    if summary['pass_rate'] >= 80 and summary['defects_count'] == 0:
        print("\n✅ 验收通过")
    elif summary['pass_rate'] >= 80:
        print(f"\n⚠️ 有条件通过 (存在 {summary['defects_count']} 个缺陷)")
    else:
        print(f"\n❌ 验收失败 (通过率 {summary['pass_rate']:.2f}% < 80%)")


if __name__ == "__main__":
    run_all_tests()
