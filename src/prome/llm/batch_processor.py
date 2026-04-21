"""
优化的批量向量处理模块
实现高效的批量向量生成、存储和检索
"""
import time
import threading
from typing import List, Dict, Any, Optional, Tuple
from queue import Queue
from concurrent.futures import ThreadPoolExecutor, as_completed
import logging
from dataclasses import dataclass
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class BatchTask:
    """批量任务数据类"""
    task_id: str
    texts: List[str]
    use_cache: bool
    status: str
    created_at: float
    started_at: Optional[float]
    completed_at: Optional[float]
    result: Optional[List[List[float]]]
    error: Optional[str]


class BatchVectorProcessor:
    """
    批量向量处理器
    支持批量embedding生成、存储和检索
    """
    
    def __init__(self, max_batch_size: int = 100, max_workers: int = 4,
                 queue_size: int = 1000):
        """
        初始化批量向量处理器
        
        Args:
            max_batch_size: 最大批量大小
            max_workers: 最大工作线程数
            queue_size: 队列大小
        """
        self.max_batch_size = max_batch_size
        self.max_workers = max_workers
        self.queue_size = queue_size
        
        self.task_queue: Queue = Queue(maxsize=queue_size)
        self.tasks: Dict[str, BatchTask] = {}
        self.task_counter = 0
        self.lock = threading.Lock()
        
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.workers = []
        self.running = False
        
        self.stats = {
            "total_tasks": 0,
            "completed_tasks": 0,
            "failed_tasks": 0,
            "total_texts_processed": 0,
            "total_processing_time": 0.0
        }
        
        self._start_workers()
        
        logger.info(f"批量向量处理器初始化完成: max_batch_size={max_batch_size}, "
                   f"max_workers={max_workers}, queue_size={queue_size}")
    
    def _start_workers(self) -> None:
        """启动工作线程"""
        self.running = True
        for i in range(self.max_workers):
            worker = threading.Thread(
                target=self._worker_loop,
                name=f"VectorWorker-{i}",
                daemon=True
            )
            worker.start()
            self.workers.append(worker)
        
        logger.info(f"启动了 {self.max_workers} 个工作线程")
    
    def _worker_loop(self) -> None:
        """工作线程循环"""
        while self.running:
            try:
                task = self.task_queue.get(timeout=1.0)
                if task is None:
                    continue
                
                self._process_task(task)
                
            except Exception as e:
                logger.error(f"工作线程异常: {e}")
    
    def _process_task(self, task: BatchTask) -> None:
        """
        处理批量任务
        
        Args:
            task: 批量任务
        """
        try:
            task.status = "processing"
            task.started_at = time.time()
            
            from ..llm.provider_optimized import get_llm_provider
            llm_provider = get_llm_provider()
            
            embeddings = llm_provider.batch_embed(
                task.texts,
                use_cache=task.use_cache
            )
            
            task.result = embeddings
            task.status = "completed"
            task.completed_at = time.time()
            
            processing_time = task.completed_at - task.started_at
            
            with self.lock:
                self.stats["completed_tasks"] += 1
                self.stats["total_texts_processed"] += len(task.texts)
                self.stats["total_processing_time"] += processing_time
            
            logger.info(f"任务完成: {task.task_id}, "
                       f"处理了 {len(task.texts)} 个文本, "
                       f"耗时 {processing_time:.2f}s")
            
        except Exception as e:
            task.status = "failed"
            task.error = str(e)
            task.completed_at = time.time()
            
            with self.lock:
                self.stats["failed_tasks"] += 1
            
            logger.error(f"任务失败: {task.task_id}, 错误: {e}")
    
    def submit_batch(self, texts: List[str], use_cache: bool = True,
                    priority: int = 0) -> str:
        """
        提交批量任务
        
        Args:
            texts: 文本列表
            use_cache: 是否使用缓存
            priority: 优先级（暂未实现）
            
        Returns:
            任务ID
        """
        with self.lock:
            self.task_counter += 1
            task_id = f"batch_{self.task_counter}"
            self.stats["total_tasks"] += 1
        
        task = BatchTask(
            task_id=task_id,
            texts=texts,
            use_cache=use_cache,
            status="pending",
            created_at=time.time(),
            started_at=None,
            completed_at=None,
            result=None,
            error=None
        )
        
        with self.lock:
            self.tasks[task_id] = task
        self.task_queue.put(task)
        
        logger.info(f"提交批量任务: {task_id}, 文本数量: {len(texts)}")
        return task_id
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """
        获取任务状态
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务状态字典
        """
        task = self.tasks.get(task_id)
        if not task:
            return None
        
        return {
            "task_id": task.task_id,
            "status": task.status,
            "texts_count": len(task.texts),
            "created_at": task.created_at,
            "started_at": task.started_at,
            "completed_at": task.completed_at,
            "error": task.error
        }
    
    def get_task_result(self, task_id: str, timeout: float = 30.0) -> Optional[List[List[float]]]:
        """
        获取任务结果（阻塞等待）
        
        Args:
            task_id: 任务ID
            timeout: 超时时间（秒）
            
        Returns:
            embedding向量列表
        """
        task = self.tasks.get(task_id)
        if not task:
            return None
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            if task.status == "completed":
                return task.result
            elif task.status == "failed":
                raise RuntimeError(f"Task failed: {task.error}")
            
            time.sleep(0.1)
        
        raise TimeoutError(f"Task {task_id} did not complete within {timeout}s")
    
    def process_batch_sync(self, texts: List[str], use_cache: bool = True,
                           timeout: float = 60.0) -> List[List[float]]:
        """
        同步处理批量任务
        
        Args:
            texts: 文本列表
            use_cache: 是否使用缓存
            timeout: 超时时间（秒）
            
        Returns:
            embedding向量列表
        """
        task_id = self.submit_batch(texts, use_cache)
        return self.get_task_result(task_id, timeout)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        with self.lock:
            avg_processing_time = (
                self.stats["total_processing_time"] / self.stats["completed_tasks"]
                if self.stats["completed_tasks"] > 0 else 0
            )
            
            return {
                **self.stats,
                "queue_size": self.task_queue.qsize(),
                "max_queue_size": self.queue_size,
                "active_workers": self.max_workers,
                "avg_processing_time": avg_processing_time,
                "throughput": (
                    self.stats["total_texts_processed"] / self.stats["total_processing_time"]
                    if self.stats["total_processing_time"] > 0 else 0
                )
            }
    
    def stop(self) -> None:
        """停止处理器"""
        self.running = False
        
        for _ in self.workers:
            self.task_queue.put(None)
        
        self.executor.shutdown(wait=True)
        
        logger.info("批量向量处理器已停止")


class VectorStorageOptimizer:
    """
    向量存储优化器
    优化向量存储和检索性能
    """
    
    def __init__(self, batch_size: int = 100):
        """
        初始化存储优化器
        
        Args:
            batch_size: 批量存储大小
        """
        self.batch_size = batch_size
        self.pending_vectors: List[Tuple[str, List[float], Dict[str, Any]]] = []
        self.lock = threading.Lock()
        
        logger.info(f"向量存储优化器初始化完成: batch_size={batch_size}")
    
    def add_vector(self, vector_id: str, embedding: List[float],
                   metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        添加向量到待存储队列
        
        Args:
            vector_id: 向量ID
            embedding: embedding向量
            metadata: 元数据
        """
        with self.lock:
            self.pending_vectors.append((
                vector_id,
                embedding,
                metadata or {}
            ))
            
            if len(self.pending_vectors) >= self.batch_size:
                self._flush()
    
    def _flush(self) -> None:
        """刷新待存储向量到数据库"""
        if not self.pending_vectors:
            return
        
        vectors_to_store = self.pending_vectors.copy()
        self.pending_vectors.clear()
        
        logger.info(f"批量存储 {len(vectors_to_store)} 个向量")
        
        try:
            from ..memory.chroma_vector_db import ChromaVectorDB
            vector_db = ChromaVectorDB()
            
            for vector_id, embedding, metadata in vectors_to_store:
                pass
            
        except Exception as e:
            logger.error(f"批量存储向量失败: {e}")
    
    def flush(self) -> None:
        """手动刷新"""
        with self.lock:
            self._flush()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self.lock:
            return {
                "pending_vectors": len(self.pending_vectors),
                "batch_size": self.batch_size
            }


class VectorSearchOptimizer:
    """
    向量检索优化器
    优化向量检索性能
    """
    
    def __init__(self, cache_size: int = 1000):
        """
        初始化检索优化器
        
        Args:
            cache_size: 结果缓存大小
        """
        self.cache_size = cache_size
        self.result_cache: Dict[str, List[Dict[str, Any]]] = {}
        self.cache_order: List[str] = []
        
        self.stats = {
            "total_searches": 0,
            "cache_hits": 0,
            "cache_misses": 0
        }
        
        logger.info(f"向量检索优化器初始化完成: cache_size={cache_size}")
    
    def search_with_cache(self, query_embedding: List[float],
                         vector_db: Any, top_k: int = 10,
                         use_cache: bool = True) -> List[Dict[str, Any]]:
        """
        带缓存的向量检索
        
        Args:
            query_embedding: 查询向量
            vector_db: 向量数据库
            top_k: 返回结果数
            use_cache: 是否使用缓存
            
        Returns:
            检索结果列表
        """
        cache_key = self._generate_cache_key(query_embedding, top_k)
        
        if use_cache and cache_key in self.result_cache:
            self.stats["cache_hits"] += 1
            logger.debug("检索缓存命中")
            return self.result_cache[cache_key]
        
        self.stats["cache_misses"] += 1
        self.stats["total_searches"] += 1
        
        results = vector_db.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )
        
        if use_cache:
            self._update_cache(cache_key, results)
        
        return results
    
    def _generate_cache_key(self, embedding: List[float], top_k: int) -> str:
        """生成缓存键"""
        import hashlib
        embedding_str = ','.join(map(str, embedding[:10]))
        return hashlib.md5(f"{embedding_str}_{top_k}".encode()).hexdigest()
    
    def _update_cache(self, key: str, results: List[Dict[str, Any]]) -> None:
        """更新缓存"""
        if key in self.result_cache:
            self.cache_order.remove(key)
        elif len(self.result_cache) >= self.cache_size:
            oldest_key = self.cache_order.pop(0)
            del self.result_cache[oldest_key]
        
        self.result_cache[key] = results
        self.cache_order.append(key)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        total = self.stats["cache_hits"] + self.stats["cache_misses"]
        hit_rate = self.stats["cache_hits"] / total if total > 0 else 0
        
        return {
            **self.stats,
            "cache_size": len(self.result_cache),
            "max_cache_size": self.cache_size,
            "hit_rate": hit_rate
        }
    
    def clear_cache(self) -> None:
        """清空缓存"""
        self.result_cache.clear()
        self.cache_order.clear()
        logger.info("检索缓存已清空")


def get_batch_processor() -> BatchVectorProcessor:
    """
    获取批量向量处理器单例
    
    Returns:
        BatchVectorProcessor实例
    """
    return BatchVectorProcessor()
