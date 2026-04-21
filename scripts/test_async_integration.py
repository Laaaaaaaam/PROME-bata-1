"""
异步任务调度系统集成测试和性能测试
验证系统在高负载下的稳定性和性能指标
"""
import pytest
import time
import asyncio
import random
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from prome.core.async_schemas import (
    AsyncTask, TaskPriority, TaskStatus, TaskType,
    RetryPolicy, SchedulerConfig, PoolConfig
)
from prome.core.async_orchestrator import AsyncOrchestrator


class TestIntegration:
    """集成测试"""
    
    def test_full_workflow(self):
        """测试完整工作流程"""
        config = SchedulerConfig(
            max_concurrent_tasks=10,
            enable_priority_queue=True,
            enable_dependency_resolution=True,
            enable_auto_retry=True
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        results = {}
        
        def compute_task(x, y):
            time.sleep(0.1)
            return x + y
        
        def process_result(value):
            time.sleep(0.05)
            return value * 2
        
        task1_id = orchestrator.submit(
            compute_task, 10, 20,
            name="compute_1",
            priority=TaskPriority.HIGH
        )
        
        task2_id = orchestrator.submit(
            compute_task, 30, 40,
            name="compute_2",
            priority=TaskPriority.HIGH
        )
        
        task3_id = orchestrator.submit(
            process_result, 100,
            name="process_1",
            priority=TaskPriority.MEDIUM,
            dependencies=[task1_id, task2_id]
        )
        
        result1 = orchestrator.wait_for_result(task1_id, timeout=10)
        result2 = orchestrator.wait_for_result(task2_id, timeout=10)
        result3 = orchestrator.wait_for_result(task3_id, timeout=10)
        
        assert result1.success
        assert result1.result == 30
        
        assert result2.success
        assert result2.result == 70
        
        assert result3.success
        assert result3.result == 200
        
        orchestrator.stop()
    
    def test_error_handling_and_retry(self):
        """测试错误处理和重试机制"""
        config = SchedulerConfig(
            max_concurrent_tasks=5,
            default_retry_policy=RetryPolicy(
                max_retries=3,
                retry_delay=0.1,
                exponential_backoff=True
            )
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        attempt_counts = {}
        
        def flaky_task(task_id):
            if task_id not in attempt_counts:
                attempt_counts[task_id] = 0
            attempt_counts[task_id] += 1
            
            if attempt_counts[task_id] < 3:
                raise ConnectionError("Simulated connection error")
            return f"success_{task_id}"
        
        task_ids = []
        for i in range(5):
            task_id = orchestrator.submit(
                flaky_task, i,
                name=f"flaky_task_{i}",
                retry_policy=RetryPolicy(max_retries=5, retry_delay=0.1)
            )
            task_ids.append(task_id)
        
        success_count = 0
        for task_id in task_ids:
            result = orchestrator.wait_for_result(task_id, timeout=15)
            if result.success:
                success_count += 1
        
        assert success_count == 5
        
        orchestrator.stop()
    
    def test_complex_dependency_graph(self):
        """测试复杂依赖图"""
        config = SchedulerConfig(
            max_concurrent_tasks=5,
            enable_dependency_resolution=True
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        execution_order = []
        
        def record_task(name):
            execution_order.append(name)
            time.sleep(0.05)
            return name
        
        task_a = orchestrator.submit(record_task, "A", name="task_A")
        task_b = orchestrator.submit(record_task, "B", name="task_B")
        task_c = orchestrator.submit(
            record_task, "C",
            name="task_C",
            dependencies=[task_a]
        )
        task_d = orchestrator.submit(
            record_task, "D",
            name="task_D",
            dependencies=[task_a, task_b]
        )
        task_e = orchestrator.submit(
            record_task, "E",
            name="task_E",
            dependencies=[task_c, task_d]
        )
        
        orchestrator.wait_for_result(task_e, timeout=10)
        
        assert "A" in execution_order
        assert "B" in execution_order
        assert "C" in execution_order
        assert "D" in execution_order
        assert "E" in execution_order
        
        assert execution_order.index("A") < execution_order.index("C")
        assert execution_order.index("A") < execution_order.index("D")
        assert execution_order.index("B") < execution_order.index("D")
        assert execution_order.index("C") < execution_order.index("E")
        assert execution_order.index("D") < execution_order.index("E")
        
        orchestrator.stop()
    
    def test_mixed_task_types(self):
        """测试混合任务类型"""
        config = SchedulerConfig(
            max_concurrent_tasks=10
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        def cpu_intensive(n):
            result = 0
            for i in range(n):
                result += i ** 2
            return result
        
        def io_simulated(duration):
            time.sleep(duration)
            return f"io_complete_{duration}"
        
        task_ids = []
        
        for i in range(5):
            task_id = orchestrator.submit(
                cpu_intensive, 1000,
                name=f"cpu_task_{i}",
                task_type=TaskType.COMPUTE,
                priority=TaskPriority.MEDIUM
            )
            task_ids.append(task_id)
        
        for i in range(5):
            task_id = orchestrator.submit(
                io_simulated, 0.1,
                name=f"io_task_{i}",
                task_type=TaskType.IO_BOUND,
                priority=TaskPriority.HIGH
            )
            task_ids.append(task_id)
        
        completed = 0
        for task_id in task_ids:
            result = orchestrator.wait_for_result(task_id, timeout=10)
            if result.success:
                completed += 1
        
        assert completed == 10
        
        orchestrator.stop()


class TestPerformance:
    """性能测试"""
    
    def test_throughput(self):
        """测试吞吐量"""
        config = SchedulerConfig(
            max_concurrent_tasks=20
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        num_tasks = 100
        task_ids = []
        
        def quick_task(x):
            return x * 2
        
        start_time = time.time()
        
        for i in range(num_tasks):
            task_id = orchestrator.submit(
                quick_task, i,
                name=f"task_{i}"
            )
            task_ids.append(task_id)
        
        for task_id in task_ids:
            orchestrator.wait_for_result(task_id, timeout=30)
        
        elapsed = time.time() - start_time
        throughput = num_tasks / elapsed
        
        print(f"\n吞吐量测试结果:")
        print(f"  任务数量: {num_tasks}")
        print(f"  总耗时: {elapsed:.2f}s")
        print(f"  吞吐量: {throughput:.2f} 任务/秒")
        
        assert throughput > 10
        
        orchestrator.stop()
    
    def test_concurrent_scaling(self):
        """测试并发扩展能力"""
        results = {}
        
        for max_concurrent in [1, 5, 10, 20]:
            config = SchedulerConfig(
                max_concurrent_tasks=max_concurrent
            )
            
            orchestrator = AsyncOrchestrator(config)
            orchestrator.start()
            
            num_tasks = 50
            task_ids = []
            
            def sleep_task():
                time.sleep(0.1)
                return True
            
            start_time = time.time()
            
            for i in range(num_tasks):
                task_id = orchestrator.submit(
                    sleep_task,
                    name=f"task_{i}"
                )
                task_ids.append(task_id)
            
            for task_id in task_ids:
                orchestrator.wait_for_result(task_id, timeout=30)
            
            elapsed = time.time() - start_time
            throughput = num_tasks / elapsed
            
            results[max_concurrent] = {
                "elapsed": elapsed,
                "throughput": throughput
            }
            
            orchestrator.stop()
        
        print("\n并发扩展测试结果:")
        for max_concurrent, data in results.items():
            print(f"  并发数={max_concurrent}: "
                  f"耗时={data['elapsed']:.2f}s, "
                  f"吞吐量={data['throughput']:.2f} 任务/秒")
        
        assert results[10]["throughput"] > results[1]["throughput"]
        assert results[20]["throughput"] > results[5]["throughput"]
    
    def test_latency(self):
        """测试任务调度延迟"""
        config = SchedulerConfig(
            max_concurrent_tasks=10
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        latencies = []
        
        def instant_task():
            return True
        
        for i in range(100):
            start = time.time()
            task_id = orchestrator.submit(
                instant_task,
                name=f"latency_test_{i}"
            )
            
            result = orchestrator.wait_for_result(task_id, timeout=5)
            latency = time.time() - start
            latencies.append(latency)
        
        avg_latency = sum(latencies) / len(latencies)
        max_latency = max(latencies)
        min_latency = min(latencies)
        
        print(f"\n延迟测试结果:")
        print(f"  平均延迟: {avg_latency*1000:.2f}ms")
        print(f"  最大延迟: {max_latency*1000:.2f}ms")
        print(f"  最小延迟: {min_latency*1000:.2f}ms")
        
        assert avg_latency < 0.1
        
        orchestrator.stop()
    
    def test_resource_utilization(self):
        """测试资源利用率"""
        config = SchedulerConfig(
            max_concurrent_tasks=15,
            thread_pool_config=PoolConfig(
                pool_name="test_thread",
                pool_type="thread",
                min_workers=5,
                max_workers=20,
                auto_scale=True
            )
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        def cpu_task(n):
            result = 0
            for i in range(n):
                result += i ** 2
            return result
        
        task_ids = []
        for i in range(50):
            task_id = orchestrator.submit(
                cpu_task, 10000,
                name=f"cpu_task_{i}",
                task_type=TaskType.COMPUTE
            )
            task_ids.append(task_id)
        
        time.sleep(0.5)
        
        status = orchestrator.get_status()
        pool_stats = status["pool_stats"]
        
        print("\n资源利用率测试结果:")
        for pool_name, stats in pool_stats.items():
            print(f"  {pool_name}:")
            print(f"    当前工作数: {stats['current_workers']}")
            print(f"    活跃任务: {stats['active_tasks']}")
            print(f"    利用率: {stats['utilization']:.2%}")
        
        for task_id in task_ids:
            orchestrator.wait_for_result(task_id, timeout=30)
        
        orchestrator.stop()
    
    def test_long_running_stability(self):
        """测试长时间运行稳定性"""
        config = SchedulerConfig(
            max_concurrent_tasks=10
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        task_count = 500
        completed = 0
        failed = 0
        
        def stable_task(x):
            time.sleep(random.uniform(0.01, 0.05))
            if random.random() < 0.05:
                raise ValueError("Random failure")
            return x * 2
        
        task_ids = []
        for i in range(task_count):
            task_id = orchestrator.submit(
                stable_task, i,
                name=f"stable_task_{i}",
                retry_policy=RetryPolicy(max_retries=2, retry_delay=0.05)
            )
            task_ids.append(task_id)
        
        for task_id in task_ids:
            result = orchestrator.wait_for_result(task_id, timeout=30)
            if result.success:
                completed += 1
            else:
                failed += 1
        
        success_rate = completed / task_count
        
        print(f"\n长时间运行稳定性测试结果:")
        print(f"  总任务数: {task_count}")
        print(f"  成功数: {completed}")
        print(f"  失败数: {failed}")
        print(f"  成功率: {success_rate:.2%}")
        
        assert success_rate > 0.9
        
        orchestrator.stop()
    
    def test_priority_effectiveness(self):
        """测试优先级有效性"""
        config = SchedulerConfig(
            max_concurrent_tasks=1
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        execution_order = []
        
        def record_execution(priority_name):
            execution_order.append(priority_name)
            time.sleep(0.05)
            return priority_name
        
        task_ids = []
        
        task_ids.append(orchestrator.submit(
            record_execution, "LOW",
            name="low_task",
            priority=TaskPriority.LOW
        ))
        
        task_ids.append(orchestrator.submit(
            record_execution, "CRITICAL",
            name="critical_task",
            priority=TaskPriority.CRITICAL
        ))
        
        task_ids.append(orchestrator.submit(
            record_execution, "HIGH",
            name="high_task",
            priority=TaskPriority.HIGH
        ))
        
        task_ids.append(orchestrator.submit(
            record_execution, "MEDIUM",
            name="medium_task",
            priority=TaskPriority.MEDIUM
        ))
        
        for task_id in task_ids:
            orchestrator.wait_for_result(task_id, timeout=10)
        
        print(f"\n优先级测试结果:")
        print(f"  执行顺序: {execution_order}")
        
        assert execution_order[0] == "CRITICAL"
        assert execution_order[1] == "HIGH"
        assert execution_order[2] == "MEDIUM"
        assert execution_order[3] == "LOW"
        
        orchestrator.stop()


class TestStress:
    """压力测试"""
    
    def test_high_load(self):
        """测试高负载"""
        config = SchedulerConfig(
            max_concurrent_tasks=50
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        num_tasks = 1000
        task_ids = []
        
        def quick_task(x):
            return x + 1
        
        start_time = time.time()
        
        for i in range(num_tasks):
            task_id = orchestrator.submit(
                quick_task, i,
                name=f"stress_task_{i}"
            )
            task_ids.append(task_id)
        
        completed = 0
        for task_id in task_ids:
            result = orchestrator.wait_for_result(task_id, timeout=60)
            if result.success:
                completed += 1
        
        elapsed = time.time() - start_time
        throughput = completed / elapsed
        
        print(f"\n高负载测试结果:")
        print(f"  任务数量: {num_tasks}")
        print(f"  完成数量: {completed}")
        print(f"  总耗时: {elapsed:.2f}s")
        print(f"  吞吐量: {throughput:.2f} 任务/秒")
        
        assert completed > num_tasks * 0.95
        
        orchestrator.stop()
    
    def test_burst_traffic(self):
        """测试突发流量"""
        config = SchedulerConfig(
            max_concurrent_tasks=20
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        def burst_task(x):
            time.sleep(0.01)
            return x
        
        all_task_ids = []
        
        for burst in range(5):
            burst_tasks = []
            for i in range(50):
                task_id = orchestrator.submit(
                    burst_task, burst * 50 + i,
                    name=f"burst_{burst}_task_{i}"
                )
                burst_tasks.append(task_id)
            all_task_ids.extend(burst_tasks)
            time.sleep(0.1)
        
        completed = 0
        for task_id in all_task_ids:
            result = orchestrator.wait_for_result(task_id, timeout=60)
            if result.success:
                completed += 1
        
        print(f"\n突发流量测试结果:")
        print(f"  总任务数: {len(all_task_ids)}")
        print(f"  完成数: {completed}")
        
        assert completed > len(all_task_ids) * 0.95
        
        orchestrator.stop()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
