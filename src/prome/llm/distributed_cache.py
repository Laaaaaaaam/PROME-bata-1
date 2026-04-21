"""
分布式缓存系统
支持Redis Cluster、缓存分片、同步和故障转移
"""
import hashlib
import json
import time
import threading
import logging
from typing import Optional, Dict, Any, List, Set, Callable
from collections import OrderedDict
from threading import Lock, RLock
from dataclasses import dataclass, field
from enum import Enum
import random

from .cache import LRUCache

logger = logging.getLogger(__name__)


class CacheNodeType(Enum):
    """缓存节点类型"""
    MASTER = "master"
    SLAVE = "slave"


class CacheStatus(Enum):
    """缓存状态"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclass
class CacheNode:
    """缓存节点配置"""
    host: str
    port: int
    password: Optional[str] = None
    node_type: CacheNodeType = CacheNodeType.MASTER
    slot_start: int = 0
    slot_end: int = 16383
    weight: int = 1
    is_healthy: bool = True
    last_check: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "host": self.host,
            "port": self.port,
            "node_type": self.node_type.value,
            "slot_start": self.slot_start,
            "slot_end": self.slot_end,
            "weight": self.weight,
            "is_healthy": self.is_healthy
        }


@dataclass
class ShardingConfig:
    """分片配置"""
    total_slots: int = 16384
    replication_factor: int = 2
    hash_algorithm: str = "crc16"
    consistent_hashing: bool = True


class ConsistentHash:
    """一致性哈希实现"""
    
    def __init__(self, virtual_nodes: int = 150):
        self.virtual_nodes = virtual_nodes
        self.ring: Dict[int, str] = {}
        self.sorted_keys: List[int] = []
        self.nodes: Set[str] = set()
        self._lock = RLock()
    
    def add_node(self, node: str) -> None:
        with self._lock:
            self.nodes.add(node)
            for i in range(self.virtual_nodes):
                key = self._hash(f"{node}#{i}")
                self.ring[key] = node
            self.sorted_keys = sorted(self.ring.keys())
    
    def remove_node(self, node: str) -> None:
        with self._lock:
            self.nodes.discard(node)
            for i in range(self.virtual_nodes):
                key = self._hash(f"{node}#{i}")
                self.ring.pop(key, None)
            self.sorted_keys = sorted(self.ring.keys())
    
    def get_node(self, key: str) -> Optional[str]:
        with self._lock:
            if not self.ring:
                return None
            
            hash_key = self._hash(key)
            
            for node_key in self.sorted_keys:
                if hash_key <= node_key:
                    return self.ring[node_key]
            
            return self.ring[self.sorted_keys[0]]
    
    def get_nodes(self, key: str, count: int = 2) -> List[str]:
        with self._lock:
            if not self.ring or count <= 0:
                return []
            
            hash_key = self._hash(key)
            nodes = []
            seen = set()
            
            start_idx = 0
            for i, node_key in enumerate(self.sorted_keys):
                if hash_key <= node_key:
                    start_idx = i
                    break
            
            for i in range(len(self.sorted_keys)):
                idx = (start_idx + i) % len(self.sorted_keys)
                node = self.ring[self.sorted_keys[idx]]
                if node not in seen:
                    nodes.append(node)
                    seen.add(node)
                    if len(nodes) >= count:
                        break
            
            return nodes
    
    def _hash(self, key: str) -> int:
        return int(hashlib.md5(key.encode()).hexdigest(), 16)


class ShardManager:
    """分片管理器"""
    
    def __init__(self, config: Optional[ShardingConfig] = None):
        self.config = config or ShardingConfig()
        self.consistent_hash = ConsistentHash()
        self.nodes: Dict[str, CacheNode] = {}
        self._lock = RLock()
    
    def add_node(self, node: CacheNode) -> None:
        with self._lock:
            node_id = f"{node.host}:{node.port}"
            self.nodes[node_id] = node
            self.consistent_hash.add_node(node_id)
            logger.info(f"添加缓存节点: {node_id}")
    
    def remove_node(self, node_id: str) -> None:
        with self._lock:
            if node_id in self.nodes:
                del self.nodes[node_id]
                self.consistent_hash.remove_node(node_id)
                logger.info(f"移除缓存节点: {node_id}")
    
    def get_node_for_key(self, key: str) -> Optional[CacheNode]:
        node_id = self.consistent_hash.get_node(key)
        if node_id and node_id in self.nodes:
            return self.nodes[node_id]
        return None
    
    def get_nodes_for_key(self, key: str, count: int = 2) -> List[CacheNode]:
        node_ids = self.consistent_hash.get_nodes(key, count)
        return [self.nodes[nid] for nid in node_ids if nid in self.nodes]
    
    def get_slot(self, key: str) -> int:
        return int(hashlib.md5(key.encode()).hexdigest(), 16) % self.config.total_slots
    
    def get_healthy_nodes(self) -> List[CacheNode]:
        return [node for node in self.nodes.values() if node.is_healthy]


class RedisClusterClient:
    """Redis集群客户端"""
    
    def __init__(self, nodes: List[CacheNode], password: Optional[str] = None):
        self.nodes = {f"{n.host}:{n.port}": n for n in nodes}
        self.password = password
        self.clients: Dict[str, Any] = {}
        self.shard_manager = ShardManager()
        self.enabled = False
        self._lock = RLock()
        
        self._init_cluster()
    
    def _init_cluster(self) -> None:
        try:
            import redis
            
            for node in self.nodes.values():
                try:
                    client = redis.Redis(
                        host=node.host,
                        port=node.port,
                        password=self.password,
                        decode_responses=True,
                        socket_connect_timeout=2,
                        socket_timeout=2
                    )
                    client.ping()
                    self.clients[f"{node.host}:{node.port}"] = client
                    self.shard_manager.add_node(node)
                    node.is_healthy = True
                    logger.info(f"Redis节点连接成功: {node.host}:{node.port}")
                except Exception as e:
                    node.is_healthy = False
                    logger.warning(f"Redis节点连接失败: {node.host}:{node.port}, 错误: {e}")
            
            if self.clients:
                self.enabled = True
                logger.info(f"Redis集群初始化完成，可用节点: {len(self.clients)}")
            else:
                logger.warning("Redis集群初始化失败，无可用节点")
                
        except ImportError:
            logger.warning("Redis库未安装，分布式缓存将不可用")
        except Exception as e:
            logger.error(f"Redis集群初始化异常: {e}")
    
    def get_client(self, key: str) -> Optional[Any]:
        node = self.shard_manager.get_node_for_key(key)
        if node:
            node_id = f"{node.host}:{node.port}"
            return self.clients.get(node_id)
        return None
    
    def get(self, key: str) -> Optional[Any]:
        if not self.enabled:
            return None
        
        client = self.get_client(key)
        if not client:
            return None
        
        try:
            value = client.get(key)
            if value:
                logger.debug(f"Redis集群缓存命中: {key}")
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Redis集群获取失败: {e}")
            self._handle_node_failure(key)
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        if not self.enabled:
            return False
        
        client = self.get_client(key)
        if not client:
            return False
        
        try:
            ttl_value = ttl or 3600
            client.setex(key, ttl_value, json.dumps(value))
            logger.debug(f"Redis集群缓存设置: {key}, TTL={ttl_value}s")
            return True
        except Exception as e:
            logger.error(f"Redis集群设置失败: {e}")
            self._handle_node_failure(key)
            return False
    
    def delete(self, key: str) -> bool:
        if not self.enabled:
            return False
        
        client = self.get_client(key)
        if not client:
            return False
        
        try:
            client.delete(key)
            logger.debug(f"Redis集群缓存删除: {key}")
            return True
        except Exception as e:
            logger.error(f"Redis集群删除失败: {e}")
            return False
    
    def _handle_node_failure(self, key: str) -> None:
        node = self.shard_manager.get_node_for_key(key)
        if node:
            node.is_healthy = False
            node_id = f"{node.host}:{node.port}"
            logger.warning(f"标记节点为不健康: {node_id}")
    
    def get_stats(self) -> Dict[str, Any]:
        if not self.enabled:
            return {"enabled": False}
        
        stats = {
            "enabled": True,
            "total_nodes": len(self.nodes),
            "healthy_nodes": len(self.shard_manager.get_healthy_nodes()),
            "nodes": []
        }
        
        for node_id, client in self.clients.items():
            try:
                info = client.info()
                stats["nodes"].append({
                    "node_id": node_id,
                    "used_memory": info.get("used_memory_human", "unknown"),
                    "connected_clients": info.get("connected_clients", 0),
                    "keyspace_hits": info.get("keyspace_hits", 0),
                    "keyspace_misses": info.get("keyspace_misses", 0)
                })
            except Exception:
                logger.warning("缓存操作失败", exc_info=True)
                stats["nodes"].append({
                    "node_id": node_id,
                    "status": "unreachable"
                })
        
        return stats


class CacheSynchronizer:
    """缓存同步器"""
    
    def __init__(self, cluster_client: RedisClusterClient):
        self.cluster_client = cluster_client
        self.sync_queue: List[Dict[str, Any]] = []
        self._lock = Lock()
        self._sync_thread: Optional[threading.Thread] = None
        self._running = False
    
    def start(self) -> None:
        if self._sync_thread and self._sync_thread.is_alive():
            return
        
        self._running = True
        self._sync_thread = threading.Thread(target=self._sync_worker, daemon=True)
        self._sync_thread.start()
        logger.info("缓存同步器已启动")
    
    def stop(self) -> None:
        self._running = False
        if self._sync_thread:
            self._sync_thread.join(timeout=5)
        logger.info("缓存同步器已停止")
    
    def sync_to_replicas(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        with self._lock:
            self.sync_queue.append({
                "key": key,
                "value": value,
                "ttl": ttl,
                "timestamp": time.time()
            })
    
    def _sync_worker(self) -> None:
        while self._running:
            try:
                with self._lock:
                    if self.sync_queue:
                        item = self.sync_queue.pop(0)
                    else:
                        item = None
                
                if item:
                    self._sync_item(item)
                else:
                    time.sleep(0.1)
                    
            except Exception as e:
                logger.error(f"同步工作线程异常: {e}")
                time.sleep(1)
    
    def _sync_item(self, item: Dict[str, Any]) -> None:
        try:
            nodes = self.cluster_client.shard_manager.get_nodes_for_key(
                item["key"], 
                count=2
            )
            
            for node in nodes[1:]:
                node_id = f"{node.host}:{node.port}"
                client = self.cluster_client.clients.get(node_id)
                
                if client:
                    try:
                        client.setex(
                            item["key"],
                            item["ttl"] or 3600,
                            json.dumps(item["value"])
                        )
                        logger.debug(f"同步到副本节点: {node_id}")
                    except Exception as e:
                        logger.warning(f"同步到副本失败: {node_id}, 错误: {e}")
                        
        except Exception as e:
            logger.error(f"同步项目失败: {e}")


class FailoverManager:
    """故障转移管理器"""
    
    def __init__(self, cluster_client: RedisClusterClient):
        self.cluster_client = cluster_client
        self._health_check_thread: Optional[threading.Thread] = None
        self._running = False
        self.check_interval = 30
    
    def start(self) -> None:
        if self._health_check_thread and self._health_check_thread.is_alive():
            return
        
        self._running = True
        self._health_check_thread = threading.Thread(target=self._health_check_worker, daemon=True)
        self._health_check_thread.start()
        logger.info("故障转移管理器已启动")
    
    def stop(self) -> None:
        self._running = False
        if self._health_check_thread:
            self._health_check_thread.join(timeout=5)
        logger.info("故障转移管理器已停止")
    
    def _health_check_worker(self) -> None:
        while self._running:
            try:
                self._check_all_nodes()
                time.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"健康检查异常: {e}")
                time.sleep(5)
    
    def _check_all_nodes(self) -> None:
        for node_id, node in self.cluster_client.nodes.items():
            try:
                client = self.cluster_client.clients.get(node_id)
                if client:
                    client.ping()
                    if not node.is_healthy:
                        node.is_healthy = True
                        logger.info(f"节点恢复健康: {node_id}")
                else:
                    self._try_reconnect(node)
            except Exception:
                if node.is_healthy:
                    node.is_healthy = False
                    logger.warning(f"节点不健康: {node_id}")
    
    def _try_reconnect(self, node: CacheNode) -> None:
        try:
            import redis
            
            client = redis.Redis(
                host=node.host,
                port=node.port,
                password=self.cluster_client.password,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2
            )
            client.ping()
            
            node_id = f"{node.host}:{node.port}"
            self.cluster_client.clients[node_id] = client
            node.is_healthy = True
            logger.info(f"节点重连成功: {node_id}")
            
        except Exception as e:
            logger.debug(f"节点重连失败: {node.host}:{node.port}, 错误: {e}")


class DistributedCache:
    """分布式缓存系统"""
    
    def __init__(
        self,
        nodes: Optional[List[CacheNode]] = None,
        redis_hosts: Optional[List[str]] = None,
        password: Optional[str] = None,
        l1_size: int = 1000,
        l1_ttl: int = 1800,
        l2_ttl: int = 3600,
        enable_sync: bool = True,
        enable_failover: bool = True
    ):
        self.l1_cache = LRUCache(max_size=l1_size, default_ttl=l1_ttl)
        self.l2_ttl = l2_ttl
        
        if nodes:
            self.cluster_nodes = nodes
        elif redis_hosts:
            self.cluster_nodes = []
            for host_str in redis_hosts:
                parts = host_str.split(":")
                host = parts[0]
                port = int(parts[1]) if len(parts) > 1 else 6379
                self.cluster_nodes.append(CacheNode(host=host, port=port, password=password))
        else:
            self.cluster_nodes = []
        
        if self.cluster_nodes:
            self.cluster_client = RedisClusterClient(
                nodes=self.cluster_nodes,
                password=password
            )
            
            if enable_sync:
                self.synchronizer = CacheSynchronizer(self.cluster_client)
                self.synchronizer.start()
            else:
                self.synchronizer = None
            
            if enable_failover:
                self.failover_manager = FailoverManager(self.cluster_client)
                self.failover_manager.start()
            else:
                self.failover_manager = None
        else:
            self.cluster_client = None
            self.synchronizer = None
            self.failover_manager = None
            logger.info("未配置Redis集群，仅使用L1内存缓存")
    
    def get(self, key: str) -> Optional[Any]:
        value = self.l1_cache.get(key)
        if value is not None:
            return value
        
        if self.cluster_client and self.cluster_client.enabled:
            value = self.cluster_client.get(key)
            if value is not None:
                self.l1_cache.set(key, value)
                return value
        
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        self.l1_cache.set(key, value, ttl)
        
        if self.cluster_client and self.cluster_client.enabled:
            self.cluster_client.set(key, value, ttl or self.l2_ttl)
            
            if self.synchronizer:
                self.synchronizer.sync_to_replicas(key, value, ttl)
    
    def delete(self, key: str) -> bool:
        result = self.l1_cache.delete(key)
        
        if self.cluster_client and self.cluster_client.enabled:
            self.cluster_client.delete(key)
        
        return result
    
    def clear(self) -> None:
        self.l1_cache.clear()
        
        if self.cluster_client and self.cluster_client.enabled:
            for client in self.cluster_client.clients.values():
                try:
                    client.flushdb()
                except Exception:
                    pass
        
        logger.info("分布式缓存已清空")
    
    def get_stats(self) -> Dict[str, Any]:
        stats = {
            "l1": self.l1_cache.get_stats()
        }
        
        if self.cluster_client:
            stats["l2"] = self.cluster_client.get_stats()
        
        return stats
    
    def shutdown(self) -> None:
        if self.synchronizer:
            self.synchronizer.stop()
        
        if self.failover_manager:
            self.failover_manager.stop()
        
        logger.info("分布式缓存系统已关闭")


class DistributedLLMCacheManager:
    """分布式LLM缓存管理器"""
    
    def __init__(self, cache: Optional[DistributedCache] = None):
        self.cache = cache or DistributedCache()
        logger.info("分布式LLM缓存管理器初始化完成")
    
    def get_cached_response(self, prompt: str, model: str, **kwargs) -> Optional[str]:
        key = self._generate_key(prompt, model, **kwargs)
        return self.cache.get(key)
    
    def cache_response(self, prompt: str, model: str, response: str,
                      ttl: Optional[int] = None, **kwargs) -> None:
        key = self._generate_key(prompt, model, **kwargs)
        self.cache.set(key, response, ttl)
    
    def get_cached_embedding(self, text: str, model: str = "default") -> Optional[List[float]]:
        key = self._generate_embedding_key(text, model)
        return self.cache.get(key)
    
    def cache_embedding(self, text: str, embedding: List[float],
                       model: str = "default", ttl: Optional[int] = None) -> None:
        key = self._generate_embedding_key(text, model)
        self.cache.set(key, embedding, ttl)
    
    def get_stats(self) -> Dict[str, Any]:
        return self.cache.get_stats()
    
    def clear(self) -> None:
        self.cache.clear()
    
    def shutdown(self) -> None:
        self.cache.shutdown()
    
    def _generate_key(self, prompt: str, model: str, **kwargs) -> str:
        key_data = {
            "prompt": prompt,
            "model": model,
            "kwargs": kwargs
        }
        key_json = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_json.encode()).hexdigest()
    
    def _generate_embedding_key(self, text: str, model: str = "default") -> str:
        key_data = {
            "text": text,
            "model": model,
            "type": "embedding"
        }
        key_json = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_json.encode()).hexdigest()
