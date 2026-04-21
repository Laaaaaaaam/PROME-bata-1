"""
模拟动作API函数
用于Inner Loop测试和演示
"""
import time
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


def mock_grab(target: str = "object", position: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """
    模拟抓取功能
    
    Args:
        target: 要抓取的目标对象名称
        position: 目标位置坐标 {"x": 0, "y": 0, "z": 0}
        
    Returns:
        执行结果字典
    """
    logger.info(f"正在抓取目标: {target}")
    print("正在抓取")
    
    time.sleep(0.5)
    
    if position is None:
        position = {"x": 0.0, "y": 0.0, "z": 0.0}
    
    result = {
        "success": True,
        "message": f"成功抓取目标: {target}",
        "target": target,
        "position": position,
        "timestamp": time.time()
    }
    
    logger.info(f"抓取完成: {result['message']}")
    return result


def mock_analyze(data_type: str = "text", content: Optional[str] = None) -> Dict[str, Any]:
    """
    模拟分析功能
    
    Args:
        data_type: 数据类型 (text, image, sensor_data等)
        content: 要分析的内容
        
    Returns:
        执行结果字典
    """
    logger.info(f"正在分析数据类型: {data_type}")
    print("正在分析数据")
    
    time.sleep(0.5)
    
    analysis_result = {
        "type": data_type,
        "summary": f"分析完成: {data_type}数据",
        "confidence": 0.95,
        "details": {
            "length": len(content) if content else 0,
            "keywords": ["keyword1", "keyword2", "keyword3"] if content else []
        }
    }
    
    result = {
        "success": True,
        "message": f"成功分析{data_type}数据",
        "analysis": analysis_result,
        "timestamp": time.time()
    }
    
    logger.info(f"分析完成: {result['message']}")
    return result


def mock_store(data: Any, storage_type: str = "memory", label: Optional[str] = None) -> Dict[str, Any]:
    """
    模拟存储功能
    
    Args:
        data: 要存储的数据
        storage_type: 存储类型 (memory, database, file等)
        label: 数据标签
        
    Returns:
        执行结果字典
    """
    logger.info(f"正在存储数据到: {storage_type}")
    print("正在存储结果")
    
    time.sleep(0.5)
    
    storage_id = f"storage_{int(time.time())}"
    
    result = {
        "success": True,
        "message": f"成功存储数据到{storage_type}",
        "storage_id": storage_id,
        "storage_type": storage_type,
        "label": label,
        "data_size": len(str(data)) if data else 0,
        "timestamp": time.time()
    }
    
    logger.info(f"存储完成: {result['message']}, ID: {storage_id}")
    return result


def mock_move(destination: str, speed: float = 1.0) -> Dict[str, Any]:
    """
    模拟移动功能
    
    Args:
        destination: 目标位置
        speed: 移动速度
        
    Returns:
        执行结果字典
    """
    logger.info(f"正在移动到: {destination}")
    print("正在移动")
    
    time.sleep(0.5)
    
    result = {
        "success": True,
        "message": f"成功移动到{destination}",
        "destination": destination,
        "speed": speed,
        "timestamp": time.time()
    }
    
    logger.info(f"移动完成: {result['message']}")
    return result


def mock_observe(target: str = "environment") -> Dict[str, Any]:
    """
    模拟观察功能
    
    Args:
        target: 观察目标
        
    Returns:
        执行结果字典
    """
    logger.info(f"正在观察: {target}")
    print("正在观察")
    
    time.sleep(0.5)
    
    observation = {
        "target": target,
        "status": "normal",
        "details": {
            "position": {"x": 1.0, "y": 2.0, "z": 3.0},
            "attributes": ["visible", "reachable", "stable"]
        }
    }
    
    result = {
        "success": True,
        "message": f"成功观察{target}",
        "observation": observation,
        "timestamp": time.time()
    }
    
    logger.info(f"观察完成: {result['message']}")
    return result


SKILL_SCHEMAS = {
    "mock_grab": {
        "name": "mock_grab",
        "description": "模拟抓取功能，用于抓取指定目标对象",
        "parameters": {
            "target": {"type": "string", "description": "要抓取的目标对象名称", "default": "object"},
            "position": {"type": "object", "description": "目标位置坐标", "optional": True}
        },
        "returns": "包含成功状态、消息和详细信息的字典"
    },
    "mock_analyze": {
        "name": "mock_analyze",
        "description": "模拟分析功能，用于分析各种类型的数据",
        "parameters": {
            "data_type": {"type": "string", "description": "数据类型", "default": "text"},
            "content": {"type": "string", "description": "要分析的内容", "optional": True}
        },
        "returns": "包含成功状态、分析结果和详细信息的字典"
    },
    "mock_store": {
        "name": "mock_store",
        "description": "模拟存储功能，用于存储数据到指定位置",
        "parameters": {
            "data": {"type": "any", "description": "要存储的数据"},
            "storage_type": {"type": "string", "description": "存储类型", "default": "memory"},
            "label": {"type": "string", "description": "数据标签", "optional": True}
        },
        "returns": "包含成功状态、存储ID和详细信息的字典"
    },
    "mock_move": {
        "name": "mock_move",
        "description": "模拟移动功能，用于移动到指定位置",
        "parameters": {
            "destination": {"type": "string", "description": "目标位置"},
            "speed": {"type": "float", "description": "移动速度", "default": 1.0}
        },
        "returns": "包含成功状态、目标位置和详细信息的字典"
    },
    "mock_observe": {
        "name": "mock_observe",
        "description": "模拟观察功能，用于观察环境或目标对象",
        "parameters": {
            "target": {"type": "string", "description": "观察目标", "default": "environment"}
        },
        "returns": "包含成功状态、观察结果和详细信息的字典"
    }
}


def get_all_skills():
    """获取所有可用的模拟技能"""
    return {
        "mock_grab": mock_grab,
        "mock_analyze": mock_analyze,
        "mock_store": mock_store,
        "mock_move": mock_move,
        "mock_observe": mock_observe
    }


def get_skill_schemas():
    """获取所有技能的Schema描述"""
    return SKILL_SCHEMAS
