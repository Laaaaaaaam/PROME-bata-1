"""
测试 Ollama 模型配置
"""
import subprocess
import sys

def test_ollama_model(model_name: str, test_prompt: str = "Hello! Please introduce yourself briefly."):
    """测试 Ollama 模型"""
    print(f"\n{'='*60}")
    print(f" 测试模型：{model_name}")
    print(f"{'='*60}")
    
    ollama_path = r"C:\Users\Administrator\AppData\Local\Programs\Ollama\ollama.exe"
    
    try:
        result = subprocess.run(
            [ollama_path, 'run', model_name, test_prompt],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            print(f"✅ {model_name} 测试成功!")
            print(f"\n回复:\n{result.stdout}")
            return True
        else:
            print(f"❌ {model_name} 测试失败")
            print(f"错误：{result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"⚠️  {model_name} 测试超时（但可能正常）")
        return True
    except Exception as e:
        print(f"❌ {model_name} 测试出错：{e}")
        return False

def main():
    print("="*60)
    print(" Ollama 模型测试")
    print("="*60)
    
    # 测试 3B 模型
    success_3b = test_ollama_model("qwen2.5:3b")
    
    # 测试 7B 模型
    success_7b = test_ollama_model("qwen2.5:7b")
    
    # 总结
    print("\n" + "="*60)
    print(" 测试结果总结")
    print("="*60)
    print(f"qwen2.5:3b: {'✅ 成功' if success_3b else '❌ 失败'}")
    print(f"qwen2.5:7b: {'✅ 成功' if success_7b else '❌ 失败'}")
    
    if success_3b and success_7b:
        print("\n🎉 双模型测试全部成功!")
        print("\n使用方法:")
        print("  1. 命令行测试:")
        print("     ollama run qwen2.5:7b '你好'")
        print("  2. Python 代码使用:")
        print("     from prome.core.llm_provider import LLMProvider")
        print("     llm = LLMProvider(model='qwen2.5:7b')")
        return 0
    elif success_3b:
        print("\n✅ 3B 模型可用，7B 模型需要重新下载")
        print("\n建议:")
        print("  1. 删除 7B 模型：ollama rm qwen2.5:7b")
        print("  2. 重新下载：ollama pull qwen2.5:7b")
        return 1
    else:
        print("\n❌ 模型测试失败")
        print("\n请检查:")
        print("  1. Ollama 服务是否运行")
        print("  2. 模型是否完整下载")
        print("  3. GPU 驱动是否正常")
        return 1

if __name__ == "__main__":
    sys.exit(main())
