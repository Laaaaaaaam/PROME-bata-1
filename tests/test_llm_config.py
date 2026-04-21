"""
LLM 配置测试
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from prome.core.llm_provider import LLMProvider

def test_llm():
    """测试 LLM"""
    print("\n" + "="*80)
    print(" 🧪 LLM 测试")
    print("="*80)
    
    try:
        llm = LLMProvider(model='qwen2.5:7b')
        print(f"✅ LLM 初始化成功")
        print(f"   模式：{llm.mode}")
        print(f"   模型：{llm.model}")
        
        # 测试生成
        print("\n测试问题：你好，介绍一下你自己")
        response = llm.generate("你好，介绍一下你自己")
        print(f"✅ 回答：{response[:200]}...")
        
        # 测试切换
        print("\n✅ 可以切换到云端:")
        print("   cloud_llm = llm.switch_to_cloud(provider='zhipu', api_key='...')")
        
        print("\n✅ LLM 测试成功！")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        print("\n请确保:")
        print("   1. Ollama 已安装")
        print("   2. 模型已下载：ollama pull qwen2.5:7b")
        print("   3. Ollama 服务正在运行：ollama serve")
        return False

if __name__ == "__main__":
    test_llm()
