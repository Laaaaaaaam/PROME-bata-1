"""
启动异步任务调度系统GUI
"""
import logging
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from frontend.async_dashboard import app

if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("\n" + "="*70)
    print("异步任务调度系统 GUI")
    print("="*70)
    print("\n访问地址: http://localhost:5001")
    print("按 Ctrl+C 停止服务\n")
    print("="*70 + "\n")
    
    app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)
