"""
优化版ChromaDB向量数据库实现
集成量化嵌入模型，支持INT8和FP16精度
"""
import logging
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.utils import embedding_functions
import numpy as np

from ..foundation.schemas import ExecutionLog, Hypothesis
from ..core.config import settings
from ..llm.quantized_embedding import QuantizedEmbeddingModel, get_model_registry

logger = logging.getLogger(__name__)


class QuantizedEmbeddingFunction:
    """
    量化嵌入函数
    兼容ChromaDB的嵌入函数接口
    """
    
    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        quantized: bool = True,
        precision: str = "int8"
    ):
        """
        初始化量化嵌入函数
        
        Args:
            model_name: 模型名称
            quantized: 是否使用量化模型
            precision: 量化精度
        """
        self.model_name = model_name
        self.quantized = quantized
        self.precision = precision
        
        self._model = get_model_registry().get_model(
            model_name=model_name,
            quantized=quantized,
            precision=precision
        )
        
        logger.info(
            f"量化嵌入函数初始化: model={model_name}, "
            f"quantized={quantized}, precision={precision}"
        )
    
    def __call__(self, texts: List[str]) -> List[List[float]]:
        """
        计算文本嵌入
        
        Args:
            texts: 文本列表
            
        Returns:
            嵌入向量列表
        """
        embeddings = self._model.encode(texts)
        return embeddings.tolist()
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return self._model.get_model_info()


class ChromaVectorDBOptimized:
    """
    优化版ChromaDB向量数据库
    
    集成量化嵌入模型，显著减少内存占用和推理时间
    """
    
    def __init__(
        self,
        persist_directory: str = "data/chroma_db",
        embedding_model: str = "all-MiniLM-L6-v2",
        use_quantized: bool = True,
        quantization_precision: str = "int8"
    ):
        """
        初始化优化版ChromaDB
        
        Args:
            persist_directory: 数据持久化目录
            embedding_model: 嵌入模型名称
            use_quantized: 是否使用量化模型
            quantization_precision: 量化精度 (int8, fp16, fp32)
        """
        self.persist_directory = persist_directory
        self.embedding_model = embedding_model
        self.use_quantized = use_quantized
        self.quantization_precision = quantization_precision
        
        self._init_client()
        self._init_embedding_function()
        self._init_collections()
        
        logger.info(
            f"ChromaVectorDBOptimized初始化完成: "
            f"quantized={use_quantized}, precision={quantization_precision}"
        )
    
    def _init_client(self):
        """初始化ChromaDB客户端"""
        try:
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            logger.info(f"ChromaDB客户端初始化成功: {self.persist_directory}")
        except Exception as e:
            logger.error(f"ChromaDB客户端初始化失败: {e}")
            raise
    
    def _init_embedding_function(self):
        """初始化嵌入函数"""
        try:
            if self.use_quantized:
                self.embedding_function = QuantizedEmbeddingFunction(
                    model_name=self.embedding_model,
                    quantized=True,
                    precision=self.quantization_precision
                )
                self._model_info = self.embedding_function.get_model_info()
                logger.info(f"使用量化嵌入模型: {self._model_info}")
            else:
                try:
                    self.embedding_function = embedding_functions.SentenceTransformerEmbeddingFunction(
                        model_name=self.embedding_model
                    )
                    self._model_info = {
                        "model_name": self.embedding_model,
                        "quantized": False,
                        "precision": "fp32"
                    }
                    logger.info(f"使用标准嵌入模型: {self.embedding_model}")
                except Exception:
                    logger.warning("SentenceTransformers不可用，使用默认嵌入函数")
                    self.embedding_function = embedding_functions.DefaultEmbeddingFunction()
                    self._model_info = {
                        "model_name": "default",
                        "quantized": False,
                        "precision": "unknown"
                    }
        except Exception as e:
            logger.error(f"嵌入函数初始化失败: {e}")
            raise
    
    def _init_collections(self):
        """初始化集合"""
        try:
            self.error_collection = self.client.get_or_create_collection(
                name="error_cases",
                embedding_function=self.embedding_function,
                metadata={"description": "错误案例存储集合"}
            )
            
            self.success_collection = self.client.get_or_create_collection(
                name="success_cases",
                embedding_function=self.embedding_function,
                metadata={"description": "成功案例存储集合"}
            )
            
            self.hypothesis_collection = self.client.get_or_create_collection(
                name="hypotheses",
                embedding_function=self.embedding_function,
                metadata={"description": "假设存储集合"}
            )
            
            logger.info("ChromaDB集合初始化成功")
            
        except Exception as e:
            logger.error(f"集合初始化失败: {e}")
            raise
    
    def store_error_case(self, log: ExecutionLog) -> str:
        """
        存储错误案例到向量数据库
        
        Args:
            log: 执行日志
            
        Returns:
            案例ID
        """
        try:
            error_text = self._create_error_text(log)
            
            metadata = {
                "log_id": str(log.log_id),
                "timestamp": log.timestamp.isoformat(),
                "skill_name": log.action.skill_name,
                "success": str(log.success),
                "error_type": self._extract_error_type(log.error_delta),
                "parameters": str(log.action.parameters)
            }
            
            self.error_collection.add(
                documents=[error_text],
                metadatas=[metadata],
                ids=[str(log.log_id)]
            )
            
            logger.info(f"成功存储错误案例: {log.log_id}")
            return str(log.log_id)
            
        except Exception as e:
            logger.error(f"存储错误案例失败: {e}")
            raise
    
    def store_success_case(self, log: ExecutionLog) -> str:
        """
        存储成功案例到向量数据库
        
        Args:
            log: 执行日志
            
        Returns:
            案例ID
        """
        try:
            success_text = self._create_success_text(log)
            
            metadata = {
                "log_id": str(log.log_id),
                "timestamp": log.timestamp.isoformat(),
                "skill_name": log.action.skill_name,
                "success": str(log.success),
                "parameters": str(log.action.parameters)
            }
            
            self.success_collection.add(
                documents=[success_text],
                metadatas=[metadata],
                ids=[str(log.log_id)]
            )
            
            logger.info(f"成功存储成功案例: {log.log_id}")
            return str(log.log_id)
            
        except Exception as e:
            logger.error(f"存储成功案例失败: {e}")
            raise
    
    def store_hypothesis(self, hypothesis: Hypothesis) -> str:
        """
        存储假设到向量数据库
        
        Args:
            hypothesis: 假设对象
            
        Returns:
            假设ID
        """
        try:
            hypothesis_text = self._create_hypothesis_text(hypothesis)
            
            metadata = {
                "hypothesis_id": str(hypothesis.hypothesis_id),
                "timestamp": hypothesis.created_at.isoformat(),
                "status": hypothesis.status,
                "problem_statement": hypothesis.problem_statement
            }
            
            self.hypothesis_collection.add(
                documents=[hypothesis_text],
                metadatas=[metadata],
                ids=[str(hypothesis.hypothesis_id)]
            )
            
            logger.info(f"成功存储假设: {hypothesis.hypothesis_id}")
            return str(hypothesis.hypothesis_id)
            
        except Exception as e:
            logger.error(f"存储假设失败: {e}")
            raise
    
    def retrieve_similar_errors(
        self, 
        error_description: str, 
        skill_name: Optional[str] = None,
        n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索相似的错误案例
        
        Args:
            error_description: 错误描述
            skill_name: 技能名称（可选，用于过滤）
            n_results: 返回结果数量
            
        Returns:
            相似错误案例列表
        """
        try:
            where_filter = None
            if skill_name:
                where_filter = {"skill_name": skill_name}
            
            results = self.error_collection.query(
                query_texts=[error_description],
                n_results=n_results,
                where=where_filter,
                include=["documents", "metadatas", "distances"]
            )
            
            similar_errors = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    similar_errors.append({
                        "document": doc,
                        "metadata": results['metadatas'][0][i],
                        "distance": results['distances'][0][i],
                        "similarity": 1 - results['distances'][0][i]
                    })
            
            logger.info(f"检索到 {len(similar_errors)} 个相似错误案例")
            return similar_errors
            
        except Exception as e:
            logger.error(f"检索相似错误失败: {e}")
            return []
    
    def retrieve_successful_solutions(
        self, 
        skill_name: str,
        n_results: int = 3
    ) -> List[Dict[str, Any]]:
        """
        检索成功的解决方案
        
        Args:
            skill_name: 技能名称
            n_results: 返回结果数量
            
        Returns:
            成功案例列表
        """
        try:
            results = self.success_collection.query(
                query_texts=[f"successful execution of {skill_name}"],
                n_results=n_results,
                where={"skill_name": skill_name},
                include=["documents", "metadatas", "distances"]
            )
            
            successful_cases = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    successful_cases.append({
                        "document": doc,
                        "metadata": results['metadatas'][0][i],
                        "distance": results['distances'][0][i],
                        "similarity": 1 - results['distances'][0][i]
                    })
            
            logger.info(f"检索到 {len(successful_cases)} 个成功案例")
            return successful_cases
            
        except Exception as e:
            logger.error(f"检索成功案例失败: {e}")
            return []
    
    def retrieve_similar_hypotheses(
        self, 
        problem_description: str,
        n_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索相似的假设
        
        Args:
            problem_description: 问题描述
            n_results: 返回结果数量
            
        Returns:
            相似假设列表
        """
        try:
            results = self.hypothesis_collection.query(
                query_texts=[problem_description],
                n_results=n_results,
                include=["documents", "metadatas", "distances"]
            )
            
            similar_hypotheses = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    similar_hypotheses.append({
                        "document": doc,
                        "metadata": results['metadatas'][0][i],
                        "distance": results['distances'][0][i],
                        "similarity": 1 - results['distances'][0][i]
                    })
            
            logger.info(f"检索到 {len(similar_hypotheses)} 个相似假设")
            return similar_hypotheses
            
        except Exception as e:
            logger.error(f"检索相似假设失败: {e}")
            return []
    
    def update_hypothesis_status(self, hypothesis_id: str, status: str) -> bool:
        """
        更新假设状态
        
        Args:
            hypothesis_id: 假设ID
            status: 新状态
            
        Returns:
            是否成功
        """
        try:
            results = self.hypothesis_collection.get(
                ids=[hypothesis_id],
                include=["documents", "metadatas"]
            )
            
            if results['documents']:
                metadata = results['metadatas'][0]
                metadata['status'] = status
                
                self.hypothesis_collection.update(
                    ids=[hypothesis_id],
                    metadatas=[metadata]
                )
                
                logger.info(f"成功更新假设状态: {hypothesis_id} -> {status}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"更新假设状态失败: {e}")
            return False
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """
        获取错误统计信息
        
        Returns:
            统计信息字典
        """
        try:
            error_count = self.error_collection.count()
            success_count = self.success_collection.count()
            hypothesis_count = self.hypothesis_collection.count()
            
            return {
                "total_errors": error_count,
                "total_successes": success_count,
                "total_hypotheses": hypothesis_count,
                "error_rate": error_count / (error_count + success_count) if (error_count + success_count) > 0 else 0,
                "model_info": self._model_info
            }
            
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return {}
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取嵌入模型信息
        
        Returns:
            模型信息字典
        """
        return self._model_info
    
    def benchmark_embedding(
        self,
        num_texts: int = 100,
        text_length: int = 50
    ) -> Dict[str, Any]:
        """
        嵌入性能基准测试
        
        Args:
            num_texts: 测试文本数量
            text_length: 文本长度
            
        Returns:
            性能测试结果
        """
        import time
        import string
        import random
        
        def generate_random_text(length: int) -> str:
            words = [''.join(random.choices(string.ascii_lowercase, k=random.randint(3, 10)))
                    for _ in range(length)]
            return ' '.join(words)
        
        test_texts = [generate_random_text(text_length) for _ in range(num_texts)]
        
        start_time = time.time()
        embeddings = self.embedding_function(test_texts)
        total_time = time.time() - start_time
        
        single_times = []
        for text in test_texts[:10]:
            start = time.time()
            self.embedding_function([text])
            single_times.append(time.time() - start)
        
        return {
            "num_texts": num_texts,
            "total_time_seconds": round(total_time, 3),
            "avg_latency_ms": round(total_time / num_texts * 1000, 3) if num_texts > 0 else 0,
            "throughput_texts_per_second": round(num_texts / total_time, 2) if total_time > 0 else 0,
            "single_text_avg_ms": round(np.mean(single_times) * 1000, 3) if single_times else 0,
            "single_text_min_ms": round(min(single_times) * 1000, 3) if single_times else 0,
            "single_text_max_ms": round(max(single_times) * 1000, 3) if single_times else 0,
            "embedding_dim": len(embeddings[0]) if embeddings else 0,
            "model_info": self._model_info
        }
    
    def _create_error_text(self, log: ExecutionLog) -> str:
        """创建错误案例的文本表示"""
        return f"""
        错误案例:
        技能: {log.action.skill_name}
        参数: {log.action.parameters}
        预期结果: {log.expected_outcome}
        实际结果: {log.actual_feedback}
        错误信息: {log.error_delta}
        时间: {log.timestamp.isoformat()}
        """
    
    def _create_success_text(self, log: ExecutionLog) -> str:
        """创建成功案例的文本表示"""
        return f"""
        成功案例:
        技能: {log.action.skill_name}
        参数: {log.action.parameters}
        预期结果: {log.expected_outcome}
        实际结果: {log.actual_feedback}
        时间: {log.timestamp.isoformat()}
        """
    
    def _create_hypothesis_text(self, hypothesis: Hypothesis) -> str:
        """创建假设的文本表示"""
        return f"""
        假设:
        问题陈述: {hypothesis.problem_statement}
        提议方案: {hypothesis.proposed_solution}
        预期改进: {hypothesis.expected_improvement}
        状态: {hypothesis.status}
        创建时间: {hypothesis.created_at.isoformat()}
        """
    
    def _extract_error_type(self, error_delta: Optional[str]) -> str:
        """提取错误类型"""
        if not error_delta:
            return "unknown"
        
        error_lower = error_delta.lower()
        
        if "timeout" in error_lower:
            return "timeout"
        elif "parameter" in error_lower or "invalid" in error_lower:
            return "parameter_error"
        elif "not found" in error_lower:
            return "not_found"
        elif "permission" in error_lower or "access" in error_lower:
            return "permission_error"
        elif "connection" in error_lower or "network" in error_lower:
            return "network_error"
        else:
            return "unknown"
    
    def clear_all(self):
        """清空所有数据"""
        try:
            self.client.delete_collection("error_cases")
            self.client.delete_collection("success_cases")
            self.client.delete_collection("hypotheses")
            
            self.error_collection = self.client.get_or_create_collection(
                name="error_cases",
                embedding_function=self.embedding_function
            )
            self.success_collection = self.client.get_or_create_collection(
                name="success_cases",
                embedding_function=self.embedding_function
            )
            self.hypothesis_collection = self.client.get_or_create_collection(
                name="hypotheses",
                embedding_function=self.embedding_function
            )
            
            logger.info("已清空所有向量数据库集合")
            
        except Exception as e:
            logger.error(f"清空数据库失败: {e}")
            raise
