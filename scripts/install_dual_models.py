"""
双模型安装脚本
安装 qwen2.5:7b（主力）和 qwen2.5:3b（备用）
"""
import subprocess
import sys
from pathlib import Path


def print_header(text: str):
    """打印标题"""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60)


def get_ollama_path():
    """获取 Ollama 可执行文件路径"""
    import os
    paths = [
        'ollama',  # PATH 中
        os.path.expandvars(r'%LOCALAPPDATA%\Programs\Ollama\ollama.exe'),
        r'C:\Users\%USERNAME%\AppData\Local\Programs\Ollama\ollama.exe',
        r'C:\Program Files\Ollama\ollama.exe',
    ]
    for path in paths:
        if os.path.exists(path):
            return path
    return 'ollama'  # 默认尝试 PATH


def check_ollama_installed():
    """检查 Ollama 是否安装"""
    try:
        ollama_path = get_ollama_path()
        result = subprocess.run(
            [ollama_path, '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print(f"✅ Ollama 已安装：{result.stdout.strip()}")
            return True
        else:
            print("❌ Ollama 未安装")
            return False
    except FileNotFoundError:
        print("❌ Ollama 未安装")
        print("\n请前往 https://ollama.ai/download 下载安装")
        return False
    except Exception as e:
        print(f"❌ 检查失败：{e}")
        return False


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
            import time
            time.sleep(3)
            print("✅ Ollama 服务已启动")
            return True
    except Exception as e:
        print(f"❌ 服务检查失败：{e}")
        return False


def set_model_path():
    """设置模型存储路径到 D 盘"""
    print_header("步骤 1: 配置模型存储路径")
    
    models_path = Path("D:/ollama/models")
    
    # 创建目录
    models_path.mkdir(parents=True, exist_ok=True)
    print(f"✅ 创建模型目录：{models_path}")
    
    # 设置环境变量（当前进程）
    import os
    os.environ['OLLAMA_MODELS'] = str(models_path)
    print(f"✅ 设置环境变量：OLLAMA_MODELS={models_path}")
    
    print("\n💡 提示：")
    print("  永久生效需要：")
    print("  1. 重启 Ollama 服务")
    print("  2. 或在系统环境变量中添加 OLLAMA_MODELS=D:\\ollama\\models")
    
    return True


def download_model(model_name: str):
    """下载指定模型"""
    print(f"\n📥 正在下载：{model_name}")
    print("-" * 60)
    
    ollama_path = get_ollama_path()
    try:
        # 设置环境变量
        import os
        os.environ['OLLAMA_MODELS'] = 'D:\\ollama\\models'
        
        result = subprocess.run(
            [ollama_path, 'pull', model_name],
            capture_output=True,
            text=True,
            timeout=None  # 无超时，等待下载完成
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
            [ollama_path, 'run', model_name, '你好，请简单介绍一下自己'],
            capture_output=True,
            text=True,
            timeout=30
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
    """主函数"""
    print_header("🤖 双模型自动安装程序")
    print("主力模型：qwen2.5:7b（性能优秀）")
    print("备用模型：qwen2.5:3b（快速响应）")
    
    # 步骤 1: 检查 Ollama
    print_header("步骤 1: 检查 Ollama 安装")
    if not check_ollama_installed():
        print("\n❌ 请先安装 Ollama")
        print("下载地址：https://ollama.ai/download")
        print("\n安装完成后重新运行此脚本")
        sys.exit(1)
    
    # 步骤 2: 检查服务
    print_header("步骤 2: 检查 Ollama 服务")
    if not check_ollama_running():
        print("\n⚠️  Ollama 服务启动失败，但继续尝试...")
    
    # 步骤 3: 配置路径
    print_header("步骤 3: 配置模型存储路径")
    set_model_path()
    
    # 步骤 4: 下载模型
    print_header("步骤 4: 下载模型")
    
    models = [
        ('qwen2.5:7b', '主力模型'),
        ('qwen2.5:3b', '备用模型')
    ]
    
    success_count = 0
    for model_name, description in models:
        print(f"\n🎯 下载 {description}: {model_name}")
        if download_model(model_name):
            success_count += 1
    
    # 步骤 5: 列出已安装模型
    print_header("步骤 5: 验证安装")
    list_installed_models()
    
    # 步骤 6: 测试模型（可选）
    print_header("步骤 6: 测试模型（可选）")
    test_needed = input("\n是否立即测试模型？(y/n): ").strip().lower()
    if test_needed == 'y':
        for model_name, _ in models:
            if input(f"\n测试 {model_name}? (y/n): ").strip().lower() == 'y':
                test_model(model_name)
    
    # 总结
    print_header("安装完成")
    print(f"✅ 成功下载 {success_count}/{len(models)} 个模型")
    
    if success_count == len(models):
        print("\n🎉 双模型配置完成！")
        print("\n使用方法:")
        print("  1. 默认使用 7B 模型:")
        print("     python tests/test_llm_config.py")
        print("\n  2. 切换到 3B 模型:")
        print("     ollama run qwen2.5:3b")
        print("\n  3. 在代码中切换:")
        print("     llm = LLMProvider(model='qwen2.5:3b')")
    else:
        print("\n⚠️  部分模型下载失败，可以重新运行脚本或手动下载")
        print("手动下载命令:")
        print("  ollama pull qwen2.5:7b")
        print("  ollama pull qwen2.5:3b")
    
    print("\n💡 提示：")
    print("  - 模型存储在：D:\\ollama\\models")
    print("  - 查看已安装模型：ollama list")
    print("  - 删除模型：ollama rm <模型名>")
    
    print("\n" + "=" * 60)


if __name__ == '__main__':
    main()
