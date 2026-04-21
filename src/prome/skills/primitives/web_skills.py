"""
网页浏览技能 - 注册到SkillRegistry供Inner Loop调用
使用PROME原生架构驱动网页学习任务
"""
from typing import Dict, Any
import time
import logging

logger = logging.getLogger(__name__)


def skill_open_browser(**kwargs) -> Dict[str, Any]:
    """
    打开浏览器
    
    Returns:
        执行结果
    """
    browser = kwargs.get('browser', 'chrome')
    
    try:
        import pyautogui
        
        pyautogui.hotkey('win')
        time.sleep(0.5)
        pyautogui.write(browser)
        time.sleep(0.5)
        pyautogui.press('enter')
        time.sleep(2)
        
        logger.info(f"Browser {browser} opened")
        return {
            "success": True,
            "message": f"浏览器 {browser} 已打开",
            "skill_name": "open_browser"
        }
    except Exception as e:
        logger.error(f"Failed to open browser: {e}")
        return {
            "success": False,
            "error": str(e),
            "skill_name": "open_browser"
        }


def skill_navigate_url(**kwargs) -> Dict[str, Any]:
    """
    导航到URL
    
    Args:
        url: 目标URL
    """
    url = kwargs.get('url', 'https://www.baidu.com')
    
    try:
        import pyautogui
        
        pyautogui.hotkey('ctrl', 'l')
        time.sleep(0.3)
        pyautogui.write(url, interval=0.02)
        time.sleep(0.3)
        pyautogui.press('enter')
        time.sleep(2)
        
        logger.info(f"Navigated to {url}")
        return {
            "success": True,
            "message": f"已导航到 {url}",
            "skill_name": "navigate_url",
            "url": url
        }
    except Exception as e:
        logger.error(f"Failed to navigate: {e}")
        return {
            "success": False,
            "error": str(e),
            "skill_name": "navigate_url"
        }


def skill_search(**kwargs) -> Dict[str, Any]:
    """
    执行搜索
    
    Args:
        query: 搜索关键词
    """
    query = kwargs.get('query', '')
    
    if not query:
        return {
            "success": False,
            "error": "缺少搜索关键词",
            "skill_name": "search"
        }
    
    try:
        import pyautogui
        
        pyautogui.write(query, interval=0.02)
        time.sleep(0.3)
        pyautogui.press('enter')
        time.sleep(2)
        
        logger.info(f"Searched: {query}")
        return {
            "success": True,
            "message": f"已搜索: {query}",
            "skill_name": "search",
            "query": query
        }
    except Exception as e:
        logger.error(f"Failed to search: {e}")
        return {
            "success": False,
            "error": str(e),
            "skill_name": "search"
        }


def skill_click_element(**kwargs) -> Dict[str, Any]:
    """
    点击屏幕元素
    
    Args:
        x: X坐标
        y: Y坐标
        element_name: 元素名称（用于日志）
    """
    x = kwargs.get('x', 0)
    y = kwargs.get('y', 0)
    element_name = kwargs.get('element_name', 'unknown')
    
    try:
        import pyautogui
        
        pyautogui.click(x, y)
        time.sleep(1)
        
        logger.info(f"Clicked {element_name} at ({x}, {y})")
        return {
            "success": True,
            "message": f"已点击 {element_name}",
            "skill_name": "click_element",
            "position": (x, y)
        }
    except Exception as e:
        logger.error(f"Failed to click: {e}")
        return {
            "success": False,
            "error": str(e),
            "skill_name": "click_element"
        }


def skill_scroll_page(**kwargs) -> Dict[str, Any]:
    """
    滚动页面
    
    Args:
        direction: 方向 ('up' 或 'down')
        times: 滚动次数
    """
    direction = kwargs.get('direction', 'down')
    times = kwargs.get('times', 1)
    
    try:
        import pyautogui
        
        for _ in range(times):
            if direction == 'down':
                pyautogui.press('pagedown')
            else:
                pyautogui.press('pageup')
            time.sleep(0.5)
        
        logger.info(f"Scrolled {direction} {times} times")
        return {
            "success": True,
            "message": f"已向{direction}滚动{times}次",
            "skill_name": "scroll_page"
        }
    except Exception as e:
        logger.error(f"Failed to scroll: {e}")
        return {
            "success": False,
            "error": str(e),
            "skill_name": "scroll_page"
        }


def skill_go_back(**kwargs) -> Dict[str, Any]:
    """
    返回上一页
    """
    try:
        import pyautogui
        
        pyautogui.hotkey('alt', 'left')
        time.sleep(1)
        
        logger.info("Went back to previous page")
        return {
            "success": True,
            "message": "已返回上一页",
            "skill_name": "go_back"
        }
    except Exception as e:
        logger.error(f"Failed to go back: {e}")
        return {
            "success": False,
            "error": str(e),
            "skill_name": "go_back"
        }


def skill_wait(**kwargs) -> Dict[str, Any]:
    """
    等待
    
    Args:
        seconds: 等待秒数
    """
    seconds = kwargs.get('seconds', 1)
    
    try:
        time.sleep(seconds)
        
        return {
            "success": True,
            "message": f"已等待 {seconds} 秒",
            "skill_name": "wait"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "skill_name": "wait"
        }


def skill_type_text(**kwargs) -> Dict[str, Any]:
    """
    输入文本
    
    Args:
        text: 要输入的文本
    """
    text = kwargs.get('text', '')
    
    if not text:
        return {
            "success": False,
            "error": "缺少输入文本",
            "skill_name": "type_text"
        }
    
    try:
        import pyautogui
        
        pyautogui.write(text, interval=0.02)
        time.sleep(0.3)
        
        logger.info(f"Typed text: {text[:50]}...")
        return {
            "success": True,
            "message": f"已输入文本",
            "skill_name": "type_text",
            "text_length": len(text)
        }
    except Exception as e:
        logger.error(f"Failed to type: {e}")
        return {
            "success": False,
            "error": str(e),
            "skill_name": "type_text"
        }


def skill_press_key(**kwargs) -> Dict[str, Any]:
    """
    按键
    
    Args:
        key: 按键名称
    """
    key = kwargs.get('key', 'enter')
    
    try:
        import pyautogui
        
        pyautogui.press(key)
        time.sleep(0.3)
        
        logger.info(f"Pressed key: {key}")
        return {
            "success": True,
            "message": f"已按键 {key}",
            "skill_name": "press_key"
        }
    except Exception as e:
        logger.error(f"Failed to press key: {e}")
        return {
            "success": False,
            "error": str(e),
            "skill_name": "press_key"
        }


WEB_SKILLS = [
    ("open_browser", skill_open_browser, "打开浏览器"),
    ("navigate_url", skill_navigate_url, "导航到URL"),
    ("search", skill_search, "执行搜索"),
    ("click_element", skill_click_element, "点击元素"),
    ("scroll_page", skill_scroll_page, "滚动页面"),
    ("go_back", skill_go_back, "返回上一页"),
    ("wait", skill_wait, "等待"),
    ("type_text", skill_type_text, "输入文本"),
    ("press_key", skill_press_key, "按键"),
]


def register_web_skills(skill_registry):
    """
    注册网页浏览技能到技能库
    
    Args:
        skill_registry: 技能注册表实例
    """
    registered = 0
    for name, func, description in WEB_SKILLS:
        try:
            skill_registry.register_skill(name, func)
            registered += 1
            logger.debug(f"Registered skill: {name}")
        except Exception as e:
            logger.warning(f"Failed to register skill {name}: {e}")
    
    logger.info(f"Registered {registered}/{len(WEB_SKILLS)} web skills")
    return registered
