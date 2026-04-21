"""
设置 Ollama 环境变量到系统
需要管理员权限
"""
import subprocess
import sys
import winreg as reg


def print_header(text: str):
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60)


def set_system_env_variable(name: str, value: str):
    """设置系统环境变量（需要管理员权限）"""
    try:
        # 打开系统环境变量注册表
        key = reg.OpenKey(
            reg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
            0,
            reg.KEY_SET_VALUE
        )
        
        # 设置变量
        reg.SetValueEx(key, name, 0, reg.REG_EXPAND_SZ, value)
        reg.CloseKey(key)
        
        print(f"✅ 系统环境变量已设置：{name}={value}")
        print("💡 需要重启 Ollama 服务或重新登录才能生效")
        return True
        
    except PermissionError:
        print("❌ 需要管理员权限")
        print("请右键点击脚本 -> 以管理员身份运行")
        return False
    except Exception as e:
        print(f"❌ 设置失败：{e}")
        return False


def set_user_env_variable(name: str, value: str):
    """设置用户环境变量"""
    try:
        # 打开用户环境变量注册表
        key = reg.OpenKey(
            reg.HKEY_CURRENT_USER,
            r"Environment",
            0,
            reg.KEY_SET_VALUE
        )
        
        # 设置变量
        reg.SetValueEx(key, name, 0, reg.REG_EXPAND_SZ, value)
        reg.CloseKey(key)
        
        print(f"✅ 用户环境变量已设置：{name}={value}")
        print("💡 需要重新登录或重启 Ollama 服务才能生效")
        return True
        
    except Exception as e:
        print(f"❌ 设置失败：{e}")
        return False


def create_batch_file():
    """创建批处理文件用于启动 Ollama"""
    content = """@echo off
REM 启动 Ollama 并设置模型路径
set OLLAMA_MODELS=D:\\ollama\\models
start ollama serve
echo Ollama 已启动，模型路径：D:\\ollama\\models
pause
"""
    
    batch_path = "D:\\ollama\\start_ollama.bat"
    try:
        with open(batch_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ 批处理文件已创建：{batch_path}")
        print("💡 双击运行此文件可启动 Ollama（使用 D 盘模型路径）")
        return True
    except Exception as e:
        print(f"❌ 创建失败：{e}")
        return False


def main():
    print_header("🔧 Ollama 环境变量配置工具")
    
    print("\n请选择配置方式:")
    print("  1. 设置用户环境变量（推荐，无需管理员）")
    print("  2. 设置系统环境变量（需要管理员）")
    print("  3. 创建启动批处理文件")
    print("  4. 仅在当前会话设置（临时）")
    print("  5. 退出")
    
    choice = input("\n请输入选项 (1-5): ").strip()
    
    if choice == '1':
        print_header("设置用户环境变量")
        set_user_env_variable('OLLAMA_MODELS', 'D:\\ollama\\models')
        print("\n✅ 配置完成！")
        print("\n下一步:")
        print("  1. 重启 Ollama 服务（如果已运行）")
        print("  2. 运行：python scripts/install_dual_models.py")
        
    elif choice == '2':
        print_header("设置系统环境变量")
        set_system_env_variable('OLLAMA_MODELS', 'D:\\ollama\\models')
        print("\n✅ 配置完成！")
        print("\n下一步:")
        print("  1. 重启 Ollama 服务")
        print("  2. 运行：python scripts/install_dual_models.py")
        
    elif choice == '3':
        print_header("创建启动批处理")
        create_batch_file()
        print("\n✅ 配置完成！")
        print("\n使用方法:")
        print("  1. 双击运行：D:\\ollama\\start_ollama.bat")
        print("  2. 然后运行：python scripts/install_dual_models.py")
        
    elif choice == '4':
        print_header("临时设置（当前会话）")
        import os
        os.environ['OLLAMA_MODELS'] = 'D:\\ollama\\models'
        print(f"✅ 临时环境变量已设置：OLLAMA_MODELS=D:\\ollama\\models")
        print("\n💡 此设置仅在当前终端有效")
        print("\n下一步:")
        print("  1. 直接运行：python scripts/install_dual_models.py")
        print("  2. 或手动下载：ollama pull qwen2.5:7b")
        
    elif choice == '5':
        print("\n退出配置")
        sys.exit(0)
        
    else:
        print("\n❌ 无效选项")
        sys.exit(1)
    
    print("\n" + "=" * 60)


if __name__ == '__main__':
    main()
