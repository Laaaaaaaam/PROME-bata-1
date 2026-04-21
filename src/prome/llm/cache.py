"""
LLM缓存系统
支持内存缓存和Redis分布式缓存
"""
import hashlib
import json
import time
from typing import Optional, Dict, Any, List
from collections import OrderedDict
from threading import Lock
import logging

logger = logging.getLogger(__name__)


class CacheKey:
    """缓存键生成器"""
    
    @staticmethod
    def generate(prompt: str, model: str, **kwargs) -> str:
        """
        生成缓存键
        
        Args:
            prompt: 提示文本
            model: 模型名称
            **kwargs: 其他参数
            
        Returns:
            缓存键字符串
        """
        key_data = {
            "prompt": prompt,
            "model": model,
            "kwargs": kwargs
        }
        
        key_json = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_json.encode()).hexdigest()
    
    @staticmethod
    def generate_embedding_key(text: str, model: str = "default") -> str:
        """
        生成embedding缓存键
        
        Args:
            text: 文本内容
            model: 嵌入模型名称
            
        Returns:
            缓存键字符串
        """
        key_data = {
            "text": text,
            "model": model,
            "type": "embedding"
        }
        
        key_json = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_json.encode()).hexdigest()


class LRUCache:
    """
    线程安全的LRU缓存实现
    支持TTL（生存时间）和大小限制
    """
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 3600):
        """
        初始化LRU缓存
        
        Args:
            max_size: 最大缓存条目数
            default_ttl: 默认TTL（秒）
        """
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self.lock = Lock()
        
        self.stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0
        }
        
        logger.info(f"LRU缓存初始化完成: max_size={max_size}, default_ttl={default_ttl}s")
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值，如果不存在或已过期则返回None
        """
        with self.lock:
            if key not in self.cache:
                self.stats["misses"] += 1
                return None
            
            entry = self.cache[key]
            
            if time.time() > entry["expires_at"]:
                del self.cache[key]
                self.stats["misses"] += 1
                logger.debug(f"缓存过期: {key}")
                return None
            
            self.cache.move_to_end(key)
            self.stats["hits"] += 1
            logger.debug(f"缓存命中: {key}")
            return entry["value"]
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
            ttl: 生存时间（秒），None则使用默认值
        """
        with self.lock:
            if key in self.cache:
                del self.cache[key]
            
            while len(self.cache) >= self.max_size:
                oldest_key = next(iter(self.cache))
                del self.cache[oldest_key]
                self.stats["evictions"] += 1
                logger.debug(f"缓存淘汰: {oldest_key}")
            
            expires_at = time.time() + (ttl if ttl is not None else self.default_ttl)
            
            self.cache[key] = {
                "value": value,
                "expires_at": expires_at,
                "created_at": time.time()
            }
            
            logger.debug(f"缓存设置: {key}, TTL={ttl if ttl is not None else self.default_ttl}s")
    
    def delete(self, key: str) -> bool:
        """
        删除缓存条目
        
        Args:
            key: 缓存键
            
        Returns:
            是否成功删除
        """
        with self.lock:
            if key in self.cache:
                del self.cache[key]
                logger.debug(f"缓存删除: {key}")
                return True
            return False
    
    def clear(self) -> None:
        """清空缓存"""
        with self.lock:
            self.cache.clear()
            logger.info("缓存已清空")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Returns:
            统计信息字典
        """
        with self.lock:
            total_requests = self.stats["hits"] + self.stats["misses"]
            hit_rate = self.stats["hits"] / total_requests if total_requests > 0 else 0
            
            return {
                "size": len(self.cache),
                "max_size": self.max_size,
                "hits": self.stats["hits"],
                "misses": self.stats["misses"],
                "evictions": self.stats["evictions"],
                "hit_rate": hit_rate,
                "usage_percent": len(self.cache) / self.max_size * 100
            }
    
    def cleanup_expired(self) -> int:
        """
        清理过期缓存
        
        Returns:
            清理的条目数
        """
        with self.lock:
            current_time = time.time()
            expired_keys = [
                key for key, entry in self.cache.items()
                if current_time > entry["expires_at"]
            ]
            
            for key in expired_keys:
                del self.cache[key]
            
            if expired_keys:
                logger.info(f"清理了 {len(expired_keys)} 个过期缓存")
            
            return len(expired_keys)


class RedisCache:
    """
    Redis分布式缓存实现
    支持集群和持久化
    """
    
    def __init__(self, host: str = "localhost", port: int = 6379, 
                 db: int = 0, password: Optional[str] = None,
                 default_ttl: int = 3600):
        """
        初始化Redis缓存
        
        Args:
            host: Redis主机地址
            port: Redis端口
            db: 数据库编号
            password: 密码
            default_ttl: 默认TTL（秒）
        """
        self.default_ttl = default_ttl
        self.enabled = False
        
        try:
            import redis
            
            self.client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=True
            )
            
            self.client.ping()
            self.enabled = True
            logger.info(f"Redis缓存连接成功: {host}:{port}")
            
        except ImportError:
            logger.warning("Redis库未安装，将使用内存缓存")
        except Exception as e:
            logger.warning(f"Redis连接失败: {e}，将使用内存缓存")
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值
        """
        if not self.enabled:
            return None
        
        try:
            value = self.client.get(key)
            if value:
                logger.debug(f"Redis缓存命中: {key}")
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Redis获取失败: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
            ttl: 生存时间（秒）
            
        Returns:
            是否成功
        """
        if not self.enabled:
            return False
        
        try:
            ttl_value = ttl if ttl is not None else self.default_ttl
            self.client.setex(
                key,
                ttl_value,
                json.dumps(value)
            )
            logger.debug(f"Redis缓存设置: {key}, TTL={ttl_value}s")
            return True
        except Exception as e:
            logger.error(f"Redis设置失败: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        删除缓存
        
        Args:
            key: 缓存键
            
        Returns:
            是否成功
        """
        if not self.enabled:
            return False
        
        try:
            self.client.delete(key)
            logger.debug(f"Redis缓存删除: {key}")
            return True
        except Exception as e:
            logger.error(f"Redis删除失败: {e}")
            return False
    
    def clear(self) -> bool:
        """
        清空缓存
        
        Returns:
            是否成功
        """
        if not self.enabled:
            return False
        
        try:
            self.client.flushdb()
            logger.info("Redis缓存已清空")
            return True
        except Exception as e:
            logger.error(f"Redis清空失败: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        if not self.enabled:
            return {"enabled": False}
        
        try:
            info = self.client.info()
            return {
                "enabled": True,
                "used_memory": info.get("used_memory_human", "unknown"),
                "connected_clients": info.get("connected_clients", 0),
                "total_commands_processed": info.get("total_commands_processed", 0),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0)
            }
        except Exception as e:
            logger.error(f"Redis获取统计信息失败: {e}")
            return {"enabled": False, "error": str(e)}


class HybridCache:
    """
    混合缓存：L1内存缓存 + L2 Redis缓存
    自动降级：Redis不可用时使用内存缓存
    """
    
    def __init__(self, l1_size: int = 1000, l1_ttl: int = 1800,
                 redis_host: Optional[str] = None, redis_port: int = 6379,
                 redis_password: Optional[str] = None, l2_ttl: int = 3600):
        """
        初始化混合缓存
        
        Args:
            l1_size: L1缓存大小
            l1_ttl: L1缓存TTL（秒）
            redis_host: Redis主机地址
            redis_port: Redis端口
            redis_password: Redis密码
            l2_ttl: L2缓存TTL（秒）
        """
        self.l1_cache = LRUCache(max_size=l1_size, default_ttl=l1_ttl)
        
        if redis_host:
            self.l2_cache = RedisCache(
                host=redis_host,
                port=redis_port,
                password=redis_password,
                default_ttl=l2_ttl
            )
        else:
            self.l2_cache = None
            logger.info("未配置Redis，仅使用L1内存缓存")
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值（先查L1，再查L2）
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值
        """
        value = self.l1_cache.get(key)
        if value is not None:
            return value
        
        if self.l2_cache and self.l2_cache.enabled:
            value = self.l2_cache.get(key)
            if value is not None:
                self.l1_cache.set(key, value)
                return value
        
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """
        设置缓存值（同时设置L1和L2）
        
        Args:
            key: 缓存键
            value: 缓存值
            ttl: 生存时间（秒）
        """
        self.l1_cache.set(key, value, ttl)
        
        if self.l2_cache and self.l2_cache.enabled:
            self.l2_cache.set(key, value, ttl)
    
    def delete(self, key: str) -> bool:
        """
        删除缓存（同时删除L1和L2）
        
        Args:
            key: 缓存键
            
        Returns:
            是否成功
        """
        result = self.l1_cache.delete(key)
        
        if self.l2_cache and self.l2_cache.enabled:
            self.l2_cache.delete(key)
        
        return result
    
    def clear(self) -> None:
        """清空所有缓存"""
        self.l1_cache.clear()
        
        if self.l2_cache and self.l2_cache.enabled:
            self.l2_cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        stats = {
            "l1": self.l1_cache.get_stats()
        }
        
        if self.l2_cache:
            stats["l2"] = self.l2_cache.get_stats()
        
        return stats


class LLMCacheManager:
    """
    LLM缓存管理器
    统一管理文本生成和embedding缓存
    """
    
    def __init__(self, cache: Optional[HybridCache] = None):
        """
        初始化缓存管理器
        
        Args:
            cache: 缓存实例，None则创建默认缓存
        """
        self.cache = cache or HybridCache()
        logger.info("LLM缓存管理器初始化完成")
    
    def get_cached_response(self, prompt: str, model: str, **kwargs) -> Optional[str]:
        """
        获取缓存的响应
        
        Args:
            prompt: 提示文本
            model: 模型名称
            **kwargs: 其他参数
            
        Returns:
            缓存的响应，不存在则返回None
        """
        key = CacheKey.generate(prompt, model, **kwargs)
        return self.cache.get(key)
    
    def cache_response(self, prompt: str, model: str, response: str, 
                      ttl: Optional[int] = None, **kwargs) -> None:
        """
        缓存响应
        
        Args:
            prompt: 提示文本
            model: 模型名称
            response: 响应文本
            ttl: 生存时间（秒）
            **kwargs: 其他参数
        """
        key = CacheKey.generate(prompt, model, **kwargs)
        self.cache.set(key, response, ttl)
    
    def get_cached_embedding(self, text: str, model: str = "default") -> Optional[List[float]]:
        """
        获取缓存的embedding
        
        Args:
            text: 文本内容
            model: 嵌入模型名称
            
        Returns:
            缓存的embedding，不存在则返回None
        """
        key = CacheKey.generate_embedding_key(text, model)
        return self.cache.get(key)
    
    def cache_embedding(self, text: str, embedding: List[float], 
                       model: str = "default", ttl: Optional[int] = None) -> None:
        """
        缓存embedding
        
        Args:
            text: 文本内容
            embedding: embedding向量
            model: 嵌入模型名称
            ttl: 生存时间（秒）
        """
        key = CacheKey.generate_embedding_key(text, model)
        self.cache.set(key, embedding, ttl)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Returns:
            统计信息字典
        """
        return self.cache.get_stats()
    
    def clear(self) -> None:
        """清空缓存"""
        self.cache.clear()
        logger.info("LLM缓存已清空")
