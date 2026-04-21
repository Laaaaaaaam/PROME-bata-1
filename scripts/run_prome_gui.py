"""
PROME GUI 启动脚本
启动完整的图形化交互界面
"""
import os
import sys
import logging
import argparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def main():
    parser = argparse.ArgumentParser(description='PROME GUI 启动脚本')
    parser.add_argument('--host', default='0.0.0.0', help='服务器地址')
    parser.add_argument('--port', type=int, default=5000, help='服务器端口')
    parser.add_argument('--debug', action='store_true', help='调试模式')
    parser.add_argument('--no-browser', action='store_true', help='不自动打开浏览器')
    args = parser.parse_args()
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    from frontend.prome_gui import app, init_components
    
    print("=" * 60)
    print("  PROME - 自主进化智能体系统")
    print("  图形化交互界面")
    print("=" * 60)
    print(f"  服务地址: http://{args.host}:{args.port}")
    print(f"  调试模式: {'开启' if args.debug else '关闭'}")
    print("=" * 60)
    
    init_components()
    
    if not args.no_browser:
        import webbrowser
        webbrowser.open(f"http://localhost:{args.port}")
    
    app.run(
        host=args.host,
        port=args.port,
        debug=args.debug,
        threaded=True
    )

if __name__ == '__main__':
    main()
