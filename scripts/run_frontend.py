#!/usr/bin/env python3
"""
启动 Prome Agent System 前端面板
"""

import os
import sys
import subprocess

def check_dependencies():
    """检查依赖是否安装"""
    missing = []
    
    try:
        import flask
        print(f"✓ Flask 已安装: {flask.__version__}")
    except ImportError:
        missing.append('flask')
    
    try:
        from dotenv import load_dotenv
        print("✓ python-dotenv 已安装")
    except ImportError:
        missing.append('python-dotenv')
    
    try:
        from flask_cors import CORS
        print("✓ flask-cors 已安装")
    except ImportError:
        missing.append('flask-cors')
    
    if missing:
        print("\n缺少以下依赖:")
        for dep in missing:
            print(f"  - {dep}")
        
        install = input("\n是否自动安装? (y/n): ").lower()
        if install == 'y':
            for dep in missing:
                subprocess.check_call([sys.executable, '-m', 'pip', 'install', dep])
                print(f"✓ 已安装: {dep}")
            return True
        else:
            return False
    
    return True


def main():
    print("=" * 50)
    print("Prome Agent System - 前端面板启动器")
    print("=" * 50)
    
    # 检查依赖
    if not check_dependencies():
        print("请先安装必要的依赖")
        return
    
    # 启动 Flask 服务
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    app_path = os.path.join(project_root, 'frontend', 'app.py')
    
    print("\n正在启动前端面板...")
    print("-" * 50)
    
    # 使用当前 Python 解释器运行
    os.chdir(os.path.join(project_root, 'frontend'))
    subprocess.call([sys.executable, 'app.py'])


if __name__ == '__main__':
    main()
