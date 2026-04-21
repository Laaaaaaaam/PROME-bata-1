"""测试多模型配置"""
import sys
sys.path.insert(0, 'e:\\PROME')

from src.prome.llm.provider import LLMProvider
from src.prome.core.config import settings

print("=" * 60)
print("PROME多模型配置测试")
print("=" * 60)

print("\n1. 配置信息:")
print(f"  主决策模型: {settings.llm_model}")
print(f"  视觉模型: {settings.llm_vision_model}")
print(f"  思考模型: {settings.llm_thinking_model}")
print(f"  代码模型: {settings.llm_code_model}")
print(f"  嵌入模型: {settings.embedding_model}")

print("\n2. 初始化LLM Provider...")
try:
    llm = LLMProvider()
    print("  ✅ LLM Provider初始化成功")
    print(f"  主模型: {llm.model}")
    print(f"  视觉模型: {llm.vision_model}")
    print(f"  思考模型: {llm.thinking_model}")
    print(f"  代码模型: {llm.code_model}")
except Exception as e:
    print(f"  ❌ 初始化失败: {e}")
    sys.exit(1)

print("\n3. 测试主决策模型...")
try:
    response = llm.generate("你好，请简单介绍一下你自己。", max_tokens=100)
    print(f"  ✅ 主决策模型响应: {response[:50]}...")
except Exception as e:
    print(f"  ❌ 主决策模型测试失败: {e}")

print("\n4. 测试向量嵌入...")
try:
    embedding = llm.embed("测试文本")
    print(f"  ✅ 向量嵌入成功，维度: {len(embedding)}")
except Exception as e:
    print(f"  ❌ 向量嵌入测试失败: {e}")

print("\n" + "=" * 60)
print("测试完成!")
print("=" * 60)

print("\n使用说明:")
print("1. 主决策: llm.generate(prompt)")
print("2. 视觉分析: llm.generate_with_vision(prompt, image_base64=...)")
print("3. 深度思考: llm.generate_thinking(prompt)")
print("4. 代码生成: llm.generate_code(prompt)")
print("5. 向量嵌入: llm.embed(text)")
