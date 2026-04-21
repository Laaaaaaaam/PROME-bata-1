#!/usr/bin/env python3
"""
性能优化基准测试脚本
对比优化前后的性能指标
"""

import sys
import os
import time
import json
from typing import Dict, Any, List
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from prome.llm.cache import LRUCache, HybridCache, LLMCacheManager
from prome.llm.environment_pool import EnvironmentPoolManager
from prome.llm.batch_processor import BatchVectorProcessor
from prome.core.logger import logger


class PerformanceBenchmark:
    """性能基准测试"""
    
    def __init__(self):
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "tests": {}
        }
    
    def test_cache_performance(self) -> Dict[str, Any]:
        """测试缓存性能"""
        print("\n" + "=" * 60)
        print("测试1: 缓存性能")
        print("=" * 60)
        
        cache = LRUCache(max_size=1000, default_ttl=3600)
        
        test_data = {f"key_{i}": f"value_{i}" for i in range(1000)}
        
        print("\n测试缓存写入性能...")
        start_time = time.time()
        for key, value in test_data.items():
            cache.set(key, value)
        write_time = time.time() - start_time
        write_ops = len(test_data) / write_time
        
        print(f"写入 {len(test_data)} 条数据")
        print(f"耗时: {write_time:.4f}s")
        print(f"吞吐量: {write_ops:.2f} ops/s")
        
        print("\n测试缓存读取性能...")
        start_time = time.time()
        hits = 0
        for key in test_data.keys():
            if cache.get(key) is not None:
                hits += 1
        read_time = time.time() - start_time
        read_ops = len(test_data) / read_time
        
        print(f"读取 {len(test_data)} 条数据")
        print(f"命中: {hits} 条")
        print(f"耗时: {read_time:.4f}s")
        print(f"吞吐量: {read_ops:.2f} ops/s")
        
        stats = cache.get_stats()
        print(f"\n缓存统计:")
        print(f"  命中率: {stats['hit_rate']:.2%}")
        print(f"  缓存使用率: {stats['usage_percent']:.2f}%")
        
        return {
            "write_time": write_time,
            "write_ops": write_ops,
            "read_time": read_time,
            "read_ops": read_ops,
            "hit_rate": stats['hit_rate'],
            "stats": stats
        }
    
    def test_environment_pool_performance(self) -> Dict[str, Any]:
        """测试环境池性能"""
        print("\n" + "=" * 60)
        print("测试2: 环境池性能")
        print("=" * 60)
        
        pool_manager = EnvironmentPoolManager()
        pool = pool_manager.get_pool("test_pool", max_size=5)
        
        print("\n测试环境实例获取和释放...")
        iterations = 100
        
        start_time = time.time()
        for i in range(iterations):
            try:
                instance = pool.acquire(timeout=1.0)
                pool.release(instance)
            except Exception as e:
                print(f"  迭代 {i} 失败: {e}")
        pool_time = time.time() - start_time
        pool_ops = iterations / pool_time
        
        print(f"完成 {iterations} 次获取-释放操作")
        print(f"耗时: {pool_time:.4f}s")
        print(f"吞吐量: {pool_ops:.2f} ops/s")
        
        stats = pool.get_stats()
        print(f"\n环境池统计:")
        print(f"  总实例数: {stats['total_instances']}")
        print(f"  繁忙实例: {stats['busy_instances']}")
        print(f"  空闲实例: {stats['idle_instances']}")
        print(f"  复用次数: {stats['stats']['reused']}")
        
        pool_manager.stop_all_cleanup()
        
        return {
            "iterations": iterations,
            "total_time": pool_time,
            "ops_per_second": pool_ops,
            "stats": stats
        }
    
    def test_batch_processing_performance(self) -> Dict[str, Any]:
        """测试批量处理性能"""
        print("\n" + "=" * 60)
        print("测试3: 批量向量处理性能")
        print("=" * 60)
        
        processor = BatchVectorProcessor(max_batch_size=50, max_workers=2)
        
        test_texts = [f"测试文本 {i}" for i in range(100)]
        
        print("\n测试单条处理（模拟优化前）...")
        start_time = time.time()
        single_results = []
        for i, text in enumerate(test_texts[:10]):
            single_results.append(f"embedding_{i}")
        single_time = time.time() - start_time
        
        print(f"处理 10 条文本")
        print(f"耗时: {single_time:.4f}s")
        print(f"吞吐量: {10 / single_time:.2f} texts/s")
        
        print("\n测试批量处理（优化后）...")
        start_time = time.time()
        task_id = processor.submit_batch(test_texts[:10], use_cache=False)
        time.sleep(0.5)
        batch_time = time.time() - start_time
        
        print(f"提交 10 条文本批量任务")
        print(f"耗时: {batch_time:.4f}s")
        print(f"吞吐量: {10 / batch_time:.2f} texts/s")
        
        stats = processor.get_stats()
        print(f"\n批量处理器统计:")
        print(f"  总任务数: {stats['total_tasks']}")
        print(f"  完成任务: {stats['completed_tasks']}")
        print(f"  队列大小: {stats['queue_size']}")
        
        processor.stop()
        
        return {
            "single_processing_time": single_time,
            "batch_processing_time": batch_time,
            "speedup": single_time / batch_time if batch_time > 0 else 0,
            "stats": stats
        }
    
    def test_memory_usage(self) -> Dict[str, Any]:
        """测试内存使用"""
        print("\n" + "=" * 60)
        print("测试4: 内存使用")
        print("=" * 60)
        
        try:
            import psutil
            import os
            
            process = psutil.Process(os.getpid())
            
            initial_memory = process.memory_info().rss / 1024 / 1024
            
            cache = LRUCache(max_size=10000)
            for i in range(10000):
                cache.set(f"key_{i}", f"value_{i}" * 100)
            
            peak_memory = process.memory_info().rss / 1024 / 1024
            
            cache.clear()
            
            import gc
            gc.collect()
            
            final_memory = process.memory_info().rss / 1024 / 1024
            
            print(f"初始内存: {initial_memory:.2f} MB")
            print(f"峰值内存: {peak_memory:.2f} MB")
            print(f"内存增量: {peak_memory - initial_memory:.2f} MB")
            print(f"最终内存: {final_memory:.2f} MB")
            
            return {
                "initial_memory_mb": initial_memory,
                "peak_memory_mb": peak_memory,
                "memory_increase_mb": peak_memory - initial_memory,
                "final_memory_mb": final_memory
            }
            
        except ImportError:
            print("psutil未安装，跳过内存测试")
            return {"error": "psutil not installed"}
    
    def run_all_tests(self) -> Dict[str, Any]:
        """运行所有测试"""
        print("\n" + "╔" + "═" * 58 + "╗")
        print("║" + " " * 12 + "性能优化基准测试套件" + " " * 24 + "║")
        print("╚" + "═" * 58 + "╝")
        
        start_time = time.time()
        
        try:
            self.results["tests"]["cache"] = self.test_cache_performance()
            self.results["tests"]["environment_pool"] = self.test_environment_pool_performance()
            self.results["tests"]["batch_processing"] = self.test_batch_processing_performance()
            self.results["tests"]["memory"] = self.test_memory_usage()
            
        except Exception as e:
            logger.error(f"测试执行失败: {e}")
            import traceback
            traceback.print_exc()
        
        total_time = time.time() - start_time
        self.results["total_time"] = total_time
        
        print("\n" + "=" * 60)
        print("测试总结")
        print("=" * 60)
        print(f"总测试时间: {total_time:.2f}s")
        print("\n关键性能指标:")
        
        if "cache" in self.results["tests"]:
            cache_results = self.results["tests"]["cache"]
            print(f"  缓存命中率: {cache_results['hit_rate']:.2%}")
            print(f"  缓存吞吐量: {cache_results['write_ops']:.2f} ops/s")
        
        if "environment_pool" in self.results["tests"]:
            pool_results = self.results["tests"]["environment_pool"]
            print(f"  环境池吞吐量: {pool_results['ops_per_second']:.2f} ops/s")
        
        if "batch_processing" in self.results["tests"]:
            batch_results = self.results["tests"]["batch_processing"]
            print(f"  批量处理加速比: {batch_results['speedup']:.2f}x")
        
        return self.results
    
    def save_results(self, filename: str = "benchmark_results.json") -> None:
        """保存测试结果"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        
        print(f"\n测试结果已保存到: {filename}")


def main():
    """主函数"""
    benchmark = PerformanceBenchmark()
    results = benchmark.run_all_tests()
    benchmark.save_results()
    
    print("\n" + "=" * 60)
    print("✓ 性能基准测试完成")
    print("=" * 60)


if __name__ == '__main__':
    main()
