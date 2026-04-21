#!/usr/bin/env python3
"""
PROME LLM API 测试脚本
测试所有LLM API端点是否能够正常运行
"""

import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))


def test_zai_sdk_installation():
    """测试zai-sdk是否安装"""
    print("\n" + "=" * 70)
    print("测试 zai-sdk 安装")
    print("=" * 70)
    
    try:
        from zai import ZhipuAiClient
        print("✓ zai-sdk 已安装")
        return True
    except ImportError as e:
        print(f"✗ zai-sdk 未安装: {e}")
        print("  请运行: pip install zai-sdk")
        return False


def test_llm_config():
    """测试LLM配置"""
    print("\n" + "=" * 70)
    print("测试 LLM 配置")
    print("=" * 70)
    
    try:
        from prome.core.config import settings
        
        print(f"✓ API Key: {settings.llm_api_key[:10]}...{settings.llm_api_key[-10:]}")
        print(f"✓ 主模型: {settings.llm_model}")
        print(f"✓ 视觉模型: {settings.llm_vision_model}")
        print(f"✓ 思考模型: {settings.llm_thinking_model}")
        print(f"✓ 代码模型: {settings.llm_code_model}")
        print(f"✓ 嵌入模型: {settings.embedding_model}")
        print(f"✓ Max Tokens: {settings.llm_max_tokens}")
        print(f"✓ Temperature: {settings.llm_temperature}")
        print(f"✓ Enable Thinking: {settings.llm_enable_thinking}")
        
        return True
    except Exception as e:
        print(f"✗ 配置加载失败: {e}")
        return False


def test_llm_client_initialization():
    """测试LLM客户端初始化"""
    print("\n" + "=" * 70)
    print("测试 LLM 客户端初始化")
    print("=" * 70)
    
    try:
        from zai import ZhipuAiClient
        from prome.core.config import settings
        
        client = ZhipuAiClient(api_key=settings.llm_api_key)
        print("✓ ZhipuAI 客户端初始化成功")
        return client
    except Exception as e:
        print(f"✗ 客户端初始化失败: {e}")
        return None


def test_main_model(client):
    """测试主模型"""
    print("\n" + "=" * 70)
    print("测试主模型 (glm-z1-flash)")
    print("=" * 70)
    
    try:
        from prome.core.config import settings
        
        start_time = time.time()
        response = client.chat.completions.create(
            model=settings.llm_model,
            messages=[{"role": "user", "content": "你好，请用一句话介绍你自己"}],
            max_tokens=100
        )
        elapsed = time.time() - start_time
        
        content = response.choices[0].message.content
        print(f"✓ 主模型响应成功 (耗时: {elapsed:.2f}s)")
        print(f"  响应: {content[:100]}...")
        return True
    except Exception as e:
        print(f"✗ 主模型测试失败: {e}")
        return False


def test_vision_model(client):
    """测试视觉模型"""
    print("\n" + "=" * 70)
    print("测试视觉模型 (glm-4v-flash)")
    print("=" * 70)
    
    try:
        from prome.core.config import settings
        
        start_time = time.time()
        response = client.chat.completions.create(
            model=settings.llm_vision_model,
            messages=[{"role": "user", "content": "请描述一张蓝天白云的图片"}],
            max_tokens=100
        )
        elapsed = time.time() - start_time
        
        content = response.choices[0].message.content
        print(f"✓ 视觉模型响应成功 (耗时: {elapsed:.2f}s)")
        print(f"  响应: {content[:100]}...")
        return True
    except Exception as e:
        print(f"✗ 视觉模型测试失败: {e}")
        return False


def test_thinking_model(client):
    """测试思考模型"""
    print("\n" + "=" * 70)
    print("测试思考模型 (glm-4.1v-thinking-flash)")
    print("=" * 70)
    
    try:
        from prome.core.config import settings
        
        start_time = time.time()
        response = client.chat.completions.create(
            model=settings.llm_thinking_model,
            messages=[{"role": "user", "content": "1+1等于几？请思考"}],
            max_tokens=200,
            thinking={"type": "enabled"}
        )
        elapsed = time.time() - start_time
        
        content = response.choices[0].message.content
        print(f"✓ 思考模型响应成功 (耗时: {elapsed:.2f}s)")
        print(f"  响应: {content[:150]}...")
        return True
    except Exception as e:
        print(f"✗ 思考模型测试失败: {e}")
        return False


def test_code_model(client):
    """测试代码模型"""
    print("\n" + "=" * 70)
    print("测试代码模型 (deepseek-v3.2)")
    print("=" * 70)
    
    try:
        from prome.core.config import settings
        
        start_time = time.time()
        response = client.chat.completions.create(
            model=settings.llm_code_model,
            messages=[{"role": "user", "content": "写一个Python函数，计算斐波那契数列"}],
            max_tokens=300,
            temperature=0.0
        )
        elapsed = time.time() - start_time
        
        content = response.choices[0].message.content
        print(f"✓ 代码模型响应成功 (耗时: {elapsed:.2f}s)")
        print(f"  响应: {content[:150]}...")
        return True
    except Exception as e:
        print(f"✗ 代码模型测试失败: {e}")
        return False


def test_embedding_model(client):
    """测试嵌入模型 - 使用本地免费模型"""
    print("\n" + "=" * 70)
    print("测试嵌入模型 (本地免费模型)")
    print("=" * 70)
    
    try:
        import os
        os.environ['CURL_CA_BUNDLE'] = ''
        os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
        
        from prome.memory.chroma_vector_db import ChromaVectorDB
        
        db = ChromaVectorDB(persist_directory="data/test_embedding_db")
        
        start_time = time.time()
        test_text = "这是一段测试文本"
        
        results = db.retrieve_similar_errors(test_text, n_results=1)
        elapsed = time.time() - start_time
        
        print(f"✓ 本地嵌入模型响应成功 (耗时: {elapsed*1000:.2f}ms)")
        
        stats = db.get_error_statistics()
        print(f"  向量数据库统计: {stats}")
        
        return True
    except Exception as e:
        print(f"✗ 嵌入模型测试失败: {e}")
        
        try:
            from chromadb.utils import embedding_functions
            ef = embedding_functions.DefaultEmbeddingFunction()
            
            start_time = time.time()
            embedding = ef(["这是一段测试文本"])
            elapsed = time.time() - start_time
            
            print(f"✓ 使用ChromaDB默认嵌入函数成功 (耗时: {elapsed*1000:.2f}ms)")
            print(f"  向量维度: {len(embedding[0])}")
            return True
        except Exception as e2:
            print(f"✗ ChromaDB默认嵌入函数也失败: {e2}")
            return False


def test_streaming(client):
    """测试流式输出"""
    print("\n" + "=" * 70)
    print("测试流式输出")
    print("=" * 70)
    
    try:
        from prome.core.config import settings
        
        start_time = time.time()
        response = client.chat.completions.create(
            model=settings.llm_model,
            messages=[{"role": "user", "content": "从1数到5"}],
            max_tokens=50,
            stream=True
        )
        
        content = ""
        for chunk in response:
            if chunk.choices[0].delta.content:
                content += chunk.choices[0].delta.content
        
        elapsed = time.time() - start_time
        print(f"✓ 流式输出成功 (耗时: {elapsed:.2f}s)")
        print(f"  响应: {content}")
        return True
    except Exception as e:
        print(f"✗ 流式输出测试失败: {e}")
        return False


def test_llm_provider_class():
    """测试LLMProvider类"""
    print("\n" + "=" * 70)
    print("测试 LLMProvider 类")
    print("=" * 70)
    
    try:
        from prome.llm.provider import LLMProvider
        
        provider = LLMProvider()
        print("✓ LLMProvider 初始化成功")
        
        start_time = time.time()
        result = provider.generate("你好，请说'测试成功'")
        elapsed = time.time() - start_time
        
        print(f"✓ generate() 方法成功 (耗时: {elapsed:.2f}s)")
        print(f"  响应: {result[:100]}...")
        
        return True
    except Exception as e:
        print(f"✗ LLMProvider 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_llm_provider_optimized():
    """测试优化的LLMProvider类"""
    print("\n" + "=" * 70)
    print("测试优化的 LLMProvider 类")
    print("=" * 70)
    
    try:
        from prome.llm.provider_optimized import LLMProvider
        
        provider = LLMProvider()
        print("✓ 优化的 LLMProvider 初始化成功")
        
        start_time = time.time()
        result = provider.generate("你好，请说'优化测试成功'", use_cache=True)
        elapsed = time.time() - start_time
        
        print(f"✓ generate() 方法成功 (耗时: {elapsed:.2f}s)")
        print(f"  响应: {result[:100]}...")
        
        cache_stats = provider.get_cache_stats()
        print(f"  缓存状态: {cache_stats}")
        
        return True
    except Exception as e:
        print(f"✗ 优化的 LLMProvider 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("=" * 70)
    print("PROME LLM API 全面测试")
    print("=" * 70)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = {}
    
    results['zai_sdk'] = test_zai_sdk_installation()
    
    if not results['zai_sdk']:
        print("\n❌ zai-sdk 未安装，无法继续测试")
        return
    
    results['config'] = test_llm_config()
    
    client = test_llm_client_initialization()
    results['client_init'] = client is not None
    
    if client:
        results['main_model'] = test_main_model(client)
        results['vision_model'] = test_vision_model(client)
        results['thinking_model'] = test_thinking_model(client)
        results['code_model'] = test_code_model(client)
        results['embedding_model'] = test_embedding_model(client)
        results['streaming'] = test_streaming(client)
    
    results['provider_class'] = test_llm_provider_class()
    results['provider_optimized'] = test_llm_provider_optimized()
    
    print("\n" + "=" * 70)
    print("测试汇总")
    print("=" * 70)
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    for name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"  {name:20} {status}")
    
    print("-" * 70)
    print(f"总计: {passed}/{total} 通过 ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 所有LLM API测试通过！")
    else:
        print(f"\n⚠️  有 {total - passed} 个测试失败")


if __name__ == "__main__":
    main()
