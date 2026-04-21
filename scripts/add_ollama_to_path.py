"""
自动添加 Ollama 到系统环境变量 Path
需要管理员权限
"""
import subprocess
import sys
import winreg as reg
from pathlib import Path

def print_header(text):
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def is_admin():
    """检查是否以管理员权限运行"""
    try:
        return reg.OpenKey(
            reg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System",
            0,
            reg.KEY_READ
        )
    except:
        return False

def add_to_system_path(path_to_add):
    """添加到系统 Path 环境变量"""
    print_header("添加 Ollama 到系统 Path")
    
    try:
        # 打开系统环境变量
        key = reg.OpenKey(
            reg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
            0,
            reg.KEY_SET_VALUE | reg.KEY_READ
        )
        
        # 读取当前 Path
        current_path, _ = reg.QueryValueEx(key, "Path")
        
        # 检查是否已存在
        if path_to_add in current_path:
            print(f"✅ Ollama 已在系统 Path 中")
            print(f"   路径：{path_to_add}")
            reg.CloseKey(key)
            return True
        
        # 添加到 Path
        new_path = current_path + ";" + path_to_add
        reg.SetValueEx(key, "Path", 0, reg.REG_EXPAND_SZ, new_path)
        reg.CloseKey(key)
        
        print(f"✅ 已成功添加 Ollama 到系统 Path")
        print(f"   路径：{path_to_add}")
        print("\n💡 提示:")
        print("   需要重新登录或重启电脑才能生效")
        print("   或者重启资源管理器进程")
        
        return True
        
    except PermissionError:
        print("❌ 需要管理员权限")
        print("\n请右键点击脚本 -> 以管理员身份运行")
        return False
    except Exception as e:
        print(f"❌ 添加失败：{e}")
        return False

def add_to_user_path(path_to_add):
    """添加到用户 Path 环境变量（不需要管理员）"""
    print_header("添加 Ollama 到用户 Path")
    
    try:
        # 打开用户环境变量
        key = reg.OpenKey(
            reg.HKEY_CURRENT_USER,
            r"Environment",
            0,
            reg.KEY_SET_VALUE | reg.KEY_READ
        )
        
        # 读取当前 Path
        try:
            current_path, _ = reg.QueryValueEx(key, "Path")
        except FileNotFoundError:
            current_path = ""
        
        # 检查是否已存在
        if path_to_add in current_path:
            print(f"✅ Ollama 已在用户 Path 中")
            print(f"   路径：{path_to_add}")
            reg.CloseKey(key)
            return True
        
        # 添加到 Path
        if current_path:
            new_path = current_path + ";" + path_to_add
        else:
            new_path = path_to_add
        
        reg.SetValueEx(key, "Path", 0, reg.REG_EXPAND_SZ, new_path)
        reg.CloseKey(key)
        
        print(f"✅ 已成功添加 Ollama 到用户 Path")
        print(f"   路径：{path_to_add}")
        print("\n💡 提示:")
        print("   需要重新登录或重启资源管理器才能生效")
        print("   或者关闭当前终端重新打开")
        
        return True
        
    except Exception as e:
        print(f"❌ 添加失败：{e}")
        return False

def test_ollama():
    """测试 Ollama 是否可用"""
    print_header("测试 Ollama")
    
    try:
        result = subprocess.run(
            ['ollama', '--version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            print(f"✅ Ollama 命令可用!")
            print(f"   版本：{result.stdout.strip()}")
            return True
        else:
            print(f"❌ Ollama 命令不可用")
            return False
            
    except FileNotFoundError:
        print(f"❌ 找不到 Ollama 命令")
        print("   可能需要重新打开终端")
        return False
    except Exception as e:
        print(f"❌ 测试失败：{e}")
        return False

def main():
    print("="*60)
    print(" 🔧 Ollama 环境变量配置工具")
    print("="*60)
    
    ollama_path = r"C:\Users\Administrator\AppData\Local\Programs\Ollama"
    
    # 验证路径是否存在
    if not Path(ollama_path).exists():
        print(f"❌ Ollama 路径不存在：{ollama_path}")
        print("\n请确认 Ollama 安装位置")
        input("\n按回车退出...")
        return
    
    print(f"\n✅ 找到 Ollama 安装位置:")
    print(f"   {ollama_path}")
    
    # 选择添加方式
    print("\n请选择添加方式:")
    print("  1. 添加到用户 Path（推荐，无需管理员）")
    print("  2. 添加到系统 Path（需要管理员权限）")
    print("  3. 仅测试当前是否可用")
    print("  4. 退出")
    
    choice = input("\n请输入选项 (1-4): ").strip()
    
    if choice == '1':
        # 添加到用户 Path
        if add_to_user_path(ollama_path):
            print("\n✅ 配置完成!")
            print("\n下一步:")
            print("  1. 关闭当前终端")
            print("  2. 重新打开终端")
            print("  3. 测试：ollama --version")
    elif choice == '2':
        # 添加到系统 Path
        if add_to_system_path(ollama_path):
            print("\n✅ 配置完成!")
            print("\n下一步:")
            print("  1. 重启电脑或资源管理器")
            print("  2. 测试：ollama --version")
    elif choice == '3':
        # 测试
        test_ollama()
    elif choice == '4':
        print("\n退出")
        return
    else:
        print("\n❌ 无效选项")
        return
    
    print("\n" + "="*60)

if __name__ == "__main__":
    main()
