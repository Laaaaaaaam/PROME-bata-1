"""
OPT-006 优化后性能基准测试
测试优化后的并行处理性能
"""
import time
import threading
import json
from datetime import datetime
from typing import List, Dict, Any


def test_basic_performance():
    """测试基本性能（不使用orchestrator）"""
    print("\n" + "=" * 60)
    print("基本性能测试")
    print("=" * 60)
    
    from prome.core.task_queue import PriorityTaskQueue
    from prome.core.async_schemas import AsyncTask, TaskPriority
    
    queue = PriorityTaskQueue(max_size=1000)
    
    submit_times = []
    for i in range(100):
        task = AsyncTask(name=f"task_{i}", priority=TaskPriority.MEDIUM)
        start = time.time()
        queue.enqueue(task)
        elapsed = (time.time() - start) * 1000
        submit_times.append(elapsed)
    
    avg_submit = sum(submit_times) / len(submit_times)
    max_submit = max(submit_times)
    min_submit = min(submit_times)
    
    print(f"队列提交性能:")
    print(f"  平均: {avg_submit:.2f}ms")
    print(f"  最大: {max_submit:.2f}ms")
    print(f"  最小: {min_submit:.2f}ms")
    print(f"  状态: {'PASS' if avg_submit < 1.0 else 'FAIL'}")
    
    dequeue_times = []
    for i in range(100):
        start = time.time()
        task = queue.dequeue(timeout=0.01)
        elapsed = (time.time() - start) * 1000
        if task:
            dequeue_times.append(elapsed)
    
    if dequeue_times:
        avg_dequeue = sum(dequeue_times) / len(dequeue_times)
        print(f"\n队列出队性能:")
        print(f"  平均: {avg_dequeue:.2f}ms")
        print(f"  状态: {'PASS' if avg_dequeue < 1.0 else 'FAIL'}")
    
    return {
        "avg_submit_time_ms": avg_submit,
        "max_submit_time_ms": max_submit,
        "min_submit_time_ms": min_submit,
        "status": "PASS" if avg_submit < 1.0 else "FAIL"
    }


def test_thread_pool_performance():
    """测试线程池性能"""
    print("\n" + "=" * 60)
    print("线程池性能测试")
    print("=" * 60)
    
    from concurrent.futures import ThreadPoolExecutor
    
    def simple_task(value):
        return value * 2
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        submit_times = []
        futures = []
        
        for i in range(50):
            start = time.time()
            future = executor.submit(simple_task, i)
            elapsed = (time.time() - start) * 1000
            submit_times.append(elapsed)
            futures.append(future)
        
        results = [f.result() for f in futures]
        
        avg_submit = sum(submit_times) / len(submit_times)
        print(f"线程池提交性能:")
        print(f"  平均: {avg_submit:.2f}ms")
        print(f"  最大: {max(submit_times):.2f}ms")
        print(f"  最小: {min(submit_times):.2f}ms")
        print(f"  状态: {'PASS' if avg_submit < 1.0 else 'FAIL'}")
    
    return {
        "avg_submit_time_ms": avg_submit,
        "status": "PASS" if avg_submit < 1.0 else "FAIL"
    }


def test_orchestrator_performance():
    """测试编排器性能"""
    print("\n" + "=" * 60)
    print("编排器性能测试")
    print("=" * 60)
    
    try:
        from prome.core.async_orchestrator import AsyncOrchestrator, get_orchestrator
        from prome.core.async_schemas import SchedulerConfig, TaskType
        
        config = SchedulerConfig(
            max_concurrent_tasks=10,
            enable_priority_queue=True,
            enable_dependency_resolution=False
        )
        
        orchestrator = AsyncOrchestrator(config)
        
        def simple_task(value):
            return value * 2
        
        submit_times = []
        task_ids = []
        
        for i in range(20):
            start = time.time()
            task_id = orchestrator.submit(
                simple_task, i,
                name=f"task_{i}",
                task_type=TaskType.IO_BOUND
            )
            elapsed = (time.time() - start) * 1000
            submit_times.append(elapsed)
            task_ids.append(task_id)
        
        avg_submit = sum(submit_times) / len(submit_times)
        print(f"编排器提交性能:")
        print(f"  平均: {avg_submit:.2f}ms")
        print(f"  最大: {max(submit_times):.2f}ms")
        print(f"  最小: {min(submit_times):.2f}ms")
        print(f"  状态: {'PASS' if avg_submit < 5.0 else 'FAIL'}")
        
        orchestrator._pool_manager.shutdown_all()
        
        return {
            "avg_submit_time_ms": avg_submit,
            "status": "PASS" if avg_submit < 5.0 else "FAIL"
        }
        
    except Exception as e:
        print(f"编排器测试失败: {e}")
        return {
            "avg_submit_time_ms": -1,
            "status": "ERROR",
            "error": str(e)
        }


def generate_report(results: Dict[str, Any]):
    """生成性能报告"""
    print("\n" + "=" * 60)
    print("性能测试报告")
    print("=" * 60)
    
    print(f"\n测试时间: {datetime.utcnow().isoformat()}")
    
    print("\n测试结果:")
    for test_name, result in results.items():
        print(f"\n{test_name}:")
        for key, value in result.items():
            print(f"  {key}: {value}")
    
    report = {
        "timestamp": datetime.utcnow().isoformat(),
        "results": results,
        "optimization_status": {
            "queue_optimization": "完成" if results.get("basic", {}).get("status") == "PASS" else "待优化",
            "thread_pool_optimization": "完成" if results.get("thread_pool", {}).get("status") == "PASS" else "待优化",
            "orchestrator_optimization": "完成" if results.get("orchestrator", {}).get("status") == "PASS" else "待优化"
        }
    }
    
    with open("docs/optimization/opt-006-performance-report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\n报告已保存到: docs/optimization/opt-006-performance-report.json")
    
    return report


if __name__ == "__main__":
    print("=" * 60)
    print("OPT-006 优化后性能基准测试")
    print("=" * 60)
    
    results = {}
    
    try:
        results["basic"] = test_basic_performance()
    except Exception as e:
        print(f"基本性能测试失败: {e}")
        results["basic"] = {"status": "ERROR", "error": str(e)}
    
    try:
        results["thread_pool"] = test_thread_pool_performance()
    except Exception as e:
        print(f"线程池性能测试失败: {e}")
        results["thread_pool"] = {"status": "ERROR", "error": str(e)}
    
    try:
        results["orchestrator"] = test_orchestrator_performance()
    except Exception as e:
        print(f"编排器性能测试失败: {e}")
        results["orchestrator"] = {"status": "ERROR", "error": str(e)}
    
    report = generate_report(results)
    
    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)
