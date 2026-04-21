"""
安全消息处理器

解决线程安全问题，提供消息队列的异常保护、超时控制和优雅关闭机制
"""

import queue
import time
import threading
from typing import Any, Callable, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class MessageTimeoutError(Exception):
    """消息超时异常"""
    pass


class QueueFullError(Exception):
    """队列已满异常"""
    pass


class SafeMessageHandler:
    """
    安全消息处理器
    
    功能：
    - 消息队列异常保护
    - 消息超时自动清理
    - 错误日志完整记录
    - 优雅关闭机制
    """
    
    def __init__(self, root, max_size: int = 1000, message_timeout: float = 10.0):
        """
        初始化安全消息处理器
        
        Args:
            root: Tkinter根窗口
            max_size: 消息队列最大容量
            message_timeout: 消息超时时间（秒）
        """
        self.root = root
        self._queue = queue.Queue(maxsize=max_size)
        self._handlers: Dict[str, Callable] = {}
        self._running = True
        self._update_scheduled = False
        self._max_size = max_size
        self._message_timeout = message_timeout
        self._lock = threading.Lock()
        self._error_count = 0
        self._processed_count = 0
        
    def register_handler(self, message_type: str, handler: Callable):
        """
        注册消息处理器
        
        Args:
            message_type: 消息类型
            handler: 处理函数
        """
        with self._lock:
            self._handlers[message_type] = handler
            logger.debug(f"注册消息处理器: {message_type}")
    
    def put_message(self, message_type: str, *args, **kwargs) -> bool:
        """
        安全放入消息
        
        Args:
            message_type: 消息类型
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            bool: 是否成功放入
        """
        if not self._running:
            logger.warning("消息处理器已停止，无法添加消息")
            return False
        
        try:
            self._queue.put_nowait({
                'type': message_type,
                'args': args,
                'kwargs': kwargs,
                'timestamp': time.time(),
                'id': self._processed_count + len(self._queue)
            })
            return True
        except queue.Full:
            logger.error(f"消息队列已满（最大{self._max_size}条），丢弃消息: {message_type}")
            return False
    
    def process_messages(self):
        """
        处理消息队列（在主线程中调用）
        
        此方法应该通过 root.after() 定期调用
        """
        self._update_scheduled = False
        
        if not self._running:
            return
        
        batch_count = 0
        max_batch = 50  # 每批最多处理50条消息，防止阻塞UI
        
        while not self._queue.empty() and batch_count < max_batch:
            try:
                msg = self._queue.get_nowait()
                
                # 检查消息是否超时
                age = time.time() - msg['timestamp']
                if age > self._message_timeout:
                    logger.warning(f"消息超时（{age:.1f}s > {self._message_timeout}s）: {msg['type']}")
                    continue
                
                # 获取并执行处理器
                handler = self._handlers.get(msg['type'])
                if handler:
                    try:
                        handler(*msg['args'], **msg['kwargs'])
                        self._processed_count += 1
                        batch_count += 1
                    except Exception as e:
                        self._error_count += 1
                        logger.error(
                            f"处理消息时发生错误 [{msg['type']}]: {e}",
                            exc_info=True
                        )
                        # 尝试错误回调
                        self._handle_message_error(msg, e)
                else:
                    logger.debug(f"未注册的消息处理器: {msg['type']}")
                    
            except queue.Empty:
                break
            except Exception as e:
                logger.error(f"消息队列处理异常: {e}", exc_info=True)
                break
        
        # 继续调度
        if self._running:
            self._update_scheduled = True
            self.root.after(100, self.process_messages)
    
    def schedule_update(self):
        """
        调度更新（线程安全）
        
        如果已经有调度中的更新，则不重复调度
        """
        if not self._update_scheduled and self._running:
            self._update_scheduled = True
            self.root.after(100, self.process_messages)
    
    def _handle_message_error(self, message: Dict, error: Exception):
        """
        处理消息处理错误
        
        Args:
            message: 出错的消息
            error: 异常对象
        """
        # 记录详细错误信息
        error_info = {
            'message_type': message['type'],
            'error': str(error),
            'timestamp': time.time(),
            'message_age': time.time() - message['timestamp']
        }
        logger.error(f"消息处理失败详情: {error_info}")
        
        # 如果错误处理器存在，尝试调用
        if 'error' in self._handlers:
            try:
                self._handlers['error'](message, error)
            except Exception as e:
                logger.error(f"错误处理器也发生异常: {e}")
    
    def stop(self):
        """停止消息处理"""
        self._running = False
        logger.info("消息处理器已停止")
        
        # 清空队列
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
    
    @property
    def stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            'queue_size': self._queue.qsize(),
            'max_size': self._max_size,
            'processed': self._processed_count,
            'errors': self._error_count,
            'running': self._running,
            'handlers': list(self._handlers.keys())
        }
