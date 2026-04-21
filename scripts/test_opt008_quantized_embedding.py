"""
OPT-008 模型量化单元测试
"""
import sys
import os
import time
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import numpy as np


class TestQuantizedEmbeddingModel:
    """量化嵌入模型测试"""
    
    def test_model_initialization_fp32(self):
        """测试FP32模型初始化"""
        with patch('sentence_transformers.SentenceTransformer') as mock_st:
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.max_seq_length = 256
            mock_st.return_value = mock_model
            
            from src.prome.llm.quantized_embedding import QuantizedEmbeddingModel
            
            QuantizedEmbeddingModel._instances = {}
            
            model = QuantizedEmbeddingModel(
                model_name="all-MiniLM-L6-v2",
                quantized=False,
                precision="fp32"
            )
            
            assert model.model_name == "all-MiniLM-L6-v2"
            assert model.quantized == False
            assert model.precision == "fp32"
    
    def test_model_initialization_int8(self):
        """测试INT8模型初始化"""
        with patch('sentence_transformers.SentenceTransformer') as mock_st, \
             patch('torch.quantization.quantize_dynamic') as mock_quantize:
            
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.max_seq_length = 256
            mock_model.__getitem__ = lambda self, idx: MagicMock(auto_model=MagicMock())
            mock_st.return_value = mock_model
            
            mock_quantized = MagicMock()
            mock_quantize.return_value = mock_quantized
            
            from src.prome.llm.quantized_embedding import QuantizedEmbeddingModel
            
            QuantizedEmbeddingModel._instances = {}
            
            model = QuantizedEmbeddingModel(
                model_name="all-MiniLM-L6-v2",
                quantized=True,
                precision="int8"
            )
            
            assert model.quantized == True
            assert model.precision == "int8"
    
    def test_encode_single_text(self):
        """测试单文本编码"""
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
    
    def test_encode_batch_texts(self):
        """测试批量文本编码"""
        with patch('sentence_transformers.SentenceTransformer') as mock_st:
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.max_seq_length = 256
            mock_model.encode.return_value = np.random.rand(10, 384)
            mock_model.modules.return_value = []
            mock_st.return_value = mock_model
            
            from src.prome.llm.quantized_embedding import QuantizedEmbeddingModel
            
            QuantizedEmbeddingModel._instances = {}
            
            model = QuantizedEmbeddingModel(
                model_name="all-MiniLM-L6-v2",
                quantized=False
            )
            
            texts = ["text " + str(i) for i in range(10)]
            embeddings = model.encode(texts)
            
            assert embeddings is not None
            assert len(embeddings) == 10
    
    def test_get_model_info(self):
        """测试获取模型信息"""
        with patch('sentence_transformers.SentenceTransformer') as mock_st:
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.max_seq_length = 256
            mock_model.modules.return_value = []
            mock_st.return_value = mock_model
            
            from src.prome.llm.quantized_embedding import QuantizedEmbeddingModel
            
            QuantizedEmbeddingModel._instances = {}
            
            model = QuantizedEmbeddingModel(
                model_name="all-MiniLM-L6-v2",
                quantized=False
            )
            
            info = model.get_model_info()
            
            assert "model_name" in info
            assert "quantized" in info
            assert "precision" in info
            assert "embedding_dim" in info
            assert info["model_name"] == "all-MiniLM-L6-v2"
    
    def test_similarity_calculation(self):
        """测试相似度计算"""
        with patch('sentence_transformers.SentenceTransformer') as mock_st:
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.max_seq_length = 256
            
            def mock_encode_fn(texts, **kwargs):
                if isinstance(texts, list):
                    return np.random.rand(len(texts), 384)
                return np.random.rand(1, 384)
            
            mock_model.encode = mock_encode_fn
            mock_model.modules.return_value = []
            mock_st.return_value = mock_model
            
            from src.prome.llm.quantized_embedding import QuantizedEmbeddingModel
            
            QuantizedEmbeddingModel._instances = {}
            
            model = QuantizedEmbeddingModel(
                model_name="all-MiniLM-L6-v2",
                quantized=False
            )
            
            similarity = model.similarity("text1", "text2")
            
            assert 0 <= similarity <= 1
    
    def test_singleton_pattern(self):
        """测试单例模式"""
        with patch('sentence_transformers.SentenceTransformer') as mock_st:
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.max_seq_length = 256
            mock_model.modules.return_value = []
            mock_st.return_value = mock_model
            
            from src.prome.llm.quantized_embedding import QuantizedEmbeddingModel
            
            QuantizedEmbeddingModel._instances = {}
            
            model1 = QuantizedEmbeddingModel(
                model_name="all-MiniLM-L6-v2",
                quantized=False
            )
            model2 = QuantizedEmbeddingModel(
                model_name="all-MiniLM-L6-v2",
                quantized=False
            )
            
            assert model1 is model2


class TestModelRegistry:
    """模型注册表测试"""
    
    def test_registry_singleton(self):
        """测试注册表单例"""
        from src.prome.llm.quantized_embedding import ModelRegistry
        
        ModelRegistry._instance = None
        
        registry1 = ModelRegistry()
        registry2 = ModelRegistry()
        
        assert registry1 is registry2
    
    def test_get_model(self):
        """测试获取模型"""
        with patch('sentence_transformers.SentenceTransformer') as mock_st:
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.max_seq_length = 256
            mock_model.modules.return_value = []
            mock_st.return_value = mock_model
            
            from src.prome.llm.quantized_embedding import ModelRegistry, QuantizedEmbeddingModel
            
            ModelRegistry._instance = None
            QuantizedEmbeddingModel._instances = {}
            
            registry = ModelRegistry()
            model = registry.get_model(
                model_name="all-MiniLM-L6-v2",
                quantized=False
            )
            
            assert model is not None
            assert isinstance(model, QuantizedEmbeddingModel)
    
    def test_cache_hit(self):
        """测试缓存命中"""
        with patch('sentence_transformers.SentenceTransformer') as mock_st:
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension.return_value = 384
            mock_model.max_seq_length = 256
            mock_model.modules.return_value = []
            mock_st.return_value = mock_model
            
            from src.prome.llm.quantized_embedding import ModelRegistry, QuantizedEmbeddingModel
            
            ModelRegistry._instance = None
            QuantizedEmbeddingModel._instances = {}
            
            registry = ModelRegistry()
            
            model1 = registry.get_model(
                model_name="all-MiniLM-L6-v2",
                quantized=False
            )
            model2 = registry.get_model(
                model_name="all-MiniLM-L6-v2",
                quantized=False
            )
            
            stats = registry.get_stats()
            
            assert stats["cache_hits"] > 0
    
    def test_get_stats(self):
        """测试获取统计信息"""
        from src.prome.llm.quantized_embedding import ModelRegistry
        
        ModelRegistry._instance = None
        
        registry = ModelRegistry()
        stats = registry.get_stats()
        
        assert "total_requests" in stats
        assert "cache_hits" in stats
        assert "cache_misses" in stats


class TestQuantizedEmbeddingFunction:
    """量化嵌入函数测试"""
    
    def test_embedding_function_call(self):
        """测试嵌入函数调用"""
        from src.prome.memory.chroma_vector_db_optimized import QuantizedEmbeddingFunction
        
        with patch('src.prome.memory.chroma_vector_db_optimized.get_model_registry') as mock_registry:
            mock_model = MagicMock()
            mock_model.encode.return_value = np.random.rand(3, 384)
            mock_model.get_model_info.return_value = {
                "model_name": "all-MiniLM-L6-v2",
                "quantized": True,
                "precision": "int8"
            }
            
            mock_registry_instance = MagicMock()
            mock_registry_instance.get_model.return_value = mock_model
            mock_registry.return_value = mock_registry_instance
            
            func = QuantizedEmbeddingFunction(
                model_name="all-MiniLM-L6-v2",
                quantized=True,
                precision="int8"
            )
            
            texts = ["text1", "text2", "text3"]
            embeddings = func(texts)
            
            assert embeddings is not None
            assert len(embeddings) == 3


def run_tests():
    """运行所有测试"""
    print("=" * 60)
    print("OPT-008 模型量化单元测试")
    print("=" * 60)
    
    pytest_args = [
        __file__,
        "-v",
        "--tb=short"
    ]
    
    return pytest.main(pytest_args)


if __name__ == "__main__":
    sys.exit(run_tests())
