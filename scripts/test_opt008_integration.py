"""
OPT-008 模型量化集成测试
测试量化模型与ChromaVectorDB的集成
"""
import sys
import os
import time
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import numpy as np


class MockExecutionLog:
    """模拟执行日志"""
    
    def __init__(self, skill_name="mock_grab", success=True):
        self.log_id = uuid4()
        self.timestamp = datetime.utcnow()
        self.action = Mock()
        self.action.skill_name = skill_name
        self.action.parameters = {"target": "test_object"}
        self.expected_outcome = "success"
        self.actual_feedback = {"result": "ok"} if success else {"error": "failed"}
        self.success = success
        self.error_delta = None if success else "timeout error"


class MockHypothesis:
    """模拟假设"""
    
    def __init__(self):
        self.hypothesis_id = uuid4()
        self.created_at = datetime.utcnow()
        self.problem_statement = "test problem"
        self.proposed_solution = "test solution"
        self.expected_improvement = "test improvement"
        self.status = "pending"


class TestChromaVectorDBOptimized:
    """优化版ChromaVectorDB测试"""
    
    @pytest.fixture
    def temp_dir(self):
        """创建临时目录"""
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)
    
    def test_initialization_with_quantized_model(self, temp_dir):
        """测试使用量化模型初始化"""
        with patch('src.prome.memory.chroma_vector_db_optimized.chromadb') as mock_chroma, \
             patch('src.prome.memory.chroma_vector_db_optimized.get_model_registry') as mock_registry:
            
            mock_client = MagicMock()
            mock_chroma.PersistentClient.return_value = mock_client
            
            mock_collection = MagicMock()
            mock_collection.count.return_value = 0
            mock_client.get_or_create_collection.return_value = mock_collection
            
            mock_model = MagicMock()
            mock_model.encode.return_value = np.random.rand(1, 384)
            mock_model.get_model_info.return_value = {
                "model_name": "all-MiniLM-L6-v2",
                "quantized": True,
                "precision": "int8",
                "embedding_dim": 384
            }
            
            mock_registry_instance = MagicMock()
            mock_registry_instance.get_model.return_value = mock_model
            mock_registry.return_value = mock_registry_instance
            
            from src.prome.memory.chroma_vector_db_optimized import ChromaVectorDBOptimized
            
            db = ChromaVectorDBOptimized(
                persist_directory=temp_dir,
                embedding_model="all-MiniLM-L6-v2",
                use_quantized=True,
                quantization_precision="int8"
            )
            
            assert db.use_quantized == True
            assert db.quantization_precision == "int8"
    
    def test_initialization_with_standard_model(self, temp_dir):
        """测试使用标准模型初始化"""
        with patch('src.prome.memory.chroma_vector_db_optimized.chromadb') as mock_chroma, \
             patch('src.prome.memory.chroma_vector_db_optimized.embedding_functions') as mock_ef:
            
            mock_client = MagicMock()
            mock_chroma.PersistentClient.return_value = mock_client
            
            mock_collection = MagicMock()
            mock_collection.count.return_value = 0
            mock_client.get_or_create_collection.return_value = mock_collection
            
            mock_embedding_func = MagicMock()
            mock_embedding_func.return_value = [[0.1] * 384]
            mock_ef.SentenceTransformerEmbeddingFunction.return_value = mock_embedding_func
            
            from src.prome.memory.chroma_vector_db_optimized import ChromaVectorDBOptimized
            
            db = ChromaVectorDBOptimized(
                persist_directory=temp_dir,
                embedding_model="all-MiniLM-L6-v2",
                use_quantized=False
            )
            
            assert db.use_quantized == False
    
    def test_store_error_case(self, temp_dir):
        """测试存储错误案例"""
        with patch('src.prome.memory.chroma_vector_db_optimized.chromadb') as mock_chroma, \
             patch('src.prome.memory.chroma_vector_db_optimized.get_model_registry') as mock_registry:
            
            mock_client = MagicMock()
            mock_chroma.PersistentClient.return_value = mock_client
            
            mock_collection = MagicMock()
            mock_collection.count.return_value = 0
            mock_client.get_or_create_collection.return_value = mock_collection
            
            mock_model = MagicMock()
            mock_model.encode.return_value = np.random.rand(1, 384)
            mock_model.get_model_info.return_value = {
                "model_name": "all-MiniLM-L6-v2",
                "quantized": True,
                "precision": "int8"
            }
            
            mock_registry_instance = MagicMock()
            mock_registry_instance.get_model.return_value = mock_model
            mock_registry.return_value = mock_registry_instance
            
            from src.prome.memory.chroma_vector_db_optimized import ChromaVectorDBOptimized
            
            db = ChromaVectorDBOptimized(
                persist_directory=temp_dir,
                use_quantized=True
            )
            
            log = MockExecutionLog(success=False)
            log.error_delta = "timeout error"
            
            result = db.store_error_case(log)
            
            assert result is not None
            mock_collection.add.assert_called_once()
    
    def test_store_success_case(self, temp_dir):
        """测试存储成功案例"""
        with patch('src.prome.memory.chroma_vector_db_optimized.chromadb') as mock_chroma, \
             patch('src.prome.memory.chroma_vector_db_optimized.get_model_registry') as mock_registry:
            
            mock_client = MagicMock()
            mock_chroma.PersistentClient.return_value = mock_client
            
            mock_collection = MagicMock()
            mock_collection.count.return_value = 0
            mock_client.get_or_create_collection.return_value = mock_collection
            
            mock_model = MagicMock()
            mock_model.encode.return_value = np.random.rand(1, 384)
            mock_model.get_model_info.return_value = {
                "model_name": "all-MiniLM-L6-v2",
                "quantized": True,
                "precision": "int8"
            }
            
            mock_registry_instance = MagicMock()
            mock_registry_instance.get_model.return_value = mock_model
            mock_registry.return_value = mock_registry_instance
            
            from src.prome.memory.chroma_vector_db_optimized import ChromaVectorDBOptimized
            
            db = ChromaVectorDBOptimized(
                persist_directory=temp_dir,
                use_quantized=True
            )
            
            log = MockExecutionLog(success=True)
            
            result = db.store_success_case(log)
            
            assert result is not None
            mock_collection.add.assert_called_once()
    
    def test_retrieve_similar_errors(self, temp_dir):
        """测试检索相似错误"""
        with patch('src.prome.memory.chroma_vector_db_optimized.chromadb') as mock_chroma, \
             patch('src.prome.memory.chroma_vector_db_optimized.get_model_registry') as mock_registry:
            
            mock_client = MagicMock()
            mock_chroma.PersistentClient.return_value = mock_client
            
            mock_collection = MagicMock()
            mock_collection.count.return_value = 0
            mock_collection.query.return_value = {
                'documents': [['error case 1', 'error case 2']],
                'metadatas': [[{'skill_name': 'grab'}, {'skill_name': 'grab'}]],
                'distances': [[0.1, 0.2]]
            }
            mock_client.get_or_create_collection.return_value = mock_collection
            
            mock_model = MagicMock()
            mock_model.encode.return_value = np.random.rand(1, 384)
            mock_model.get_model_info.return_value = {
                "model_name": "all-MiniLM-L6-v2",
                "quantized": True,
                "precision": "int8"
            }
            
            mock_registry_instance = MagicMock()
            mock_registry_instance.get_model.return_value = mock_model
            mock_registry.return_value = mock_registry_instance
            
            from src.prome.memory.chroma_vector_db_optimized import ChromaVectorDBOptimized
            
            db = ChromaVectorDBOptimized(
                persist_directory=temp_dir,
                use_quantized=True
            )
            
            results = db.retrieve_similar_errors("timeout error")
            
            assert len(results) == 2
            assert results[0]['similarity'] == 0.9
    
    def test_get_model_info(self, temp_dir):
        """测试获取模型信息"""
        with patch('src.prome.memory.chroma_vector_db_optimized.chromadb') as mock_chroma, \
             patch('src.prome.memory.chroma_vector_db_optimized.get_model_registry') as mock_registry:
            
            mock_client = MagicMock()
            mock_chroma.PersistentClient.return_value = mock_client
            
            mock_collection = MagicMock()
            mock_collection.count.return_value = 0
            mock_client.get_or_create_collection.return_value = mock_collection
            
            mock_model = MagicMock()
            mock_model.encode.return_value = np.random.rand(1, 384)
            mock_model.get_model_info.return_value = {
                "model_name": "all-MiniLM-L6-v2",
                "quantized": True,
                "precision": "int8",
                "embedding_dim": 384,
                "model_size_mb": 20.5
            }
            
            mock_registry_instance = MagicMock()
            mock_registry_instance.get_model.return_value = mock_model
            mock_registry.return_value = mock_registry_instance
            
            from src.prome.memory.chroma_vector_db_optimized import ChromaVectorDBOptimized
            
            db = ChromaVectorDBOptimized(
                persist_directory=temp_dir,
                use_quantized=True
            )
            
            info = db.get_model_info()
            
            assert info["quantized"] == True
            assert info["precision"] == "int8"
    
    def test_benchmark_embedding(self, temp_dir):
        """测试嵌入性能基准"""
        with patch('src.prome.memory.chroma_vector_db_optimized.chromadb') as mock_chroma, \
             patch('src.prome.memory.chroma_vector_db_optimized.get_model_registry') as mock_registry:
            
            mock_client = MagicMock()
            mock_chroma.PersistentClient.return_value = mock_client
            
            mock_collection = MagicMock()
            mock_collection.count.return_value = 0
            mock_client.get_or_create_collection.return_value = mock_collection
            
            mock_model = MagicMock()
            mock_model.encode.return_value = np.random.rand(10, 384)
            mock_model.get_model_info.return_value = {
                "model_name": "all-MiniLM-L6-v2",
                "quantized": True,
                "precision": "int8"
            }
            
            mock_registry_instance = MagicMock()
            mock_registry_instance.get_model.return_value = mock_model
            mock_registry.return_value = mock_registry_instance
            
            from src.prome.memory.chroma_vector_db_optimized import ChromaVectorDBOptimized
            
            db = ChromaVectorDBOptimized(
                persist_directory=temp_dir,
                use_quantized=True
            )
            
            results = db.benchmark_embedding(num_texts=10)
            
            assert "avg_latency_ms" in results
            assert "throughput_texts_per_second" in results


class TestIntegration:
    """集成测试"""
    
    def test_config_integration(self):
        """测试配置集成"""
        from src.prome.core.config import Settings
        
        settings = Settings()
        
        assert hasattr(settings, 'embedding_model')
        assert hasattr(settings, 'use_quantized_embedding')
        assert hasattr(settings, 'quantization_precision')
        
        assert settings.embedding_model == "all-MiniLM-L6-v2"
        assert settings.use_quantized_embedding == True
        assert settings.quantization_precision == "int8"
    
    def test_end_to_end_workflow(self):
        """测试端到端工作流"""
        with patch('sentence_transformers.SentenceTransformer') as mock_st:
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.max_seq_length = 256
            mock_model.encode.return_value = np.random.rand(1, 384)
            mock_model.modules.return_value = []
            mock_st.return_value = mock_model
            
            from src.prome.llm.quantized_embedding import QuantizedEmbeddingModel
            
            QuantizedEmbeddingModel._instances = {}
            
            model = QuantizedEmbeddingModel(
                model_name="all-MiniLM-L6-v2",
                quantized=False
            )
            
            embeddings = model.encode("test text")
            
            assert embeddings is not None
            assert len(embeddings) > 0


def run_tests():
    """运行所有测试"""
    print("=" * 60)
    print("OPT-008 模型量化集成测试")
    print("=" * 60)
    
    pytest_args = [
        __file__,
        "-v",
        "--tb=short"
    ]
    
    return pytest.main(pytest_args)


if __name__ == "__main__":
    sys.exit(run_tests())
