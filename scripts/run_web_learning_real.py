"""
PROME 网页学习实际运行脚本
在GUI环境中自动执行浏览器操作

运行要求：
1. Windows 10/11 带GUI环境
2. 已安装Chrome/Edge浏览器
3. 网络连接正常
4. LLM API配置正确

安全机制：
- 移动鼠标到左上角可紧急停止
- 每个操作后暂停0.5秒
"""
import asyncio
import logging
import sys
import os
import time
import subprocess

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def check_gui_environment():
    """检查是否在GUI环境中"""
    print("\n[GUI环境检测]")
    
    gui_available = False
    detection_methods = []
    
    try:
        import ctypes
        user32 = ctypes.windll.user32
        gui_available = user32.GetDesktopWindow() != 0
        if gui_available:
            detection_methods.append("GetDesktopWindow")
    except Exception as e:
        print(f"  GetDesktopWindow检测失败: {e}")
    
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()
        gui_available = True
        detection_methods.append("tkinter")
        root.destroy()
    except Exception as e:
        print(f"  tkinter检测失败: {e}")
    
    try:
        import pyautogui
        size = pyautogui.size()
        if size.width > 0 and size.height > 0:
            gui_available = True
            detection_methods.append(f"pyautogui({size.width}x{size.height})")
    except Exception as e:
        print(f"  pyautogui检测失败: {e}")
    
    session_name = os.environ.get('SESSIONNAME', '')
    if 'RDP' in session_name or 'ICA' in session_name:
        gui_available = True
        detection_methods.append(f"Session:{session_name}")
    
    if gui_available:
        print(f"  ✓ GUI环境可用")
        print(f"    检测方法: {', '.join(detection_methods)}")
    else:
        print(f"  ✗ GUI环境不可用")
        print(f"    当前环境: 命令行/SSH/无头模式")
    
    return gui_available


def check_environment():
    """检查运行环境"""
    print("\n[环境检查]")
    
    errors = []
    
    try:
        import pyautogui
        print("  ✓ pyautogui 已安装")
    except ImportError:
        errors.append("pyautogui 未安装，请运行: pip install pyautogui")
    
    try:
        import paddleocr
        print("  ✓ paddleocr 已安装")
    except ImportError:
        errors.append("paddleocr 未安装，请运行: pip install paddleocr")
    
    try:
        from prome.meta.controller import MetaController
        print("  ✓ PROME 模块可用")
    except ImportError as e:
        errors.append(f"PROME 模块导入失败: {e}")
    
    api_key = (
        os.getenv("LLM_API_KEY") or 
        os.getenv("llm_api_key") or 
        os.getenv("ZHIPU_API_KEY") or
        os.getenv("zhipu_api_key")
    )
    if api_key:
        print("  ✓ LLM API Key 已配置")
    else:
        errors.append("LLM API Key 未配置，请设置 LLM_API_KEY 环境变量")
    
    if errors:
        print("\n❌ 环境检查失败:")
        for err in errors:
            print(f"  - {err}")
        return False
    
    print("\n✓ 环境检查通过")
    return True


async def run_browser_automation():
    """实际浏览器自动化操作"""
    import pyautogui
    import webbrowser
    
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.5
    
    print("\n[浏览器自动化开始]")
    print("  >>> 请勿操作鼠标和键盘 <<<")
    print("  >>> 移动鼠标到左上角可紧急停止 <<<\n")
    
    try:
        print("  [1/6] 打开浏览器...")
        webbrowser.open("https://www.baidu.com")
        await asyncio.sleep(3)
        
        print("  [2/6] 等待页面加载...")
        await asyncio.sleep(2)
        
        print("  [3/6] 点击搜索框...")
        screen_width, screen_height = pyautogui.size()
        pyautogui.click(screen_width // 2, screen_height // 3)
        await asyncio.sleep(1)
        
        print("  [4/6] 输入搜索词...")
        pyautogui.hotkey('ctrl', 'a')
        await asyncio.sleep(0.5)
        pyautogui.typewrite("杀戮尖塔2 教程 攻略", interval=0.1)
        await asyncio.sleep(1)
        
        print("  [5/6] 按Enter搜索...")
        pyautogui.press('enter')
        await asyncio.sleep(3)
        
        print("  [6/6] 浏览搜索结果...")
        await asyncio.sleep(2)
        
        print("\n  ✓ 浏览器自动化完成")
        return True
        
    except Exception as e:
        print(f"\n  ✗ 浏览器自动化失败: {e}")
        return False


async def run_simulation_mode():
    """模拟模式运行"""
    print("\n[模拟模式运行]")
    print("  当前环境不支持GUI自动化，使用模拟环境\n")
    
    from prome.meta.controller import MetaController, MetaConfig
    from prome.tasks.web_learning_task import create_web_learning_task
    from prome.skills.primitives.web_skills import register_web_skills
    from prome.loops.orchestrator import ThreeLoopOrchestrator
    from prome.core.schemas import State
    from prome.sandbox.environment import TaskType
    
    cfg = MetaConfig(
        db_path="data/world_state.db",
        chroma_path="data/chroma_db",
        env=["web_learning", "slay_the_spire_2"],
        max_loop_hz=10.0,
        llm_timeout=30.0
    )
    
    ctrl = MetaController(cfg)
    
    try:
        print("[1/4] 初始化系统...")
        await ctrl.start()
        register_web_skills(ctrl.skill_registry)
        print("      ✓ 系统初始化完成\n")
        
        print("[2/4] 创建学习任务...")
        task = create_web_learning_task(
            game_name="杀戮尖塔2",
            tutorial_keywords=["教程", "攻略", "指南"],
            max_pages=3,
            target_skills=2
        )
        print(f"      目标: {task.to_goal_string()[:50]}...\n")
        
        print("[3/4] 执行模拟任务...")
        orchestrator = ThreeLoopOrchestrator(
            memory_manager=ctrl.memory_manager,
            skill_registry=ctrl.skill_registry,
            llm_provider=ctrl._llm_provider,
            vector_db=ctrl.chroma,
            max_loop_cycles=3,
            inner_max_iterations=10,
            outer_success_threshold=0.6
        )
        
        initial_state = State(
            state_id="sim_initial",
            features={"task_type": "web_learning", "game_name": "杀戮尖塔2"},
            raw_context="模拟网页学习"
        )
        
        result = orchestrator.run_task(
            initial_state=initial_state,
            goal=task.to_goal_string(),
            task_type=TaskType.WEB_LEARNING
        )
        
        print(f"\n[4/4] 模拟结果:")
        print(f"      成功: {'✓' if result.get('success') else '✗'}")
        print(f"      循环次数: {result.get('cycles', 0)}\n")
        
    finally:
        await ctrl.stop()


async def run_web_learning():
    """主运行函数"""
    
    print("=" * 70)
    print("PROME 网页学习 - 实际运行模式")
    print("=" * 70)
    
    gui_available = check_gui_environment()
    
    if not check_environment():
        return
    
    print("\n" + "=" * 70)
    
    if gui_available:
        print("\n⚠️  重要提示:")
        print("  1. 运行期间请勿操作鼠标和键盘")
        print("  2. 确保浏览器已安装（Chrome或Edge）")
        print("  3. 确保网络连接正常")
        print("  4. 移动鼠标到左上角可紧急停止")
        print("  5. 预计运行时间: 1-3分钟")
        print()
        
        input("按 Enter 键开始运行...")
        
        success = await run_browser_automation()
        
        print("\n" + "=" * 70)
        if success:
            print("✓ 浏览器自动化任务完成！")
        else:
            print("任务执行完毕，请查看日志了解详情")
        print("=" * 70)
    else:
        print("\n检测到非GUI环境，将使用模拟模式运行")
        print()
        
        await run_simulation_mode()
        
        print("\n" + "=" * 70)
        print("模拟模式运行完成")
        print("要在GUI环境中运行实际浏览器操作，请在Windows桌面环境中运行此脚本")
        print("=" * 70)


async def main():
    """主入口"""
    
    if not check_environment():
        sys.exit(1)
    
    await run_web_learning()


if __name__ == "__main__":
    asyncio.run(main())
