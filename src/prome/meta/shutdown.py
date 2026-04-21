import asyncio
import logging
import signal
import threading
from typing import Callable, List, Optional

logger = logging.getLogger(__name__)


class GracefulShutdown:
    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout
        self._shutdown_event = asyncio.Event()
        self._handlers: List[Callable] = []
        self._shutdown_started = False
        self._lock = asyncio.Lock()
        self._handlers_lock = threading.Lock()

    def register_handler(self, handler: Callable) -> None:
        with self._handlers_lock:
            self._handlers.append(handler)

    def setup_signal_handlers(self) -> None:
        try:
            loop = asyncio.get_running_loop()
            for sig in (signal.SIGINT, signal.SIGTERM):
                loop.add_signal_handler(sig, self.request_shutdown)
        except NotImplementedError:
            logger.warning("Signal handlers not supported on this platform")

    def request_shutdown(self) -> None:
        if not self._shutdown_started:
            self._shutdown_started = True
            self._shutdown_event.set()
            logger.info("Shutdown requested")

    @property
    def is_shutdown_requested(self) -> bool:
        return self._shutdown_event.is_set()

    async def wait_for_shutdown(self) -> None:
        await self._shutdown_event.wait()

    async def execute_shutdown(self, controller) -> bool:
        async with self._lock:
            if not self._shutdown_started:
                self._shutdown_started = True
                self._shutdown_event.set()

            logger.info("Executing graceful shutdown...")

            with self._handlers_lock:
                handlers = list(self._handlers)

            for handler in handlers:
                try:
                    result = handler()
                    if asyncio.iscoroutine(result):
                        await result
                except Exception as e:
                    logger.error(f"Shutdown handler error: {e}")

            try:
                await asyncio.wait_for(controller.stop(), timeout=self.timeout)
                logger.info("Graceful shutdown completed")
                return True
            except asyncio.TimeoutError:
                logger.error(f"Shutdown timed out after {self.timeout}s")
                return False
            except Exception as e:
                logger.error(f"Shutdown error: {e}")
                return False


async def shutdown_with_timeout(controller, timeout: float = 5.0) -> bool:
    try:
        await asyncio.wait_for(controller.stop(), timeout=timeout)
        return True
    except asyncio.TimeoutError:
        logger.error(f"Shutdown timed out after {timeout}s")
        return False
    except Exception as e:
        logger.error(f"Shutdown error: {e}")
        return False
