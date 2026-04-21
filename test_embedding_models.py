#!/usr/bin/env python3
"""
PROME 嵌入模型测试脚本
测试本地免费嵌入模型
"""

import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))


def test_sentence_transformers():
    """测试SentenceTransformers本地模型"""
    print("\n" + "=" * 70)
    print("测试 SentenceTransformers 本地模型")
    print("=" * 70)
    
    try:
        from sentence_transformers import SentenceTransformer
        print("✓ sentence-transformers 已安装")
        
        model_names = [
            "all-MiniLM-L6-v2",      # 最小最快，384维
            "all-MiniLM-L12-v2",     # 中等大小，384维
            "paraphrase-MiniLM-L6-v2", # 384维
            "paraphrase-multilingual-MiniLM-L12-v2", # 多语言支持，384维
        ]
        
        for model_name in model_names:
            try:
                print(f"\n测试模型: {model_name}")
                start_time = time.time()
                model = SentenceTransformer(model_name)
                load_time = time.time() - start_time
                
                test_text = "这是一个测试文本"
                start_time = time.time()
                embedding = model.encode(test_text)
                encode_time = time.time() - start_time
                
                print(f"  ✓ 加载成功 (耗时: {load_time:.2f}s)")
                print(f"  ✓ 编码成功 (耗时: {encode_time*1000:.2f}ms)")
                print(f"  ✓ 向量维度: {len(embedding)}")
                
            except Exception as e:
                print(f"  ✗ 模型 {model_name} 加载失败: {str(e)[:100]}")
        
        return True
        
    except ImportError as e:
        print(f"✗ sentence-transformers 未安装: {e}")
        print("  请运行: pip install sentence-transformers")
        return False


def test_chroma_default_embedding():
    """测试ChromaDB默认嵌入函数"""
    print("\n" + "=" * 70)
    print("测试 ChromaDB 默认嵌入函数")
    print("=" * 70)
    
    try:
        from chromadb.utils import embedding_functions
        
        print("✓ ChromaDB 嵌入函数可用")
        
        default_ef = embedding_functions.DefaultEmbeddingFunction()
        print("✓ DefaultEmbeddingFunction 初始化成功")
        
        test_texts = ["这是测试文本1", "这是测试文本2"]
        start_time = time.time()
        embeddings = default_ef(test_texts)
        encode_time = time.time() - start_time
        
        print(f"✓ 编码成功 (耗时: {encode_time*1000:.2f}ms)")
        print(f"  向量维度: {len(embeddings[0])}")
        
        return True
        
    except Exception as e:
        print(f"✗ ChromaDB 默认嵌入函数测试失败: {e}")
        return False


def test_quantized_embedding():
    """测试量化嵌入模型"""
    print("\n" + "=" * 70)
    print("测试量化嵌入模型")
    print("=" * 70)
    
    try:
        from prome.llm.quantized_embedding import QuantizedEmbeddingModel, get_model_registry
        
        print("✓ 量化嵌入模块导入成功")
        
        precisions = ["int8", "fp16", "fp32"]
        
        for precision in precisions:
            try:
                print(f"\n测试精度: {precision}")
                start_time = time.time()
                model = QuantizedEmbeddingModel(
                    model_name="all-MiniLM-L6-v2",
                    quantized=(precision != "fp32"),
                    precision=precision
                )
                load_time = time.time() - start_time
                
                test_text = "这是一个测试文本"
                start_time = time.time()
                embedding = model.encode(test_text)
                encode_time = time.time() - start_time
                
                model_info = model.get_model_info()
                
                print(f"  ✓ 加载成功 (耗时: {load_time:.2f}s)")
                print(f"  ✓ 编码成功 (耗时: {encode_time*1000:.2f}ms)")
                print(f"  ✓ 向量维度: {model_info['embedding_dim']}")
                print(f"  ✓ 模型大小: {model_info['model_size_mb']:.2f} MB")
                
            except Exception as e:
                print(f"  ✗ 精度 {precision} 测试失败: {str(e)[:100]}")
        
        registry = get_model_registry()
        stats = registry.get_stats()
        print(f"\n模型注册表统计:")
        print(f"  总请求: {stats['total_requests']}")
        print(f"  缓存命中: {stats['cache_hits']}")
        print(f"  命中率: {stats['cache_hit_rate']*100:.1f}%")
        
        return True
        
    except Exception as e:
        print(f"✗ 量化嵌入模型测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_chroma_vector_db():
    """测试ChromaDB向量数据库"""
    print("\n" + "=" * 70)
    print("测试 ChromaDB 向量数据库")
    print("=" * 70)
    
    try:
        from prome.memory.chroma_vector_db import ChromaVectorDB
        
        print("✓ ChromaVectorDB 模块导入成功")
        
        db = ChromaVectorDB(persist_directory="data/test_chroma_db")
        print("✓ ChromaVectorDB 初始化成功")
        
        stats = db.get_error_statistics()
        print(f"✓ 统计信息: {stats}")
        
        test_text = "这是一个测试查询"
        start_time = time.time()
        results = db.retrieve_similar_errors(test_text, n_results=3)
        query_time = time.time() - start_time
        
        print(f"✓ 查询成功 (耗时: {query_time*1000:.2f}ms)")
        print(f"  返回结果: {len(results)} 条")
        
        return True
        
    except Exception as e:
        print(f"✗ ChromaDB 向量数据库测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_optimized_chroma_db():
    """测试优化版ChromaDB"""
    print("\n" + "=" * 70)
    print("测试优化版 ChromaDB (量化嵌入)")
    print("=" * 70)
    
    try:
        from prome.memory.chroma_vector_db_optimized import ChromaVectorDBOptimized
        
        print("✓ ChromaVectorDBOptimized 模块导入成功")
        
        db = ChromaVectorDBOptimized(
            persist_directory="data/test_chroma_db_optimized",
            embedding_model="all-MiniLM-L6-v2",
            use_quantized=True,
            quantization_precision="int8"
        )
        print("✓ ChromaVectorDBOptimized 初始化成功")
        
        model_info = db.get_model_info()
        print(f"✓ 嵌入模型信息:")
        print(f"  模型名称: {model_info['model_name']}")
        print(f"  量化: {model_info['quantized']}")
        print(f"  精度: {model_info['precision']}")
        
        benchmark = db.benchmark_embedding(num_texts=10, text_length=20)
        print(f"\n✓ 性能基准测试:")
        print(f"  平均延迟: {benchmark['avg_latency_ms']:.2f}ms")
        print(f"  吞吐量: {benchmark['throughput_texts_per_second']:.2f} texts/s")
        
        return True
        
    except Exception as e:
        print(f"✗ 优化版 ChromaDB 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_embedding_comparison():
    """比较不同嵌入方法的性能"""
    print("\n" + "=" * 70)
    print("嵌入方法性能对比")
    print("=" * 70)
    
    test_texts = [
        "这是一个测试文本",
        "人工智能正在改变世界",
        "机器学习是人工智能的重要分支",
        "深度学习模型需要大量数据训练",
        "自然语言处理技术发展迅速"
    ]
    
    results = {}
    
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        
        start = time.time()
        embeddings = model.encode(test_texts)
        results["SentenceTransformers"] = {
            "time_ms": (time.time() - start) * 1000 / len(test_texts),
            "dim": len(embeddings[0])
        }
    except Exception as e:
        print(f"SentenceTransformers 测试失败: {e}")
    
    try:
        from prome.llm.quantized_embedding import QuantizedEmbeddingModel
        model = QuantizedEmbeddingModel(quantized=True, precision="int8")
        
        start = time.time()
        embeddings = model.encode(test_texts)
        results["量化INT8"] = {
            "time_ms": (time.time() - start) * 1000 / len(test_texts),
            "dim": len(embeddings[0])
        }
    except Exception as e:
        print(f"量化模型测试失败: {e}")
    
    try:
        from chromadb.utils import embedding_functions
        ef = embedding_functions.DefaultEmbeddingFunction()
        
        start = time.time()
        embeddings = ef(test_texts)
        results["ChromaDB默认"] = {
            "time_ms": (time.time() - start) * 1000 / len(test_texts),
            "dim": len(embeddings[0])
        }
    except Exception as e:
        print(f"ChromaDB默认测试失败: {e}")
    
    print("\n性能对比结果:")
    print("-" * 50)
    print(f"{'方法':<20} {'平均延迟(ms)':<15} {'向量维度':<10}")
    print("-" * 50)
    for name, data in results.items():
        print(f"{name:<20} {data['time_ms']:<15.2f} {data['dim']:<10}")
    
    return len(results) > 0


def main():
    print("=" * 70)
    print("PROME 嵌入模型全面测试")
    print("=" * 70)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = {}
    
    results['sentence_transformers'] = test_sentence_transformers()
    results['chroma_default'] = test_chroma_default_embedding()
    results['quantized_embedding'] = test_quantized_embedding()
    results['chroma_vector_db'] = test_chroma_vector_db()
    results['optimized_chroma'] = test_optimized_chroma_db()
    results['comparison'] = test_embedding_comparison()
    
    print("\n" + "=" * 70)
    print("测试汇总")
    print("=" * 70)
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    for name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"  {name:25} {status}")
    
    print("-" * 70)
    print(f"总计: {passed}/{total} 通过 ({passed/total*100:.1f}%)")
    
    print("\n" + "=" * 70)
    print("推荐的免费嵌入模型配置")
    print("=" * 70)
    print("""
方案1: 使用本地 SentenceTransformers (推荐)
  - 模型: all-MiniLM-L6-v2
  - 维度: 384
  - 大小: ~80MB
  - 优点: 完全免费，离线可用，速度快
  - 配置: embedding_model=all-MiniLM-L6-v2

方案2: 使用量化嵌入模型 (更高效)
  - 模型: all-MiniLM-L6-v2 (INT8量化)
  - 维度: 384
  - 大小: ~20MB
  - 优点: 内存占用更小，推理更快
  - 配置: use_quantized_embedding=true, quantization_precision=int8

方案3: ChromaDB 默认嵌入函数
  - 维度: 384
  - 优点: 无需额外依赖
  - 缺点: 性能较低
""")


if __name__ == "__main__":
    main()
