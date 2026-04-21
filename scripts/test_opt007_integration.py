"""
OPT-007 分布式缓存集成测试
测试与现有系统的集成
"""
import pytest
import time
import json
import sys
import os
import threading
from unittest.mock import Mock, patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.prome.llm.distributed_cache import (
    CacheNode,
    DistributedCache,
    DistributedLLMCacheManager
)
from src.prome.llm.cache import LLMCacheManager, HybridCache


class TestCacheIntegration:
    """缓存集成测试"""
    
    def test_distributed_cache_with_l1_only(self):
        cache = DistributedCache()
        
        cache.set("test_key", "test_value")
        assert cache.get("test_key") == "test_value"
        
        stats = cache.get_stats()
        assert "l1" in stats
        assert stats["l1"]["size"] == 1
    
    def test_distributed_cache_compatibility_with_hybrid(self):
        distributed = DistributedCache()
        hybrid = HybridCache()
        
        test_data = {
            "prompt": "test prompt",
            "model": "gpt-4",
            "response": "test response"
        }
        
        distributed.set("key1", test_data)
        hybrid.set("key1", test_data)
        
        assert distributed.get("key1") == hybrid.get("key1")
    
    def test_manager_compatibility(self):
        distributed_manager = DistributedLLMCacheManager()
        hybrid_manager = LLMCacheManager()
        
        prompt = "What is AI?"
        model = "gpt-4"
        response = "AI stands for Artificial Intelligence."
        
        distributed_manager.cache_response(prompt, model, response)
        hybrid_manager.cache_response(prompt, model, response)
        
        dist_result = distributed_manager.get_cached_response(prompt, model)
        hybrid_result = hybrid_manager.get_cached_response(prompt, model)
        
        assert dist_result == hybrid_result == response
    
    def test_embedding_cache_integration(self):
        manager = DistributedLLMCacheManager()
        
        text = "This is a test sentence"
        embedding = [0.1, 0.2, 0.3, 0.4, 0.5]
        
        manager.cache_embedding(text, embedding)
        result = manager.get_cached_embedding(text)
        
        assert result == embedding
    
    def test_cache_with_different_models(self):
        manager = DistributedLLMCacheManager()
        
        prompt = "Hello"
        models = ["gpt-4", "gpt-3.5-turbo", "glm-4"]
        
        for model in models:
            response = f"Response from {model}"
            manager.cache_response(prompt, model, response)
        
        for model in models:
            result = manager.get_cached_response(prompt, model)
            assert result == f"Response from {model}"
    
    def test_cache_with_kwargs(self):
        manager = DistributedLLMCacheManager()
        
        prompt = "Test prompt"
        model = "gpt-4"
        response = "Test response"
        kwargs = {"temperature": 0.7, "max_tokens": 100}
        
        manager.cache_response(prompt, model, response, **kwargs)
        result = manager.get_cached_response(prompt, model, **kwargs)
        
        assert result == response
    
    def test_cache_clear_integration(self):
        manager = DistributedLLMCacheManager()
        
        for i in range(10):
            manager.cache_response(f"prompt_{i}", "gpt-4", f"response_{i}")
        
        stats = manager.get_stats()
        assert stats["l1"]["size"] == 10
        
        manager.clear()
        
        stats = manager.get_stats()
        assert stats["l1"]["size"] == 0


class TestConcurrentAccess:
    """并发访问测试"""
    
    def test_concurrent_reads(self):
        cache = DistributedCache()
        cache.set("key", "value")
        
        results = []
        errors = []
        
        def read_cache():
            try:
                for _ in range(100):
                    result = cache.get("key")
                    results.append(result)
            except Exception as e:
                errors.append(e)
        
        threads = [threading.Thread(target=read_cache) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        assert len(errors) == 0
        assert all(r == "value" for r in results)
    
    def test_concurrent_writes(self):
        cache = DistributedCache()
        errors = []
        
        def write_cache(i):
            try:
                for j in range(100):
                    cache.set(f"key_{i}_{j}", f"value_{i}_{j}")
            except Exception as e:
                errors.append(e)
        
        threads = [threading.Thread(target=write_cache, args=(i,)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        assert len(errors) == 0
        
        stats = cache.get_stats()
        assert stats["l1"]["size"] == 1000
    
    def test_concurrent_read_write(self):
        cache = DistributedCache()
        errors = []
        
        def read_cache():
            try:
                for _ in range(100):
                    cache.get("key")
            except Exception as e:
                errors.append(e)
        
        def write_cache():
            try:
                for i in range(100):
                    cache.set("key", f"value_{i}")
            except Exception as e:
                errors.append(e)
        
        threads = []
        threads.extend([threading.Thread(target=read_cache) for _ in range(5)])
        threads.extend([threading.Thread(target=write_cache) for _ in range(5)])
        
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        assert len(errors) == 0


class TestCachePerformance:
    """缓存性能测试"""
    
    def test_l1_cache_performance(self):
        cache = DistributedCache()
        
        start = time.time()
        for i in range(10000):
            cache.set(f"key_{i}", f"value_{i}")
        set_time = time.time() - start
        
        start = time.time()
        for i in range(10000):
            cache.get(f"key_{i}")
        get_time = time.time() - start
        
        print(f"\nL1缓存性能:")
        print(f"  设置10000个键: {set_time:.4f}秒 ({10000/set_time:.0f} ops/s)")
        print(f"  获取10000个键: {get_time:.4f}秒 ({10000/get_time:.0f} ops/s)")
        
        assert set_time < 5.0
        assert get_time < 2.0
    
    def test_cache_hit_rate(self):
        manager = DistributedLLMCacheManager()
        
        for i in range(100):
            manager.cache_response(f"prompt_{i}", "gpt-4", f"response_{i}")
        
        hits = 0
        misses = 0
        
        for i in range(200):
            if i < 100:
                result = manager.get_cached_response(f"prompt_{i}", "gpt-4")
                if result:
                    hits += 1
                else:
                    misses += 1
            else:
                result = manager.get_cached_response(f"prompt_{i}", "gpt-4")
                if result:
                    hits += 1
                else:
                    misses += 1
        
        hit_rate = hits / (hits + misses)
        print(f"\n缓存命中率: {hit_rate:.2%}")
        
        assert hit_rate >= 0.5


class TestCacheEviction:
    """缓存淘汰测试"""
    
    def test_lru_eviction(self):
        cache = DistributedCache(l1_size=100)
        
        for i in range(150):
            cache.set(f"key_{i}", f"value_{i}")
        
        stats = cache.get_stats()
        assert stats["l1"]["size"] == 100
        
        for i in range(50):
            assert cache.get(f"key_{i}") is None
        
        for i in range(50, 150):
            assert cache.get(f"key_{i}") is not None
    
    def test_ttl_eviction(self):
        cache = DistributedCache(l1_ttl=1)
        
        cache.set("key1", "value1", ttl=1)
        cache.set("key2", "value2", ttl=2)
        
        assert cache.get("key1") == "value1"
        assert cache.get("key2") == "value2"
        
        time.sleep(1.1)
        
        assert cache.get("key1") is None
        assert cache.get("key2") == "value2"


class TestErrorHandling:
    """错误处理测试"""
    
    def test_invalid_key(self):
        cache = DistributedCache()
        
        result = cache.get("")
        assert result is None
        
        result = cache.get(None)
        assert result is None
    
    def test_large_value(self):
        cache = DistributedCache()
        
        large_value = "x" * 1000000
        cache.set("large_key", large_value)
        
        result = cache.get("large_key")
        assert result == large_value
    
    def test_special_characters(self):
        cache = DistributedCache()
        
        special_keys = [
            "key:with:colons",
            "key with spaces",
            "key\nwith\nnewlines",
            "key\twith\ttabs",
            "key中文测试",
            "key🎉emoji"
        ]
        
        for key in special_keys:
            cache.set(key, f"value_for_{key}")
            result = cache.get(key)
            assert result == f"value_for_{key}"


def run_tests():
    """运行所有集成测试"""
    pytest.main([__file__, "-v", "-s"])


if __name__ == "__main__":
    run_tests()
