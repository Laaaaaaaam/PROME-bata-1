"""
量化嵌入模型实现
支持INT8和FP16量化，显著减少模型大小和推理时间
"""
import logging
import os
import time
from typing import Dict, Any, List, Union, Optional
from pathlib import Path
import threading
from functools import lru_cache

import numpy as np

logger = logging.getLogger(__name__)


class QuantizedEmbeddingModel:
    """
    量化嵌入模型
    
    支持动态量化和混合精度，显著减少模型大小和推理时间
    """
    
    _instances = {}
    _lock = threading.Lock()
    
    def __new__(
        cls,
        model_name: str = "all-MiniLM-L6-v2",
        quantized: bool = True,
        precision: str = "int8",
        cache_dir: Optional[str] = None
    ):
        instance_key = f"{model_name}_{quantized}_{precision}"
        
        with cls._lock:
            if instance_key not in cls._instances:
                instance = super().__new__(cls)
                cls._instances[instance_key] = instance
                instance._initialized = False
        
        return cls._instances[instance_key]
    
    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        quantized: bool = True,
        precision: str = "int8",
        cache_dir: Optional[str] = None
    ):
        """
        初始化量化嵌入模型
        
        Args:
            model_name: 基础模型名称
            quantized: 是否使用量化模型
            precision: 量化精度 (int8, fp16, fp32)
            cache_dir: 模型缓存目录
        """
        if hasattr(self, '_initialized') and self._initialized:
            return
        
        self.model_name = model_name
        self.quantized = quantized
        self.precision = precision
        self.cache_dir = cache_dir or os.path.join(os.getcwd(), "models")
        
        self._model = None
        self._tokenizer = None
        self._embedding_dim = None
        self._max_seq_length = None
        self._model_size = 0
        self._load_time = 0
        
        self._initialize_model()
        self._initialized = True
    
    def _initialize_model(self):
        """初始化模型"""
        start_time = time.time()
        
        try:
            if self.quantized and self.precision in ["int8", "fp16"]:
                self._load_quantized_model()
            else:
                self._load_standard_model()
            
            self._load_time = time.time() - start_time
            logger.info(
                f"模型加载完成: {self.model_name}, "
                f"精度: {self.precision}, "
                f"加载时间: {self._load_time:.2f}s"
            )
            
        except Exception as e:
            logger.error(f"模型加载失败: {e}")
            logger.warning("降级到标准模型")
            self.quantized = False
            self.precision = "fp32"
            self._load_standard_model()
    
    def _load_standard_model(self):
        """加载标准FP32模型"""
        try:
            from sentence_transformers import SentenceTransformer
            
            self._model = SentenceTransformer(self.model_name, cache_folder=self.cache_dir)
            self._embedding_dim = self._model.get_sentence_embedding_dimension()
            self._max_seq_length = self._model.max_seq_length
            
            self._model_size = self._calculate_model_size()
            
            logger.info(f"标准模型加载成功: {self.model_name}, 维度: {self._embedding_dim}")
            
        except ImportError:
            logger.error("sentence-transformers未安装")
            raise
        except Exception as e:
            logger.error(f"标准模型加载失败: {e}")
            raise
    
    def _load_quantized_model(self):
        """加载量化模型"""
        try:
            import torch
            from sentence_transformers import SentenceTransformer
            
            self._model = SentenceTransformer(self.model_name, cache_folder=self.cache_dir)
            
            if self.precision == "int8":
                self._apply_int8_quantization()
            elif self.precision == "fp16":
                self._apply_fp16_quantization()
            
            self._embedding_dim = self._model.get_sentence_embedding_dimension()
            self._max_seq_length = self._model.max_seq_length
            self._model_size = self._calculate_model_size()
            
            logger.info(f"量化模型加载成功: {self.model_name}, 精度: {self.precision}")
            
        except Exception as e:
            logger.warning(f"量化模型加载失败: {e}, 使用标准模型")
            raise
    
    def _apply_int8_quantization(self):
        """应用INT8量化"""
        try:
            import torch
            
            quantized_model = torch.quantization.quantize_dynamic(
                self._model[0].auto_model,
                {torch.nn.Linear},
                dtype=torch.qint8
            )
            self._model[0].auto_model = quantized_model
            
            logger.info("INT8量化应用成功")
            
        except Exception as e:
            logger.warning(f"INT8量化失败: {e}")
            raise
    
    def _apply_fp16_quantization(self):
        """应用FP16量化"""
        try:
            import torch
            
            if torch.cuda.is_available():
                self._model[0].auto_model = self._model[0].auto_model.half()
            else:
                self._model[0].auto_model = self._model[0].auto_model.to(torch.float16)
            
            logger.info("FP16量化应用成功")
            
        except Exception as e:
            logger.warning(f"FP16量化失败: {e}")
            raise
    
    def _calculate_model_size(self) -> int:
        """计算模型大小"""
        try:
            if self._model is None:
                return 0
            
            total_size = 0
            
            for module in self._model.modules():
                if hasattr(module, 'weight'):
                    param = module.weight
                    total_size += param.nelement() * param.element_size()
                if hasattr(module, 'bias') and module.bias is not None:
                    param = module.bias
                    total_size += param.nelement() * param.element_size()
            
            return total_size
            
        except Exception:
            logger.debug("模型大小计算失败")
            return 0
    
    def encode(
        self,
        texts: Union[str, List[str]],
        batch_size: int = 32,
        show_progress_bar: bool = False,
        normalize_embeddings: bool = True,
        convert_to_numpy: bool = True
    ) -> np.ndarray:
        """
        编码文本为向量
        
        Args:
            texts: 输入文本或文本列表
            batch_size: 批量大小
            show_progress_bar: 是否显示进度条
            normalize_embeddings: 是否归一化嵌入向量
            convert_to_numpy: 是否转换为numpy数组
            
        Returns:
            嵌入向量数组
        """
        if self._model is None:
            raise RuntimeError("模型未初始化")
        
        if isinstance(texts, str):
            texts = [texts]
        
        embeddings = self._model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=show_progress_bar,
            normalize_embeddings=normalize_embeddings,
            convert_to_numpy=convert_to_numpy
        )
        
        return embeddings
    
    def encode_batch(
        self,
        texts: List[str],
        batch_size: int = 32,
        show_progress_bar: bool = False
    ) -> np.ndarray:
        """
        批量编码文本
        
        Args:
            texts: 文本列表
            batch_size: 批量大小
            show_progress_bar: 是否显示进度条
            
        Returns:
            嵌入向量数组
        """
        return self.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=show_progress_bar
        )
    
    def similarity(
        self,
        text1: str,
        text2: str
    ) -> float:
        """
        计算两个文本的相似度
        
        Args:
            text1: 第一个文本
            text2: 第二个文本
            
        Returns:
            相似度分数 (0-1)
        """
        embeddings = self.encode([text1, text2])
        
        emb1 = embeddings[0]
        emb2 = embeddings[1]
        
        similarity = np.dot(emb1, emb2) / (
            np.linalg.norm(emb1) * np.linalg.norm(emb2)
        )
        
        return float(similarity)
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            模型信息字典
        """
        return {
            "model_name": self.model_name,
            "quantized": self.quantized,
            "precision": self.precision,
            "embedding_dim": self._embedding_dim,
            "max_seq_length": self._max_seq_length,
            "model_size_bytes": self._model_size,
            "model_size_mb": round(self._model_size / (1024 * 1024), 2),
            "load_time_seconds": round(self._load_time, 2)
        }
    
    def benchmark(
        self,
        num_iterations: int = 100,
        text_length: int = 50
    ) -> Dict[str, Any]:
        """
        性能基准测试
        
        Args:
            num_iterations: 迭代次数
            text_length: 文本长度
            
        Returns:
            性能测试结果
        """
        import string
        import random
        
        def generate_random_text(length: int) -> str:
            words = [''.join(random.choices(string.ascii_lowercase, k=random.randint(3, 10)))
                    for _ in range(length)]
            return ' '.join(words)
        
        test_texts = [generate_random_text(text_length) for _ in range(num_iterations)]
        
        start_time = time.time()
        embeddings = self.encode(test_texts, batch_size=32)
        total_time = time.time() - start_time
        
        single_times = []
        for text in test_texts[:10]:
            start = time.time()
            self.encode(text)
            single_times.append(time.time() - start)
        
        return {
            "total_texts": num_iterations,
            "total_time_seconds": round(total_time, 3),
            "avg_latency_ms": round(total_time / num_iterations * 1000, 3),
            "throughput_texts_per_second": round(num_iterations / total_time, 2),
            "single_text_avg_ms": round(np.mean(single_times) * 1000, 3),
            "single_text_min_ms": round(min(single_times) * 1000, 3),
            "single_text_max_ms": round(max(single_times) * 1000, 3),
            "embedding_shape": embeddings.shape
        }
    
    def __repr__(self) -> str:
        return (
            f"QuantizedEmbeddingModel("
            f"model_name='{self.model_name}', "
            f"quantized={self.quantized}, "
            f"precision='{self.precision}')"
        )


class ModelRegistry:
    """
    模型注册表
    
    管理嵌入模型实例，支持模型预加载和缓存
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._models = {}
                    cls._instance._stats = {
                        "total_requests": 0,
                        "cache_hits": 0,
                        "cache_misses": 0
                    }
        return cls._instance
    
    def get_model(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        quantized: bool = True,
        precision: str = "int8"
    ) -> QuantizedEmbeddingModel:
        """
        获取模型实例
        
        Args:
            model_name: 模型名称
            quantized: 是否使用量化模型
            precision: 量化精度
            
        Returns:
            模型实例
        """
        self._stats["total_requests"] += 1
        
        model_key = f"{model_name}_{quantized}_{precision}"
        
        if model_key in self._models:
            self._stats["cache_hits"] += 1
            return self._models[model_key]
        
        self._stats["cache_misses"] += 1
        
        model = QuantizedEmbeddingModel(
            model_name=model_name,
            quantized=quantized,
            precision=precision
        )
        
        self._models[model_key] = model
        
        return model
    
    def preload_models(
        self,
        model_configs: List[Dict[str, Any]]
    ):
        """
        预加载模型
        
        Args:
            model_configs: 模型配置列表
        """
        for config in model_configs:
            self.get_model(**config)
    
    def clear_cache(self):
        """清空模型缓存"""
        self._models.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取统计信息
        
        Returns:
            统计信息字典
        """
        total = self._stats["total_requests"]
        hits = self._stats["cache_hits"]
        
        return {
            **self._stats,
            "cache_hit_rate": hits / total if total > 0 else 0,
            "loaded_models": list(self._models.keys())
        }
    
    def get_model_infos(self) -> List[Dict[str, Any]]:
        """
        获取所有已加载模型的信息
        
        Returns:
            模型信息列表
        """
        return [
            model.get_model_info()
            for model in self._models.values()
        ]


def get_model_registry() -> ModelRegistry:
    """
    获取模型注册表单例
    
    Returns:
        模型注册表实例
    """
    return ModelRegistry()
