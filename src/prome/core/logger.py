"""
日志配置模块
为Inner Loop流程提供详细的日志记录功能
"""
import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    log_format: Optional[str] = None
) -> logging.Logger:
    """
    配置日志系统
    
    Args:
        log_level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: 日志文件路径（可选）
        log_format: 日志格式（可选）
        
    Returns:
        配置好的根日志记录器
    """
    if log_format is None:
        log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    root_logger.handlers.clear()
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    console_formatter = logging.Formatter(log_format)
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    if log_file:
        log_dir = Path(log_file).parent
        log_dir.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_formatter = logging.Formatter(log_format)
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
    
    return root_logger


class InnerLoopLogger:
    """
    Inner Loop专用日志记录器
    提供结构化的日志记录功能
    """
    
    def __init__(self, name: str = "InnerLoop"):
        self.logger = logging.getLogger(name)
        self.step_counter = 0
    
    def log_step_start(self, step_name: str, details: dict = None):
        """记录步骤开始"""
        self.step_counter += 1
        self.logger.info("=" * 60)
        self.logger.info(f"步骤 {self.step_counter}: {step_name} - 开始")
        if details:
            for key, value in details.items():
                self.logger.info(f"  {key}: {value}")
    
    def log_step_end(self, step_name: str, success: bool = True, result: dict = None):
        """记录步骤结束"""
        status = "成功" if success else "失败"
        self.logger.info(f"步骤 {self.step_counter}: {step_name} - {status}")
        if result:
            for key, value in result.items():
                self.logger.info(f"  {key}: {value}")
        self.logger.info("=" * 60)
    
    def log_perception(self, state_features: dict, context_items: int):
        """记录感知环节"""
        self.logger.info("【感知环节】")
        self.logger.info(f"  状态特征: {len(state_features)} 个")
        self.logger.info(f"  上下文项: {context_items} 个")
    
    def log_reasoning(self, thought: str, available_actions: list):
        """记录推理环节"""
        self.logger.info("【推理环节】")
        self.logger.info(f"  思考: {thought}")
        self.logger.info(f"  可用行动: {', '.join(available_actions)}")
    
    def log_decision(self, action_name: str, parameters: dict):
        """记录决策环节"""
        self.logger.info("【决策环节】")
        self.logger.info(f"  选择行动: {action_name}")
        self.logger.info(f"  参数: {parameters}")
    
    def log_execution(self, action_name: str, success: bool, message: str):
        """记录执行环节"""
        self.logger.info("【执行环节】")
        self.logger.info(f"  行动: {action_name}")
        self.logger.info(f"  结果: {'成功' if success else '失败'}")
        self.logger.info(f"  消息: {message}")
    
    def log_iteration(self, iteration: int, max_iterations: int):
        """记录迭代信息"""
        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"迭代 {iteration}/{max_iterations}")
        self.logger.info(f"{'='*60}")
    
    def log_error(self, error_type: str, error_message: str):
        """记录错误信息"""
        self.logger.error(f"【错误】{error_type}: {error_message}")
    
    def log_warning(self, warning_type: str, warning_message: str):
        """记录警告信息"""
        self.logger.warning(f"【警告】{warning_type}: {warning_message}")
    
    def log_info(self, message: str):
        """记录一般信息"""
        self.logger.info(message)
    
    def log_debug(self, message: str):
        """记录调试信息"""
        self.logger.debug(message)
    
    def reset_counter(self):
        """重置步骤计数器"""
        self.step_counter = 0


def create_session_logger(session_id: str = None) -> InnerLoopLogger:
    """
    创建会话日志记录器
    
    Args:
        session_id: 会话ID（可选）
        
    Returns:
        InnerLoopLogger实例
    """
    if session_id is None:
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    logger_name = f"InnerLoop.{session_id}"
    return InnerLoopLogger(logger_name)


def get_logger(name: str = None) -> logging.Logger:
    """
    获取日志记录器
    
    Args:
        name: 日志记录器名称（可选）
        
    Returns:
        logging.Logger实例
    """
    if name:
        return logging.getLogger(name)
    return logging.getLogger()


# 默认日志记录器实例
logger = get_logger()
