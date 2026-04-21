"""
测试火山引擎 DeepSeek V3 API
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from prome.llm.provider import LLMProvider

def test_volcengine_api():
    """测试火山引擎 API"""
    print("\n" + "="*80)
    print(" 🧪 火山引擎 DeepSeek V3 API 测试")
    print("="*80)
    
    try:
        # 初始化 Provider
        print("\n【1】初始化 LLMProvider...")
        llm = LLMProvider()
        print(f"✅ 初始化成功")
        print(f"   模型：{llm.model}")
        print(f"   API 地址：{llm.base_url}")
        print(f"   使用火山引擎：{llm._client is not None}")
        
        # 测试简单生成
        print("\n【2】测试文本生成...")
        test_prompt = "你好，请用一句话介绍你自己"
        print(f"   提示：{test_prompt}")
        
        response = llm.generate(test_prompt, timeout=60)
        print(f"✅ 生成成功")
        print(f"   响应：{response[:100]}...")
        
        # 测试较长内容生成
        print("\n【3】测试较长内容生成...")
        long_prompt = "请简要介绍人工智能的发展趋势，不超过 200 字"
        print(f"   提示：{long_prompt}")
        
        response = llm.generate(long_prompt, max_tokens=300, timeout=120)
        print(f"✅ 生成成功")
        print(f"   响应长度：{len(response)} 字符")
        print(f"   响应前 100 字：{response[:100]}...")
        
        print("\n✅ 所有测试通过！火山引擎 API 工作正常")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        print("\n请检查:")
        print("   1. API Key 是否正确配置")
        print("   2. 网络连接是否正常")
        print("   3. 火山引擎 API 服务是否可用")
        return False

if __name__ == "__main__":
    success = test_volcengine_api()
    sys.exit(0 if success else 1)
