"""
OPT-007 分布式缓存单元测试
测试缓存分片、同步和故障转移功能
"""
import pytest
import time
import threading
from unittest.mock import Mock, patch, MagicMock
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.prome.llm.distributed_cache import (
    CacheNode,
    CacheNodeType,
    CacheStatus,
    ShardingConfig,
    ConsistentHash,
    ShardManager,
    RedisClusterClient,
    CacheSynchronizer,
    FailoverManager,
    DistributedCache,
    DistributedLLMCacheManager
)


class TestConsistentHash:
    """一致性哈希测试"""
    
    def test_add_node(self):
        ch = ConsistentHash(virtual_nodes=100)
        ch.add_node("node1:6379")
        assert "node1:6379" in ch.nodes
        assert len(ch.ring) == 100
    
    def test_remove_node(self):
        ch = ConsistentHash(virtual_nodes=100)
        ch.add_node("node1:6379")
        ch.add_node("node2:6379")
        ch.remove_node("node1:6379")
        assert "node1:6379" not in ch.nodes
        assert len(ch.ring) == 100
    
    def test_get_node(self):
        ch = ConsistentHash(virtual_nodes=100)
        ch.add_node("node1:6379")
        ch.add_node("node2:6379")
        
        node = ch.get_node("test_key")
        assert node is not None
        assert node in ["node1:6379", "node2:6379"]
    
    def test_get_nodes(self):
        ch = ConsistentHash(virtual_nodes=100)
        ch.add_node("node1:6379")
        ch.add_node("node2:6379")
        ch.add_node("node3:6379")
        
        nodes = ch.get_nodes("test_key", count=2)
        assert len(nodes) <= 2
        assert len(set(nodes)) == len(nodes)
    
    def test_consistent_distribution(self):
        ch = ConsistentHash(virtual_nodes=150)
        ch.add_node("node1:6379")
        ch.add_node("node2:6379")
        
        node1 = ch.get_node("key1")
        node2 = ch.get_node("key1")
        assert node1 == node2


class TestShardManager:
    """分片管理器测试"""
    
    def test_add_node(self):
        sm = ShardManager()
        node = CacheNode(host="localhost", port=6379)
        sm.add_node(node)
        
        assert len(sm.nodes) == 1
        assert "localhost:6379" in sm.nodes
    
    def test_remove_node(self):
        sm = ShardManager()
        node = CacheNode(host="localhost", port=6379)
        sm.add_node(node)
        sm.remove_node("localhost:6379")
        
        assert len(sm.nodes) == 0
    
    def test_get_node_for_key(self):
        sm = ShardManager()
        node1 = CacheNode(host="localhost", port=6379)
        node2 = CacheNode(host="localhost", port=6380)
        sm.add_node(node1)
        sm.add_node(node2)
        
        result = sm.get_node_for_key("test_key")
        assert result is not None
        assert result.host in ["localhost", "localhost"]
    
    def test_get_nodes_for_key(self):
        sm = ShardManager()
        node1 = CacheNode(host="localhost", port=6379)
        node2 = CacheNode(host="localhost", port=6380)
        sm.add_node(node1)
        sm.add_node(node2)
        
        results = sm.get_nodes_for_key("test_key", count=2)
        assert len(results) <= 2
    
    def test_get_slot(self):
        sm = ShardManager()
        slot = sm.get_slot("test_key")
        assert 0 <= slot < 16384
    
    def test_get_healthy_nodes(self):
        sm = ShardManager()
        node1 = CacheNode(host="localhost", port=6379, is_healthy=True)
        node2 = CacheNode(host="localhost", port=6380, is_healthy=False)
        sm.add_node(node1)
        sm.add_node(node2)
        
        healthy = sm.get_healthy_nodes()
        assert len(healthy) == 1
        assert healthy[0].port == 6379


class TestDistributedCache:
    """分布式缓存测试"""
    
    def test_l1_cache_operations(self):
        cache = DistributedCache()
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        cache.delete("key1")
        assert cache.get("key1") is None
    
    def test_l1_cache_ttl(self):
        cache = DistributedCache(l1_ttl=1)
        
        cache.set("key1", "value1", ttl=1)
        assert cache.get("key1") == "value1"
        
        time.sleep(1.1)
        assert cache.get("key1") is None
    
    def test_l1_cache_stats(self):
        cache = DistributedCache()
        
        cache.set("key1", "value1")
        cache.get("key1")
        cache.get("key2")
        
        stats = cache.get_stats()
        assert "l1" in stats
        assert stats["l1"]["hits"] == 1
        assert stats["l1"]["misses"] == 1
    
    def test_clear_cache(self):
        cache = DistributedCache()
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.clear()
        
        assert cache.get("key1") is None
        assert cache.get("key2") is None
    
    def test_with_redis_cluster(self):
        try:
            import redis
            mock_client = MagicMock()
            mock_client.ping.return_value = True
            mock_client.get.return_value = '"value1"'
            
            with patch('redis.Redis', return_value=mock_client):
                nodes = [CacheNode(host="localhost", port=6379)]
                cache = DistributedCache(nodes=nodes)
                
                cache.set("key1", "value1")
                
                assert cache.get("key1") == "value1"
        except ImportError:
            pytest.skip("Redis library not installed")


class TestDistributedLLMCacheManager:
    """分布式LLM缓存管理器测试"""
    
    def test_cache_response(self):
        manager = DistributedLLMCacheManager()
        
        manager.cache_response("test prompt", "gpt-4", "test response")
        result = manager.get_cached_response("test prompt", "gpt-4")
        
        assert result == "test response"
    
    def test_cache_embedding(self):
        manager = DistributedLLMCacheManager()
        
        embedding = [0.1, 0.2, 0.3]
        manager.cache_embedding("test text", embedding)
        result = manager.get_cached_embedding("test text")
        
        assert result == embedding
    
    def test_cache_with_ttl(self):
        manager = DistributedLLMCacheManager()
        
        manager.cache_response("test prompt", "gpt-4", "test response", ttl=1)
        assert manager.get_cached_response("test prompt", "gpt-4") == "test response"
        
        time.sleep(1.1)
        assert manager.get_cached_response("test prompt", "gpt-4") is None
    
    def test_get_stats(self):
        manager = DistributedLLMCacheManager()
        
        manager.cache_response("test prompt", "gpt-4", "test response")
        stats = manager.get_stats()
        
        assert "l1" in stats
        assert stats["l1"]["size"] == 1
    
    def test_clear(self):
        manager = DistributedLLMCacheManager()
        
        manager.cache_response("test prompt", "gpt-4", "test response")
        manager.clear()
        
        assert manager.get_cached_response("test prompt", "gpt-4") is None


class TestCacheNode:
    """缓存节点测试"""
    
    def test_node_creation(self):
        node = CacheNode(
            host="localhost",
            port=6379,
            password="secret",
            node_type=CacheNodeType.MASTER
        )
        
        assert node.host == "localhost"
        assert node.port == 6379
        assert node.password == "secret"
        assert node.node_type == CacheNodeType.MASTER
        assert node.is_healthy == True
    
    def test_node_to_dict(self):
        node = CacheNode(host="localhost", port=6379)
        result = node.to_dict()
        
        assert result["host"] == "localhost"
        assert result["port"] == 6379
        assert result["node_type"] == "master"


class TestShardingConfig:
    """分片配置测试"""
    
    def test_default_config(self):
        config = ShardingConfig()
        
        assert config.total_slots == 16384
        assert config.replication_factor == 2
        assert config.hash_algorithm == "crc16"
        assert config.consistent_hashing == True
    
    def test_custom_config(self):
        config = ShardingConfig(
            total_slots=4096,
            replication_factor=3,
            hash_algorithm="md5"
        )
        
        assert config.total_slots == 4096
        assert config.replication_factor == 3
        assert config.hash_algorithm == "md5"


class TestCacheSynchronizer:
    """缓存同步器测试"""
    
    @patch('src.prome.llm.distributed_cache.RedisClusterClient')
    def test_sync_to_replicas(self, mock_cluster):
        mock_instance = MagicMock()
        mock_cluster.return_value = mock_instance
        
        synchronizer = CacheSynchronizer(mock_instance)
        synchronizer.sync_to_replicas("key1", "value1", ttl=3600)
        
        assert len(synchronizer.sync_queue) == 1
        assert synchronizer.sync_queue[0]["key"] == "key1"
        
        synchronizer.stop()


class TestFailoverManager:
    """故障转移管理器测试"""
    
    @patch('src.prome.llm.distributed_cache.RedisClusterClient')
    def test_health_check(self, mock_cluster):
        mock_instance = MagicMock()
        mock_instance.nodes = {"localhost:6379": CacheNode(host="localhost", port=6379)}
        mock_instance.clients = {}
        mock_cluster.return_value = mock_instance
        
        failover = FailoverManager(mock_instance)
        failover._check_all_nodes()
        
        failover.stop()


def run_tests():
    """运行所有测试"""
    pytest.main([__file__, "-v", "-s"])


if __name__ == "__main__":
    run_tests()
