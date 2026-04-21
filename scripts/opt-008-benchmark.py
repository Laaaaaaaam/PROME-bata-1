"""
OPT-008 模型量化性能基准测试

测试量化模型与标准模型的性能对比
"""
import sys
import os
import time
import json
import string
import random
import tracemalloc
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np


def generate_random_text(length: int = 50) -> str:
    """生成随机测试文本"""
    words = [''.join(random.choices(string.ascii_lowercase, k=random.randint(3, 10)))
            for _ in range(length)]
    return ' '.join(words)


def generate_test_texts(count: int, text_length: int = 50) -> list:
    """生成测试文本列表"""
    return [generate_random_text(text_length) for _ in range(count)]


def benchmark_model(model, texts: list, batch_size: int = 32) -> dict:
    """对模型进行基准测试"""
    single_times = []
    
    for text in texts[:10]:
        start = time.time()
        model.encode(text)
        single_times.append(time.time() - start)
    
    start_time = time.time()
    embeddings = model.encode(texts, batch_size=batch_size)
    total_time = time.time() - start_time
    
    return {
        "total_texts": len(texts),
        "total_time_seconds": round(total_time, 3),
        "avg_latency_ms": round(total_time / len(texts) * 1000, 3),
        "throughput_texts_per_second": round(len(texts) / total_time, 2),
        "single_text_avg_ms": round(np.mean(single_times) * 1000, 3),
        "single_text_min_ms": round(min(single_times) * 1000, 3),
        "single_text_max_ms": round(max(single_times) * 1000, 3),
        "embedding_dim": embeddings.shape[1] if len(embeddings) > 0 else 0,
        "embedding_shape": list(embeddings.shape)
    }


def measure_memory_usage(model, texts: list) -> dict:
    """测量内存使用"""
    tracemalloc.start()
    
    model.encode(texts[:10])
    
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    return {
        "current_memory_mb": round(current / (1024 * 1024), 2),
        "peak_memory_mb": round(peak / (1024 * 1024), 2)
    }


def calculate_similarity_preservation(fp32_model, quantized_model, texts: list) -> dict:
    """计算相似度保持率"""
    fp32_embeddings = fp32_model.encode(texts)
    quantized_embeddings = quantized_model.encode(texts)
    
    similarities = []
    for i in range(len(texts)):
        fp32_emb = fp32_embeddings[i]
        quant_emb = quantized_embeddings[i]
        
        similarity = np.dot(fp32_emb, quant_emb) / (
            np.linalg.norm(fp32_emb) * np.linalg.norm(quant_emb)
        )
        similarities.append(similarity)
    
    return {
        "avg_similarity": round(float(np.mean(similarities)), 4),
        "min_similarity": round(float(min(similarities)), 4),
        "max_similarity": round(float(max(similarities)), 4),
        "std_similarity": round(float(np.std(similarities)), 4)
    }


def run_benchmark():
    """运行完整基准测试"""
    print("=" * 60)
    print("OPT-008 模型量化性能基准测试")
    print("=" * 60)
    print()
    
    test_texts_100 = generate_test_texts(100)
    test_texts_1000 = generate_test_texts(1000)
    
    results = {
        "test_info": {
            "timestamp": datetime.now().isoformat(),
            "num_texts_100": 100,
            "num_texts_1000": 1000,
            "text_length": 50
        },
        "fp32_model": {},
        "quantized_models": {},
        "comparison": {}
    }
    
    print("阶段 1: 加载FP32标准模型...")
    print("-" * 40)
    
    try:
        from src.prome.llm.quantized_embedding import QuantizedEmbeddingModel
        
        fp32_model = QuantizedEmbeddingModel(
            model_name="all-MiniLM-L6-v2",
            quantized=False,
            precision="fp32"
        )
        
        fp32_info = fp32_model.get_model_info()
        print(f"模型信息: {fp32_info}")
        
        print("\n测试FP32模型性能 (100文本)...")
        fp32_benchmark_100 = benchmark_model(fp32_model, test_texts_100)
        print(f"  平均延迟: {fp32_benchmark_100['avg_latency_ms']:.2f}ms")
        print(f"  吞吐量: {fp32_benchmark_100['throughput_texts_per_second']:.2f} texts/s")
        
        print("\n测试FP32模型性能 (1000文本)...")
        fp32_benchmark_1000 = benchmark_model(fp32_model, test_texts_1000)
        print(f"  平均延迟: {fp32_benchmark_1000['avg_latency_ms']:.2f}ms")
        print(f"  吞吐量: {fp32_benchmark_1000['throughput_texts_per_second']:.2f} texts/s")
        
        print("\n测量FP32模型内存使用...")
        fp32_memory = measure_memory_usage(fp32_model, test_texts_100)
        print(f"  峰值内存: {fp32_memory['peak_memory_mb']:.2f}MB")
        
        results["fp32_model"] = {
            "model_info": fp32_info,
            "benchmark_100": fp32_benchmark_100,
            "benchmark_1000": fp32_benchmark_1000,
            "memory_usage": fp32_memory
        }
        
    except Exception as e:
        print(f"FP32模型测试失败: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    print("\n" + "=" * 60)
    print("阶段 2: 测试量化模型 (INT8)...")
    print("-" * 40)
    
    try:
        int8_model = QuantizedEmbeddingModel(
            model_name="all-MiniLM-L6-v2",
            quantized=True,
            precision="int8"
        )
        
        int8_info = int8_model.get_model_info()
        print(f"模型信息: {int8_info}")
        
        print("\n测试INT8模型性能 (100文本)...")
        int8_benchmark_100 = benchmark_model(int8_model, test_texts_100)
        print(f"  平均延迟: {int8_benchmark_100['avg_latency_ms']:.2f}ms")
        print(f"  吞吐量: {int8_benchmark_100['throughput_texts_per_second']:.2f} texts/s")
        
        print("\n测试INT8模型性能 (1000文本)...")
        int8_benchmark_1000 = benchmark_model(int8_model, test_texts_1000)
        print(f"  平均延迟: {int8_benchmark_1000['avg_latency_ms']:.2f}ms")
        print(f"  吞吐量: {int8_benchmark_1000['throughput_texts_per_second']:.2f} texts/s")
        
        print("\n测量INT8模型内存使用...")
        int8_memory = measure_memory_usage(int8_model, test_texts_100)
        print(f"  峰值内存: {int8_memory['peak_memory_mb']:.2f}MB")
        
        print("\n计算相似度保持率...")
        similarity = calculate_similarity_preservation(fp32_model, int8_model, test_texts_100)
        print(f"  平均相似度: {similarity['avg_similarity']:.4f}")
        
        results["quantized_models"]["int8"] = {
            "model_info": int8_info,
            "benchmark_100": int8_benchmark_100,
            "benchmark_1000": int8_benchmark_1000,
            "memory_usage": int8_memory,
            "similarity_preservation": similarity
        }
        
    except Exception as e:
        print(f"INT8模型测试失败: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("阶段 3: 测试量化模型 (FP16)...")
    print("-" * 40)
    
    try:
        fp16_model = QuantizedEmbeddingModel(
            model_name="all-MiniLM-L6-v2",
            quantized=True,
            precision="fp16"
        )
        
        fp16_info = fp16_model.get_model_info()
        print(f"模型信息: {fp16_info}")
        
        print("\n测试FP16模型性能 (100文本)...")
        fp16_benchmark_100 = benchmark_model(fp16_model, test_texts_100)
        print(f"  平均延迟: {fp16_benchmark_100['avg_latency_ms']:.2f}ms")
        print(f"  吞吐量: {fp16_benchmark_100['throughput_texts_per_second']:.2f} texts/s")
        
        print("\n测试FP16模型性能 (1000文本)...")
        fp16_benchmark_1000 = benchmark_model(fp16_model, test_texts_1000)
        print(f"  平均延迟: {fp16_benchmark_1000['avg_latency_ms']:.2f}ms")
        print(f"  吞吐量: {fp16_benchmark_1000['throughput_texts_per_second']:.2f} texts/s")
        
        print("\n测量FP16模型内存使用...")
        fp16_memory = measure_memory_usage(fp16_model, test_texts_100)
        print(f"  峰值内存: {fp16_memory['peak_memory_mb']:.2f}MB")
        
        print("\n计算相似度保持率...")
        similarity = calculate_similarity_preservation(fp32_model, fp16_model, test_texts_100)
        print(f"  平均相似度: {similarity['avg_similarity']:.4f}")
        
        results["quantized_models"]["fp16"] = {
            "model_info": fp16_info,
            "benchmark_100": fp16_benchmark_100,
            "benchmark_1000": fp16_benchmark_1000,
            "memory_usage": fp16_memory,
            "similarity_preservation": similarity
        }
        
    except Exception as e:
        print(f"FP16模型测试失败: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 60)
    print("阶段 4: 性能对比分析...")
    print("-" * 40)
    
    if "int8" in results["quantized_models"]:
        int8_data = results["quantized_models"]["int8"]
        fp32_data = results["fp32_model"]
        
        latency_improvement = (
            (fp32_data["benchmark_100"]["avg_latency_ms"] - 
             int8_data["benchmark_100"]["avg_latency_ms"]) /
            fp32_data["benchmark_100"]["avg_latency_ms"] * 100
        )
        
        memory_improvement = (
            (fp32_data["memory_usage"]["peak_memory_mb"] - 
             int8_data["memory_usage"]["peak_memory_mb"]) /
            fp32_data["memory_usage"]["peak_memory_mb"] * 100
        )
        
        model_size_reduction = (
            (fp32_data["model_info"]["model_size_mb"] - 
             int8_data["model_info"]["model_size_mb"]) /
            fp32_data["model_info"]["model_size_mb"] * 100
        )
        
        results["comparison"]["int8_vs_fp32"] = {
            "latency_improvement_percent": round(latency_improvement, 2),
            "memory_improvement_percent": round(memory_improvement, 2),
            "model_size_reduction_percent": round(model_size_reduction, 2),
            "similarity_preservation": int8_data["similarity_preservation"]["avg_similarity"]
        }
        
        print(f"\nINT8 vs FP32:")
        print(f"  延迟改进: {latency_improvement:.2f}%")
        print(f"  内存改进: {memory_improvement:.2f}%")
        print(f"  模型大小缩减: {model_size_reduction:.2f}%")
        print(f"  相似度保持: {int8_data['similarity_preservation']['avg_similarity']:.4f}")
    
    if "fp16" in results["quantized_models"]:
        fp16_data = results["quantized_models"]["fp16"]
        fp32_data = results["fp32_model"]
        
        latency_improvement = (
            (fp32_data["benchmark_100"]["avg_latency_ms"] - 
             fp16_data["benchmark_100"]["avg_latency_ms"]) /
            fp32_data["benchmark_100"]["avg_latency_ms"] * 100
        )
        
        memory_improvement = (
            (fp32_data["memory_usage"]["peak_memory_mb"] - 
             fp16_data["memory_usage"]["peak_memory_mb"]) /
            fp32_data["memory_usage"]["peak_memory_mb"] * 100
        )
        
        model_size_reduction = (
            (fp32_data["model_info"]["model_size_mb"] - 
             fp16_data["model_info"]["model_size_mb"]) /
            fp32_data["model_info"]["model_size_mb"] * 100
        )
        
        results["comparison"]["fp16_vs_fp32"] = {
            "latency_improvement_percent": round(latency_improvement, 2),
            "memory_improvement_percent": round(memory_improvement, 2),
            "model_size_reduction_percent": round(model_size_reduction, 2),
            "similarity_preservation": fp16_data["similarity_preservation"]["avg_similarity"]
        }
        
        print(f"\nFP16 vs FP32:")
        print(f"  延迟改进: {latency_improvement:.2f}%")
        print(f"  内存改进: {memory_improvement:.2f}%")
        print(f"  模型大小缩减: {model_size_reduction:.2f}%")
        print(f"  相似度保持: {fp16_data['similarity_preservation']['avg_similarity']:.4f}")
    
    print("\n" + "=" * 60)
    print("基准测试完成!")
    print("=" * 60)
    
    return results


def save_results(results: dict, output_path: str):
    """保存测试结果"""
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n结果已保存到: {output_file}")


def main():
    """主函数"""
    results = run_benchmark()
    
    if results:
        output_path = "docs/optimization/opt-008-benchmark-report.json"
        save_results(results, output_path)
        
        print("\n" + "=" * 60)
        print("测试总结")
        print("=" * 60)
        
        if "int8" in results["quantized_models"]:
            comp = results["comparison"].get("int8_vs_fp32", {})
            print(f"\nINT8量化结果:")
            print(f"  ✓ 延迟改进: {comp.get('latency_improvement_percent', 0):.2f}%")
            print(f"  ✓ 内存改进: {comp.get('memory_improvement_percent', 0):.2f}%")
            print(f"  ✓ 模型大小缩减: {comp.get('model_size_reduction_percent', 0):.2f}%")
            print(f"  ✓ 相似度保持: {comp.get('similarity_preservation', 0):.4f}")
        
        return 0
    
    return 1


if __name__ == "__main__":
    sys.exit(main())
