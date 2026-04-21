"""
OPT-006 并行处理性能分析脚本
分析现有系统的性能瓶颈并生成优化建议
"""
import time
import threading
import multiprocessing
from typing import List, Dict, Any
import statistics
from datetime import datetime
import json

from prome.core.async_orchestrator import AsyncOrchestrator
from prome.core.async_schemas import (
    SchedulerConfig, TaskPriority, TaskType, RetryPolicy
)


class PerformanceAnalyzer:
    """性能分析器"""
    
    def __init__(self):
        self.results = {}
        
    def analyze_task_scheduling(self) -> Dict[str, Any]:
        """分析任务调度性能"""
        print("\n=== 分析任务调度性能 ===")
        
        config = SchedulerConfig(
            max_concurrent_tasks=10,
            enable_priority_queue=True,
            enable_dependency_resolution=True
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        submit_times = []
        schedule_times = []
        
        def simple_task(value):
            return value
        
        for i in range(100):
            start = time.time()
            task_id = orchestrator.submit(
                simple_task, i,
                name=f"test_task_{i}",
                priority=TaskPriority.MEDIUM,
                task_type=TaskType.IO_BOUND
            )
            submit_time = time.time() - start
            submit_times.append(submit_time * 1000)
        
        time.sleep(1)
        
        orchestrator.stop()
        
        avg_submit = statistics.mean(submit_times)
        max_submit = max(submit_times)
        min_submit = min(submit_times)
        
        result = {
            "avg_submit_time_ms": avg_submit,
            "max_submit_time_ms": max_submit,
            "min_submit_time_ms": min_submit,
            "total_tasks": 100,
            "status": "PASS" if avg_submit < 5.0 else "FAIL"
        }
        
        print(f"平均提交时间: {avg_submit:.2f}ms")
        print(f"最大提交时间: {max_submit:.2f}ms")
        print(f"最小提交时间: {min_submit:.2f}ms")
        print(f"状态: {result['status']}")
        
        self.results["task_scheduling"] = result
        return result
    
    def analyze_concurrent_execution(self) -> Dict[str, Any]:
        """分析并发执行性能"""
        print("\n=== 分析并发执行性能 ===")
        
        config = SchedulerConfig(
            max_concurrent_tasks=20
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        execution_times = []
        
        def cpu_task(duration=0.1):
            start = time.time()
            end_time = start + duration
            while time.time() < end_time:
                _ = sum(range(1000))
            return time.time() - start
        
        task_ids = []
        start_time = time.time()
        
        for i in range(50):
            task_id = orchestrator.submit(
                cpu_task, 0.1,
                name=f"cpu_task_{i}",
                task_type=TaskType.IO_BOUND
            )
            task_ids.append(task_id)
        
        for task_id in task_ids:
            result = orchestrator.wait_for_result(task_id, timeout=30)
            if result.success:
                execution_times.append(result.execution_time)
        
        total_time = time.time() - start_time
        orchestrator.stop()
        
        avg_exec = statistics.mean(execution_times) if execution_times else 0
        throughput = len(task_ids) / total_time
        
        result = {
            "total_tasks": len(task_ids),
            "total_time_s": total_time,
            "avg_execution_time_s": avg_exec,
            "throughput_tasks_per_s": throughput,
            "max_concurrent": config.max_concurrent_tasks,
            "status": "PASS" if throughput >= 10 else "FAIL"
        }
        
        print(f"总任务数: {len(task_ids)}")
        print(f"总耗时: {total_time:.2f}s")
        print(f"平均执行时间: {avg_exec:.2f}s")
        print(f"吞吐量: {throughput:.2f} tasks/s")
        print(f"状态: {result['status']}")
        
        self.results["concurrent_execution"] = result
        return result
    
    def analyze_resource_utilization(self) -> Dict[str, Any]:
        """分析资源利用率"""
        print("\n=== 分析资源利用率 ===")
        
        config = SchedulerConfig(
            max_concurrent_tasks=multiprocessing.cpu_count() * 2
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        status_samples = []
        
        def cpu_intensive_task():
            start = time.time()
            while time.time() - start < 0.5:
                _ = sum(range(10000))
            return True
        
        task_ids = []
        for i in range(40):
            task_id = orchestrator.submit(
                cpu_intensive_task,
                name=f"intensive_task_{i}",
                task_type=TaskType.IO_BOUND
            )
            task_ids.append(task_id)
        
        for _ in range(10):
            status = orchestrator.get_status()
            status_samples.append({
                "active_tasks": status["active_tasks"],
                "queue_size": status["queue_size"]
            })
            time.sleep(0.1)
        
        for task_id in task_ids:
            orchestrator.wait_for_result(task_id, timeout=30)
        
        orchestrator.stop()
        
        avg_active = statistics.mean([s["active_tasks"] for s in status_samples])
        max_active = max([s["active_tasks"] for s in status_samples])
        
        result = {
            "avg_active_tasks": avg_active,
            "max_active_tasks": max_active,
            "max_concurrent_config": config.max_concurrent_tasks,
            "utilization_percent": (avg_active / config.max_concurrent_tasks) * 100,
            "status": "PASS" if avg_active > config.max_concurrent_tasks * 0.5 else "FAIL"
        }
        
        print(f"平均活跃任务数: {avg_active:.2f}")
        print(f"最大活跃任务数: {max_active}")
        print(f"资源利用率: {result['utilization_percent']:.2f}%")
        print(f"状态: {result['status']}")
        
        self.results["resource_utilization"] = result
        return result
    
    def analyze_priority_handling(self) -> Dict[str, Any]:
        """分析优先级处理"""
        print("\n=== 分析优先级处理 ===")
        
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
            (TaskPriority.CRITICAL, 0),
            (TaskPriority.BACKGROUND, 4)
        ]
        
        for priority, value in priorities:
            orchestrator.submit(
                order_task, value,
                name=f"task_priority_{priority.name}",
                priority=priority,
                task_type=TaskType.IO_BOUND
            )
        
        time.sleep(1)
        orchestrator.stop()
        
        is_correct_order = execution_order == sorted(execution_order)
        
        result = {
            "execution_order": execution_order,
            "expected_order": list(range(5)),
            "is_correct": is_correct_order,
            "status": "PASS" if is_correct_order else "FAIL"
        }
        
        print(f"执行顺序: {execution_order}")
        print(f"预期顺序: {list(range(5))}")
        print(f"顺序正确: {is_correct_order}")
        print(f"状态: {result['status']}")
        
        self.results["priority_handling"] = result
        return result
    
    def analyze_dependency_resolution(self) -> Dict[str, Any]:
        """分析依赖解析"""
        print("\n=== 分析依赖解析 ===")
        
        config = SchedulerConfig(
            max_concurrent_tasks=5,
            enable_dependency_resolution=True
        )
        
        orchestrator = AsyncOrchestrator(config)
        orchestrator.start()
        
        execution_log = []
        
        def log_task(name):
            execution_log.append(name)
            time.sleep(0.05)
            return name
        
        task_a = orchestrator.submit(log_task, "A", name="task_a", task_type=TaskType.IO_BOUND)
        task_b = orchestrator.submit(log_task, "B", name="task_b", task_type=TaskType.IO_BOUND)
        task_c = orchestrator.submit(
            log_task, "C",
            name="task_c",
            dependencies=[task_a, task_b],
            task_type=TaskType.IO_BOUND
        )
        task_d = orchestrator.submit(
            log_task, "D",
            name="task_d",
            dependencies=[task_c],
            task_type=TaskType.IO_BOUND
        )
        
        orchestrator.wait_for_result(task_d, timeout=10)
        orchestrator.stop()
        
        a_idx = execution_log.index("A")
        b_idx = execution_log.index("B")
        c_idx = execution_log.index("C")
        d_idx = execution_log.index("D")
        
        correct = (
            c_idx > a_idx and c_idx > b_idx and
            d_idx > c_idx
        )
        
        result = {
            "execution_log": execution_log,
            "dependencies_respected": correct,
            "status": "PASS" if correct else "FAIL"
        }
        
        print(f"执行日志: {execution_log}")
        print(f"依赖关系被遵守: {correct}")
        print(f"状态: {result['status']}")
        
        self.results["dependency_resolution"] = result
        return result
    
    def identify_bottlenecks(self) -> List[Dict[str, Any]]:
        """识别性能瓶颈"""
        print("\n=== 识别性能瓶颈 ===")
        
        bottlenecks = []
        
        if "task_scheduling" in self.results:
            if self.results["task_scheduling"]["status"] == "FAIL":
                bottlenecks.append({
                    "area": "任务调度",
                    "issue": "任务提交时间过长",
                    "current": f"{self.results['task_scheduling']['avg_submit_time_ms']:.2f}ms",
                    "target": "<5ms",
                    "impact": "高",
                    "recommendation": "优化优先级队列实现，减少锁竞争"
                })
        
        if "concurrent_execution" in self.results:
            if self.results["concurrent_execution"]["status"] == "FAIL":
                bottlenecks.append({
                    "area": "并发执行",
                    "issue": "吞吐量不足",
                    "current": f"{self.results['concurrent_execution']['throughput_tasks_per_s']:.2f} tasks/s",
                    "target": ">=10 tasks/s",
                    "impact": "高",
                    "recommendation": "增加并发任务数，优化任务分发机制"
                })
        
        if "resource_utilization" in self.results:
            if self.results["resource_utilization"]["status"] == "FAIL":
                bottlenecks.append({
                    "area": "资源利用",
                    "issue": "资源利用率低",
                    "current": f"{self.results['resource_utilization']['utilization_percent']:.2f}%",
                    "target": ">50%",
                    "impact": "中",
                    "recommendation": "实现负载均衡，优化任务分配策略"
                })
        
        if "priority_handling" in self.results:
            if self.results["priority_handling"]["status"] == "FAIL":
                bottlenecks.append({
                    "area": "优先级处理",
                    "issue": "优先级排序不正确",
                    "current": str(self.results["priority_handling"]["execution_order"]),
                    "target": "按优先级降序执行",
                    "impact": "中",
                    "recommendation": "检查优先级队列实现"
                })
        
        if "dependency_resolution" in self.results:
            if self.results["dependency_resolution"]["status"] == "FAIL":
                bottlenecks.append({
                    "area": "依赖解析",
                    "issue": "依赖关系未被正确处理",
                    "current": str(self.results["dependency_resolution"]["execution_log"]),
                    "target": "按依赖关系顺序执行",
                    "impact": "高",
                    "recommendation": "检查依赖解析器实现"
                })
        
        self.results["bottlenecks"] = bottlenecks
        
        for i, bottleneck in enumerate(bottlenecks, 1):
            print(f"\n瓶颈 {i}:")
            print(f"  领域: {bottleneck['area']}")
            print(f"  问题: {bottleneck['issue']}")
            print(f"  当前: {bottleneck['current']}")
            print(f"  目标: {bottleneck['target']}")
            print(f"  影响: {bottleneck['impact']}")
            print(f"  建议: {bottleneck['recommendation']}")
        
        if not bottlenecks:
            print("\n未发现明显性能瓶颈")
        
        return bottlenecks
    
    def generate_optimization_plan(self) -> Dict[str, Any]:
        """生成优化计划"""
        print("\n=== 生成优化计划 ===")
        
        plan = {
            "timestamp": datetime.utcnow().isoformat(),
            "current_metrics": {
                "throughput": self.results.get("concurrent_execution", {}).get("throughput_tasks_per_s", 0),
                "avg_submit_time": self.results.get("task_scheduling", {}).get("avg_submit_time_ms", 0),
                "resource_utilization": self.results.get("resource_utilization", {}).get("utilization_percent", 0)
            },
            "target_metrics": {
                "throughput": 30.0,
                "avg_submit_time": 2.0,
                "resource_utilization": 80.0
            },
            "optimization_items": [
                {
                    "id": "OPT-006-1",
                    "name": "任务调度算法优化",
                    "priority": "高",
                    "description": "优化优先级队列和依赖解析算法",
                    "tasks": [
                        "实现更高效的优先级队列",
                        "优化依赖图遍历算法",
                        "添加任务执行时间预估"
                    ]
                },
                {
                    "id": "OPT-006-2",
                    "name": "负载均衡策略改进",
                    "priority": "高",
                    "description": "实现动态负载均衡和任务窃取",
                    "tasks": [
                        "实现动态负载监控",
                        "实现自适应负载均衡",
                        "实现任务窃取机制"
                    ]
                },
                {
                    "id": "OPT-006-3",
                    "name": "性能监控完善",
                    "priority": "中",
                    "description": "增强性能监控和预警能力",
                    "tasks": [
                        "添加实时性能指标",
                        "实现性能预警机制",
                        "生成性能报告"
                    ]
                }
            ]
        }
        
        self.results["optimization_plan"] = plan
        
        print(f"优化计划已生成，包含 {len(plan['optimization_items'])} 个优化项")
        
        return plan
    
    def save_results(self, filename: str = "performance_analysis_report.json"):
        """保存分析结果"""
        filepath = f"docs/optimization/{filename}"
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False, default=str)
        print(f"\n分析结果已保存到: {filepath}")
    
    def run_full_analysis(self):
        """运行完整分析"""
        print("=" * 60)
        print("OPT-006 并行处理性能分析")
        print("=" * 60)
        
        self.analyze_task_scheduling()
        self.analyze_concurrent_execution()
        self.analyze_resource_utilization()
        self.analyze_priority_handling()
        self.analyze_dependency_resolution()
        self.identify_bottlenecks()
        self.generate_optimization_plan()
        self.save_results()
        
        print("\n" + "=" * 60)
        print("性能分析完成")
        print("=" * 60)


if __name__ == "__main__":
    analyzer = PerformanceAnalyzer()
    analyzer.run_full_analysis()
