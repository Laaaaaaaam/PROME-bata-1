"""
GUI 事件订阅器

负责订阅 UnifiedEventBus 事件，将事件转换为 GUI 消息并通过
SafeMessageHandler 分发到对应视图组件。
"""
import logging
import threading
import queue
from typing import Any, Callable, Dict, List, Optional

from ...core.event_bus import UnifiedEventBus, get_event_bus, Event

logger = logging.getLogger(__name__)


class GuiEventSubscriber:
    """
    GUI 事件订阅器

    订阅后端事件，通过回调将事件放入线程安全队列，
    GUI 主线程定期轮询队列并更新对应视图。
    """

    def __init__(self, event_bus: Optional[UnifiedEventBus] = None):
        self._event_bus = event_bus if event_bus is not None else get_event_bus()
        self._message_queue: queue.Queue = queue.Queue()
        self._handlers: Dict[str, List[Callable]] = {}
        self._running = False
        self._subscribe_thread: Optional[threading.Thread] = None

    def register_handler(self, event_type: str, handler: Callable[[Dict], None]) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._subscribe()
        logger.info("GUI 事件订阅器已启动")

    def stop(self) -> None:
        self._running = False
        if self._subscribe_thread and self._subscribe_thread.is_alive():
            self._subscribe_thread.join(timeout=2)
        logger.info("GUI 事件订阅器已停止")

    def get_message(self, block: bool = False, timeout: float = 0.1) -> Optional[tuple]:
        try:
            return self._message_queue.get(block=block, timeout=timeout)
        except queue.Empty:
            return None

    def get_all_pending(self) -> List[tuple]:
        msgs = []
        while True:
            msg = self.get_message(block=False)
            if msg is None:
                break
            msgs.append(msg)
        return msgs

    def _subscribe(self) -> None:
        for event_type, handlers in self._handlers.items():
            for handler in handlers:
                def _make_wrapper(h):
                    def wrapper(data):
                        if self._running:
                            self._message_queue.put((event_type, data))
                            try:
                                h(data)
                            except Exception as e:
                                logger.error(f"事件处理器异常 [{event_type}]: {e}", exc_info=True)
                    return wrapper
                self._event_bus.subscribe_sync(event_type, _make_wrapper(handler))
