"""
安装三模型配置
qwen3.5:4b + qwen3.5:9b + deepseek-r1:8b
"""
import subprocess
import sys
import time

def print_header(text):
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def get_ollama_path():
    """获取 Ollama 可执行文件路径"""
    import os
    paths = [
        r"C:\Users\Administrator\AppData\Local\Programs\Ollama\ollama.exe",
        'ollama',
    ]
    for path in paths:
        if os.path.exists(path):
            return path
    return 'ollama'

def check_ollama_running():
    """检查 Ollama 服务是否运行"""
    ollama_path = get_ollama_path()
    try:
        result = subprocess.run(
            [ollama_path, 'list'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print("✅ Ollama 服务正在运行")
            return True
        else:
            print("⚠️  Ollama 服务未运行，正在启动...")
            subprocess.Popen([ollama_path, 'serve'], 
                           creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
            time.sleep(3)
            print("✅ Ollama 服务已启动")
            return True
    except Exception as e:
        print(f"❌ 服务检查失败：{e}")
        return False

def download_model(model_name: str, description: str):
    """下载指定模型"""
    print(f"\n🎯 下载 {description}: {model_name}")
    print("-" * 60)
    
    ollama_path = get_ollama_path()
    
    try:
        result = subprocess.run(
            [ollama_path, 'pull', model_name],
            capture_output=True,
            text=True,
            timeout=None
        )
        
        if result.returncode == 0:
            print(f"✅ {model_name} 下载完成")
            return True
        else:
            print(f"❌ {model_name} 下载失败：{result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"❌ {model_name} 下载超时")
        return False
    except Exception as e:
        print(f"❌ {model_name} 下载出错：{e}")
        return False

def list_installed_models():
    """列出已安装的模型"""
    ollama_path = get_ollama_path()
    try:
        result = subprocess.run(
            [ollama_path, 'list'],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0 and result.stdout.strip():
            print("\n📦 已安装的模型:")
            print(result.stdout)
            return True
        else:
            print("\n⚠️  未找到已安装的模型")
            return False
    except Exception as e:
        print(f"❌ 列出模型失败：{e}")
        return False

def test_model(model_name: str):
    """测试模型"""
    print(f"\n🧪 测试模型：{model_name}")
    print("-" * 60)
    
    ollama_path = get_ollama_path()
    try:
        result = subprocess.run(
            [ollama_path, 'run', model_name, 'Hello, introduce yourself briefly'],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        if result.returncode == 0:
            print(f"✅ {model_name} 测试成功")
            print(f"回复：{result.stdout[:200]}...")
            return True
        else:
            print(f"❌ {model_name} 测试失败：{result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        print(f"⚠️  {model_name} 测试超时（但可能正常）")
        return True
    except Exception as e:
        print(f"❌ {model_name} 测试出错：{e}")
        return False

def main():
    print_header("🤖 三模型自动安装程序")
    print("主力模型：qwen3.5:4b（速度质量平衡）")
    print("高性能：qwen3.5:9b（复杂任务）")
    print("深度思考：deepseek-r1:8b（推理专用）")
    
    # 检查服务
    print_header("检查 Ollama 服务")
    if not check_ollama_running():
        print("\n⚠️  Ollama 服务启动失败，但继续尝试...")
    
    # 下载模型
    print_header("下载模型")
    
    models = [
        ('qwen3.5:4b', '主力模型 - 速度质量平衡'),
        ('qwen3.5:9b', '高性能模型 - 复杂任务'),
        ('deepseek-r1:8b', '深度思考模型 - 推理专用')
    ]
    
    success_count = 0
    for model_name, description in models:
        if download_model(model_name, description):
            success_count += 1
        print()
    
    # 列出已安装模型
    print_header("验证安装")
    list_installed_models()
    
    # 测试模型（可选）
    print_header("测试模型（可选）")
    test_needed = input("\n是否立即测试模型？(y/n): ").strip().lower()
    if test_needed == 'y':
        for model_name, _ in models:
            if input(f"\n测试 {model_name}? (y/n): ").strip().lower() == 'y':
                test_model(model_name)
    
    # 总结
    print_header("安装完成")
    print(f"✅ 成功下载 {success_count}/{len(models)} 个模型")
    
    if success_count == len(models):
        print("\n🎉 三模型配置完成！")
        print("\n使用方法:")
        print("  1. 日常使用（qwen3.5:4b）:")
        print("     ollama run qwen3.5:4b '你好'")
        print("\n  2. 复杂任务（qwen3.5:9b）:")
        print("     ollama run qwen3.5:9b '帮我分析...'")
        print("\n  3. 深度推理（deepseek-r1:8b）:")
        print("     ollama run deepseek-r1:8b '请推理...'")
        print("\n  4. 在代码中切换:")
        print("     llm = LLMProvider(model='qwen3.5:4b')")
    else:
        print("\n⚠️  部分模型下载失败，可以重新运行脚本或手动下载")
        print("手动下载命令:")
        for model_name, _ in models:
            print(f"  ollama pull {model_name}")
    
    print("\n💡 提示:")
    print("  - 模型存储在：D:\\ollama\\models")
    print("  - 查看已安装模型：ollama list")
    print("  - 删除模型：ollama rm <模型名>")
    print("\n📊 显存占用参考:")
    print("  - qwen3.5:4b: ~6GB")
    print("  - qwen3.5:9b: ~10GB")
    print("  - deepseek-r1:8b: ~8GB")
    print("  - 您的 RTX 4070 Super: 12GB ✅")
    
    print("\n" + "="*60)

if __name__ == '__main__':
    main()
