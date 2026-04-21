"""
Tests for Proxy Manager
Tests failover, caching, and health checking
"""
import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch

from prome_claw.downloader import (
    ProxyManagerImpl,
    ProxyConfig,
    ProviderProfile,
    ProviderType,
    AuthMethod,
    TwoLevelCache,
    L1LRUCache,
    HealthChecker
)


class TestL1LRUCache:
    """Tests for L1 LRU Cache"""
    
    def test_cache_set_and_get(self):
        """Test basic set and get operations"""
        cache = L1LRUCache(max_size=10, default_ttl=60)
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        cache.set("key2", {"data": "complex"})
        assert cache.get("key2") == {"data": "complex"}
    
    def test_cache_miss(self):
        """Test cache miss"""
        cache = L1LRUCache(max_size=10, default_ttl=60)
        
        result = cache.get("nonexistent")
        assert result is None
        
        stats = cache.get_stats()
        assert stats["misses"] == 1
    
    def test_cache_eviction(self):
        """Test LRU eviction"""
        cache = L1LRUCache(max_size=3, default_ttl=60)
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.set("key3", "value3")
        cache.set("key4", "value4")
        
        assert cache.get("key1") is None
        assert cache.get("key2") == "value2"
        assert cache.get("key3") == "value3"
        assert cache.get("key4") == "value4"
        
        stats = cache.get_stats()
        assert stats["evictions"] == 1
    
    def test_cache_ttl_expiration(self):
        """Test TTL expiration"""
        cache = L1LRUCache(max_size=10, default_ttl=1)
        
        cache.set("key1", "value1", ttl=1)
        
        import time
        time.sleep(1.5)
        
        result = cache.get("key1")
        assert result is None
    
    def test_cache_stats(self):
        """Test cache statistics"""
        cache = L1LRUCache(max_size=10, default_ttl=60)
        
        cache.set("key1", "value1")
        cache.get("key1")
        cache.get("key1")
        cache.get("nonexistent")
        
        stats = cache.get_stats()
        assert stats["hits"] == 2
        assert stats["misses"] == 1
        assert stats["hit_rate"] == 2/3
        assert stats["size"] == 1
    
    def test_cache_performance(self):
        """Test cache performance (should be > 50000 ops/s)"""
        cache = L1LRUCache(max_size=1000, default_ttl=60)
        
        import time
        start = time.perf_counter()
        
        for i in range(10000):
            cache.set(f"key{i}", f"value{i}")
            cache.get(f"key{i}")
        
        elapsed = time.perf_counter() - start
        ops_per_second = 20000 / elapsed
        
        print(f"\nCache performance: {ops_per_second:.0f} ops/s")
        assert ops_per_second > 50000, f"Cache too slow: {ops_per_second:.0f} ops/s"


class TestTwoLevelCache:
    """Tests for Two-Level Cache"""
    
    def test_l1_cache_hit(self):
        """Test L1 cache hit"""
        cache = TwoLevelCache(l1_size=10, l1_ttl=60)
        
        cache.set("key1", "value1")
        result = cache.get("key1")
        
        assert result == "value1"
        
        stats = cache.get_stats()
        assert stats["overall"]["l1_hits"] == 1
    
    def test_cache_miss(self):
        """Test cache miss"""
        cache = TwoLevelCache(l1_size=10, l1_ttl=60)
        
        result = cache.get("nonexistent")
        assert result is None
        
        stats = cache.get_stats()
        assert stats["overall"]["misses"] == 1
    
    def test_cache_delete(self):
        """Test cache deletion"""
        cache = TwoLevelCache(l1_size=10, l1_ttl=60)
        
        cache.set("key1", "value1")
        cache.delete("key1")
        
        result = cache.get("key1")
        assert result is None
    
    def test_cache_clear(self):
        """Test cache clear"""
        cache = TwoLevelCache(l1_size=10, l1_ttl=60)
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.clear()
        
        assert cache.get("key1") is None
        assert cache.get("key2") is None
    
    @pytest.mark.asyncio
    async def test_async_operations(self):
        """Test async cache operations"""
        cache = TwoLevelCache(l1_size=10, l1_ttl=60)
        
        await cache.set_async("key1", "value1")
        result = await cache.get_async("key1")
        
        assert result == "value1"
        
        await cache.delete_async("key1")
        result = await cache.get_async("key1")
        
        assert result is None


class TestHealthChecker:
    """Tests for Health Checker"""
    
    @pytest.mark.asyncio
    async def test_health_check_success(self):
        """Test successful health check"""
        checker = HealthChecker(check_interval_seconds=30)
        
        async def check_func():
            return True
        
        result = await checker.check_provider("zhipu", "glm-4", check_func)
        
        assert result.is_healthy
        assert result.provider == "zhipu"
        assert result.model == "glm-4"
    
    @pytest.mark.asyncio
    async def test_health_check_failure(self):
        """Test failed health check"""
        checker = HealthChecker(check_interval_seconds=30)
        
        async def check_func():
            raise Exception("Connection failed")
        
        result = await checker.check_provider("zhipu", "glm-4", check_func)
        
        assert not result.is_healthy
        assert "Connection failed" in result.error_message
    
    @pytest.mark.asyncio
    async def test_health_check_timeout(self):
        """Test health check timeout"""
        checker = HealthChecker(check_interval_seconds=30)
        
        async def check_func():
            await asyncio.sleep(10)
        
        result = await checker.check_provider("zhipu", "glm-4", check_func)
        
        assert not result.is_healthy
        assert "timeout" in result.error_message.lower()
    
    def test_mark_unhealthy(self):
        """Test marking provider as unhealthy"""
        checker = HealthChecker(check_interval_seconds=30)
        
        checker.mark_unhealthy("zhipu", "glm-4", "Manual mark")
        
        assert not checker.is_healthy("zhipu", "glm-4")
        
        result = checker.get_health_status("zhipu", "glm-4")
        assert result.error_message == "Manual mark"
    
    def test_mark_healthy(self):
        """Test marking provider as healthy"""
        checker = HealthChecker(check_interval_seconds=30)
        
        checker.mark_unhealthy("zhipu", "glm-4", "Error")
        checker.mark_healthy("zhipu", "glm-4")
        
        assert checker.is_healthy("zhipu", "glm-4")


class TestProxyManager:
    """Tests for Proxy Manager"""
    
    def _create_test_config(self):
        """Create test configuration"""
        profiles = [
            ProviderProfile(
                provider=ProviderType.ZHIPU,
                model="glm-4-flash",
                auth_method=AuthMethod.API_KEY,
                api_key="test-key-1",
                priority=0,
                max_tokens=2000,
                temperature=0.7,
                is_healthy=True
            ),
            ProviderProfile(
                provider=ProviderType.ZHIPU,
                model="glm-4.7-flash",
                auth_method=AuthMethod.API_KEY,
                api_key="test-key-2",
                priority=1,
                max_tokens=2000,
                temperature=0.7,
                is_healthy=True
            )
        ]
        
        return ProxyConfig(
            profiles=profiles,
            failover_enabled=True,
            rotation_enabled=False,
            health_check_interval_seconds=30.0,
            cache_enabled=True,
            cache_l1_maxsize=1000,
            cache_l1_ttl_seconds=1800,
            cache_l2_backend="redis",
            cache_l2_ttl_seconds=3600
        )
    
    @pytest.mark.asyncio
    async def test_initialize(self):
        """Test proxy manager initialization"""
        config = self._create_test_config()
        manager = ProxyManagerImpl()
        
        await manager.initialize(config)
        
        assert manager._initialized
        assert len(manager.profiles) == 2
        assert manager.cache is not None
        assert manager.health_checker is not None
    
    @pytest.mark.asyncio
    async def test_get_active_profile(self):
        """Test getting active profile"""
        config = self._create_test_config()
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        profile = manager.get_active_profile()
        
        assert profile.model == "glm-4-flash"
        assert profile.priority == 0
    
    @pytest.mark.asyncio
    async def test_failover(self):
        """Test failover mechanism"""
        config = self._create_test_config()
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        failed_profile = manager.profiles[0]
        new_profile = await manager.failover(failed_profile)
        
        assert new_profile.model == "glm-4.7-flash"
        assert not failed_profile.is_healthy
        assert manager.stats["failover_count"] == 1
    
    @pytest.mark.asyncio
    async def test_rotation(self):
        """Test profile rotation"""
        config = self._create_test_config()
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        profile1 = manager.get_active_profile()
        profile2 = await manager.rotate()
        
        assert profile1.model != profile2.model
    
    @pytest.mark.asyncio
    async def test_generate_with_cache(self):
        """Test generate with caching"""
        config = self._create_test_config()
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        with patch.object(manager, '_call_llm', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = "test response"
            
            result1 = await manager.generate("test prompt")
            result2 = await manager.generate("test prompt")
            
            assert result1 == "test response"
            assert result2 == "test response"
            assert mock_call.call_count == 1
            assert manager.stats["cache_hits"] == 1
    
    @pytest.mark.asyncio
    async def test_generate_batch(self):
        """Test batch generation"""
        config = self._create_test_config()
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        with patch.object(manager, '_call_llm', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = "response"
            
            prompts = ["prompt1", "prompt2", "prompt3"]
            results = await manager.generate_batch(prompts)
            
            assert len(results) == 3
            assert all(r == "response" for r in results)
    
    @pytest.mark.asyncio
    async def test_health_check(self):
        """Test health check"""
        config = self._create_test_config()
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        with patch.object(manager, '_test_provider', new_callable=AsyncMock) as mock_test:
            mock_test.return_value = True
            
            results = await manager.health_check()
            
            assert len(results) == 2
    
    @pytest.mark.asyncio
    async def test_get_stats(self):
        """Test getting statistics"""
        config = self._create_test_config()
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        stats = manager.get_stats()
        
        assert "total_calls" in stats
        assert "successful_calls" in stats
        assert "cache_hit_rate" in stats
        assert "profiles_count" in stats
        assert stats["profiles_count"] == 2
    
    @pytest.mark.asyncio
    async def test_failover_on_error(self):
        """Test automatic failover on error"""
        config = self._create_test_config()
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        call_count = [0]
        
        async def mock_call(profile, prompt, **kwargs):
            call_count[0] += 1
            if call_count[0] == 1:
                raise Exception("First provider failed")
            return "success"
        
        with patch.object(manager, '_call_llm', side_effect=mock_call):
            result = await manager.generate("test prompt")
            
            assert result == "success"
            assert manager.stats["failover_count"] == 1


class TestSemanticHash:
    """Tests for Semantic Hash"""
    
    def test_generate_hash(self):
        """Test hash generation"""
        from prome_claw.downloader.cache import SemanticHash
        
        hash1 = SemanticHash.generate("test prompt", "glm-4")
        hash2 = SemanticHash.generate("test prompt", "glm-4")
        hash3 = SemanticHash.generate("different prompt", "glm-4")
        
        assert hash1 == hash2
        assert hash1 != hash3
    
    def test_normalize_prompt(self):
        """Test prompt normalization"""
        from prome_claw.downloader.cache import SemanticHash
        
        hash1 = SemanticHash.generate("Test  Prompt", "glm-4")
        hash2 = SemanticHash.generate("test prompt", "glm-4")
        
        assert hash1 == hash2
    
    def test_similarity_key(self):
        """Test similarity key generation"""
        from prome_claw.downloader.cache import SemanticHash
        
        key1 = SemanticHash.generate_similarity_key("test prompt")
        key2 = SemanticHash.generate_similarity_key("test prompt")
        
        assert key1 == key2
        assert len(key1) == 16


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
