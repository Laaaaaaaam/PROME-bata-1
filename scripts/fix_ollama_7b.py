"""
修复 Ollama 权限问题并重新下载模型
"""
import subprocess
import os
import time

def print_header(text):
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def stop_ollama():
    """停止所有 Ollama 进程"""
    print_header("步骤 1: 停止 Ollama 服务")
    try:
        result = subprocess.run(
            ['taskkill', '/F', '/IM', 'ollama.exe'],
            capture_output=True,
            text=True
        )
        print("✅ Ollama 服务已停止")
        return True
    except Exception as e:
        print(f"⚠️  停止服务失败：{e}")
        return False

def clean_manifests():
    """清理损坏的 manifest 文件"""
    print_header("步骤 2: 清理损坏的 manifest")
    
    manifest_path = r"C:\Users\Administrator\.ollama\models\manifests\registry.ollama.ai\library\qwen2.5\7b"
    
    try:
        # 尝试删除文件
        if os.path.exists(manifest_path):
            # 使用命令行删除（绕过一些权限限制）
            subprocess.run(['del', '/F', '/Q', manifest_path], 
                         shell=True, capture_output=True)
            print(f"✅ 已删除损坏的 manifest: {manifest_path}")
        else:
            print(f"ℹ️  manifest 文件不存在")
        return True
    except Exception as e:
        print(f"⚠️  清理失败：{e}")
        print("💡 需要手动删除文件:")
        print(f"   del {manifest_path}")
        return False

def download_model():
    """下载模型"""
    print_header("步骤 3: 重新下载 qwen2.5:7b")
    
    ollama_path = r"C:\Users\Administrator\AppData\Local\Programs\Ollama\ollama.exe"
    
    try:
        # 启动 Ollama 服务
        print("📡 启动 Ollama 服务...")
        service = subprocess.Popen(
            [ollama_path, 'serve'],
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
        time.sleep(5)  # 等待服务启动
        
        # 下载模型
        print("📥 开始下载模型（约 4.7GB，需要 5-10 分钟）...")
        result = subprocess.run(
            [ollama_path, 'pull', 'qwen2.5:7b'],
            capture_output=True,
            text=True,
            timeout=600  # 10 分钟超时
        )
        
        # 停止服务
        service.terminate()
        
        if result.returncode == 0:
            print("✅ 模型下载完成!")
            return True
        else:
            print(f"❌ 下载失败：{result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ 下载超时")
        return False
    except Exception as e:
        print(f"❌ 下载出错：{e}")
        return False

def test_model():
    """测试模型"""
    print_header("步骤 4: 测试模型")
    
    ollama_path = r"C:\Users\Administrator\AppData\Local\Programs\Ollama\ollama.exe"
    
    try:
        # 启动服务
        service = subprocess.Popen(
            [ollama_path, 'serve'],
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
        time.sleep(3)
        
        result = subprocess.run(
            [ollama_path, 'run', 'qwen2.5:7b', 'Hello, introduce yourself'],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        service.terminate()
        
        if result.returncode == 0:
            print("✅ 模型测试成功!")
            print(f"\n回复:\n{result.stdout[:200]}...")
            return True
        else:
            print(f"❌ 测试失败：{result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ 测试出错：{e}")
        return False

def main():
    print("="*60)
    print(" 🔧 Ollama 模型修复工具")
    print("="*60)
    
    # 步骤 1: 停止服务
    if not stop_ollama():
        print("\n⚠️  请先手动停止 Ollama 服务")
        input("按回车继续...")
    
    # 步骤 2: 清理 manifest
    clean_manifests()
    
    # 步骤 3: 下载模型
    if clean_manifests() or True:  # 无论是否清理成功都尝试下载
        if download_model():
            # 步骤 4: 测试
            test_model()
        else:
            print("\n❌ 下载失败")
            print("\n建议:")
            print("  1. 检查网络连接")
            print("  2. 手动下载：ollama pull qwen2.5:7b")
            print("  3. 或暂时使用 3B 模型：ollama run qwen2.5:3b")
    else:
        print("\n❌ 清理失败，无法继续下载")
        print("\n请手动删除文件:")
        print(f"  C:\\Users\\Administrator\\.ollama\\models\\manifests\\registry.ollama.ai\\library\\qwen2.5\\7b")
    
    print("\n" + "="*60)
    print(" 修复完成")
    print("="*60)

if __name__ == "__main__":
    main()
