"""
OPT-007 分布式缓存性能基准测试
测试缓存系统的性能指标
"""
import time
import json
import sys
import os
import statistics
from typing import List, Dict, Any
import threading
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.prome.llm.distributed_cache import (
    CacheNode,
    DistributedCache,
    DistributedLLMCacheManager,
    ConsistentHash,
    ShardManager
)
from src.prome.llm.cache import HybridCache, LLMCacheManager


class PerformanceBenchmark:
    """性能基准测试"""
    
    def __init__(self):
        self.results = {}
    
    def run_all_benchmarks(self) -> Dict[str, Any]:
        print("=" * 60)
        print("OPT-007 分布式缓存性能基准测试")
        print("=" * 60)
        
        self.benchmark_l1_cache()
        self.benchmark_distributed_cache()
        self.benchmark_consistent_hash()
        self.benchmark_shard_manager()
        self.benchmark_concurrent_access()
        self.benchmark_comparison()
        
        self.generate_report()
        
        return self.results
    
    def benchmark_l1_cache(self):
        print("\n" + "-" * 40)
        print("L1 内存缓存性能测试")
        print("-" * 40)
        
        cache = DistributedCache()
        
        iterations = 10000
        
        set_times = []
        for _ in range(iterations):
            start = time.perf_counter()
            cache.set(f"key_{_}", f"value_{_}")
            set_times.append(time.perf_counter() - start)
        
        get_times = []
        for i in range(iterations):
            start = time.perf_counter()
            cache.get(f"key_{i}")
            get_times.append(time.perf_counter() - start)
        
        miss_times = []
        for _ in range(iterations):
            start = time.perf_counter()
            cache.get(f"nonexistent_key_{_}")
            miss_times.append(time.perf_counter() - start)
        
        self.results["l1_cache"] = {
            "set_avg_ms": statistics.mean(set_times) * 1000,
            "set_min_ms": min(set_times) * 1000,
            "set_max_ms": max(set_times) * 1000,
            "get_hit_avg_ms": statistics.mean(get_times) * 1000,
            "get_hit_min_ms": min(get_times) * 1000,
            "get_hit_max_ms": max(get_times) * 1000,
            "get_miss_avg_ms": statistics.mean(miss_times) * 1000,
            "ops_per_second": iterations / sum(set_times)
        }
        
        print(f"设置操作: 平均 {self.results['l1_cache']['set_avg_ms']:.4f}ms")
        print(f"获取命中: 平均 {self.results['l1_cache']['get_hit_avg_ms']:.4f}ms")
        print(f"获取未命中: 平均 {self.results['l1_cache']['get_miss_avg_ms']:.4f}ms")
        print(f"吞吐量: {self.results['l1_cache']['ops_per_second']:.0f} ops/s")
    
    def benchmark_distributed_cache(self):
        print("\n" + "-" * 40)
        print("分布式缓存管理器性能测试")
        print("-" * 40)
        
        manager = DistributedLLMCacheManager()
        
        iterations = 5000
        
        cache_times = []
        for i in range(iterations):
            start = time.perf_counter()
            manager.cache_response(f"prompt_{i}", "gpt-4", f"response_{i}")
            cache_times.append(time.perf_counter() - start)
        
        hit_times = []
        for i in range(iterations):
            start = time.perf_counter()
            manager.get_cached_response(f"prompt_{i}", "gpt-4")
            hit_times.append(time.perf_counter() - start)
        
        miss_times = []
        for _ in range(iterations):
            start = time.perf_counter()
            manager.get_cached_response(f"nonexistent_{_}", "gpt-4")
            miss_times.append(time.perf_counter() - start)
        
        self.results["distributed_cache"] = {
            "cache_avg_ms": statistics.mean(cache_times) * 1000,
            "get_hit_avg_ms": statistics.mean(hit_times) * 1000,
            "get_miss_avg_ms": statistics.mean(miss_times) * 1000,
            "ops_per_second": iterations / sum(cache_times)
        }
        
        print(f"缓存响应: 平均 {self.results['distributed_cache']['cache_avg_ms']:.4f}ms")
        print(f"获取命中: 平均 {self.results['distributed_cache']['get_hit_avg_ms']:.4f}ms")
        print(f"获取未命中: 平均 {self.results['distributed_cache']['get_miss_avg_ms']:.4f}ms")
        print(f"吞吐量: {self.results['distributed_cache']['ops_per_second']:.0f} ops/s")
    
    def benchmark_consistent_hash(self):
        print("\n" + "-" * 40)
        print("一致性哈希性能测试")
        print("-" * 40)
        
        ch = ConsistentHash(virtual_nodes=150)
        
        for i in range(10):
            ch.add_node(f"node{i}:6379")
        
        iterations = 10000
        
        hash_times = []
        for i in range(iterations):
            start = time.perf_counter()
            ch.get_node(f"key_{i}")
            hash_times.append(time.perf_counter() - start)
        
        multi_times = []
        for i in range(iterations):
            start = time.perf_counter()
            ch.get_nodes(f"key_{i}", count=3)
            multi_times.append(time.perf_counter() - start)
        
        self.results["consistent_hash"] = {
            "single_lookup_avg_us": statistics.mean(hash_times) * 1000000,
            "multi_lookup_avg_us": statistics.mean(multi_times) * 1000000,
            "lookups_per_second": iterations / sum(hash_times)
        }
        
        print(f"单节点查找: 平均 {self.results['consistent_hash']['single_lookup_avg_us']:.2f}μs")
        print(f"多节点查找: 平均 {self.results['consistent_hash']['multi_lookup_avg_us']:.2f}μs")
        print(f"查找吞吐量: {self.results['consistent_hash']['lookups_per_second']:.0f} ops/s")
    
    def benchmark_shard_manager(self):
        print("\n" + "-" * 40)
        print("分片管理器性能测试")
        print("-" * 40)
        
        sm = ShardManager()
        
        for i in range(10):
            sm.add_node(CacheNode(host="localhost", port=6379 + i))
        
        iterations = 10000
        
        lookup_times = []
        for i in range(iterations):
            start = time.perf_counter()
            sm.get_node_for_key(f"key_{i}")
            lookup_times.append(time.perf_counter() - start)
        
        slot_times = []
        for i in range(iterations):
            start = time.perf_counter()
            sm.get_slot(f"key_{i}")
            slot_times.append(time.perf_counter() - start)
        
        self.results["shard_manager"] = {
            "node_lookup_avg_us": statistics.mean(lookup_times) * 1000000,
            "slot_calc_avg_us": statistics.mean(slot_times) * 1000000,
            "lookups_per_second": iterations / sum(lookup_times)
        }
        
        print(f"节点查找: 平均 {self.results['shard_manager']['node_lookup_avg_us']:.2f}μs")
        print(f"槽位计算: 平均 {self.results['shard_manager']['slot_calc_avg_us']:.2f}μs")
        print(f"查找吞吐量: {self.results['shard_manager']['lookups_per_second']:.0f} ops/s")
    
    def benchmark_concurrent_access(self):
        print("\n" + "-" * 40)
        print("并发访问性能测试")
        print("-" * 40)
        
        cache = DistributedCache()
        
        for i in range(1000):
            cache.set(f"key_{i}", f"value_{i}")
        
        thread_counts = [1, 2, 4, 8, 16]
        iterations_per_thread = 1000
        
        self.results["concurrent"] = {}
        
        for thread_count in thread_counts:
            def worker():
                times = []
                for i in range(iterations_per_thread):
                    start = time.perf_counter()
                    cache.get(f"key_{i % 1000}")
                    times.append(time.perf_counter() - start)
                return times
            
            start = time.perf_counter()
            with ThreadPoolExecutor(max_workers=thread_count) as executor:
                futures = [executor.submit(worker) for _ in range(thread_count)]
                all_times = []
                for future in futures:
                    all_times.extend(future.result())
            
            total_time = time.perf_counter() - start
            total_ops = thread_count * iterations_per_thread
            
            self.results["concurrent"][f"threads_{thread_count}"] = {
                "total_time_s": total_time,
                "ops_per_second": total_ops / total_time,
                "avg_latency_ms": statistics.mean(all_times) * 1000
            }
            
            print(f"{thread_count}线程: {total_ops / total_time:.0f} ops/s, "
                  f"平均延迟 {statistics.mean(all_times) * 1000:.4f}ms")
    
    def benchmark_comparison(self):
        print("\n" + "-" * 40)
        print("与现有缓存系统对比测试")
        print("-" * 40)
        
        distributed = DistributedLLMCacheManager()
        hybrid = LLMCacheManager()
        
        iterations = 5000
        
        dist_times = []
        for i in range(iterations):
            start = time.perf_counter()
            distributed.cache_response(f"prompt_{i}", "gpt-4", f"response_{i}")
            dist_times.append(time.perf_counter() - start)
        
        hybrid_times = []
        for i in range(iterations):
            start = time.perf_counter()
            hybrid.cache_response(f"prompt_{i}", "gpt-4", f"response_{i}")
            hybrid_times.append(time.perf_counter() - start)
        
        dist_get_times = []
        for i in range(iterations):
            start = time.perf_counter()
            distributed.get_cached_response(f"prompt_{i}", "gpt-4")
            dist_get_times.append(time.perf_counter() - start)
        
        hybrid_get_times = []
        for i in range(iterations):
            start = time.perf_counter()
            hybrid.get_cached_response(f"prompt_{i}", "gpt-4")
            hybrid_get_times.append(time.perf_counter() - start)
        
        self.results["comparison"] = {
            "distributed_cache_avg_ms": statistics.mean(dist_times) * 1000,
            "hybrid_cache_avg_ms": statistics.mean(hybrid_times) * 1000,
            "distributed_get_avg_ms": statistics.mean(dist_get_times) * 1000,
            "hybrid_get_avg_ms": statistics.mean(hybrid_get_times) * 1000,
            "overhead_percent": ((statistics.mean(dist_times) - statistics.mean(hybrid_times)) 
                                / statistics.mean(hybrid_times) * 100)
        }
        
        print(f"分布式缓存设置: {self.results['comparison']['distributed_cache_avg_ms']:.4f}ms")
        print(f"混合缓存设置: {self.results['comparison']['hybrid_cache_avg_ms']:.4f}ms")
        print(f"分布式缓存获取: {self.results['comparison']['distributed_get_avg_ms']:.4f}ms")
        print(f"混合缓存获取: {self.results['comparison']['hybrid_get_avg_ms']:.4f}ms")
        print(f"性能差异: {self.results['comparison']['overhead_percent']:.2f}%")
    
    def generate_report(self):
        print("\n" + "=" * 60)
        print("性能基准测试报告")
        print("=" * 60)
        
        report = {
            "test_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "results": self.results,
            "summary": {
                "l1_cache_ops_per_second": self.results["l1_cache"]["ops_per_second"],
                "distributed_cache_ops_per_second": self.results["distributed_cache"]["ops_per_second"],
                "consistent_hash_ops_per_second": self.results["consistent_hash"]["lookups_per_second"],
                "shard_manager_ops_per_second": self.results["shard_manager"]["lookups_per_second"],
                "max_concurrent_ops": max(
                    v["ops_per_second"] for v in self.results["concurrent"].values()
                )
            }
        }
        
        report_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "docs", "optimization", "opt-007-benchmark-report.json"
        )
        
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        print(f"\n报告已保存到: {report_path}")
        
        print("\n关键性能指标:")
        print(f"  L1缓存吞吐量: {report['summary']['l1_cache_ops_per_second']:.0f} ops/s")
        print(f"  分布式缓存吞吐量: {report['summary']['distributed_cache_ops_per_second']:.0f} ops/s")
        print(f"  一致性哈希吞吐量: {report['summary']['consistent_hash_ops_per_second']:.0f} ops/s")
        print(f"  分片管理器吞吐量: {report['summary']['shard_manager_ops_per_second']:.0f} ops/s")
        print(f"  最大并发吞吐量: {report['summary']['max_concurrent_ops']:.0f} ops/s")


def main():
    benchmark = PerformanceBenchmark()
    benchmark.run_all_benchmarks()


if __name__ == "__main__":
    main()
