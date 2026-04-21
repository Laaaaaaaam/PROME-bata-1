import asyncio
import logging
from typing import Any, Dict

logger = logging.getLogger(__name__)


class HealthChecker:
    def __init__(self, ctrl) -> None:
        self.c = ctrl

    async def check(self) -> Dict[str, Any]:
        results = {}

        async def ping_store() -> bool:
            try:
                if self.c.store._conn is None:
                    return False
                await self.c.store.get_state("test_health_check_id")
                return True
            except Exception as e:
                logger.debug(f"Store health check failed: {e}")
                return False

        async def ping_loop() -> bool:
            try:
                return self.c.task is not None and not self.c.task.done()
            except Exception as e:
                logger.debug(f"Loop health check failed: {e}")
                return False

        async def ping_chroma() -> bool:
            try:
                stats = self.c.chroma.get_error_statistics()
                return isinstance(stats, dict)
            except Exception as e:
                logger.debug(f"Chroma health check failed: {e}")
                return False

        async def ping_perception() -> bool:
            try:
                return self.c.perception is not None
            except Exception as e:
                logger.debug(f"Perception health check failed: {e}")
                return False

        check_results = await asyncio.gather(
            ping_store(),
            ping_loop(),
            ping_chroma(),
            ping_perception(),
            return_exceptions=True,
        )

        results["store"] = check_results[0] is True
        results["loop"] = check_results[1] is True
        results["chroma"] = check_results[2] is True
        results["perception"] = check_results[3] is True
        results["healthy"] = all(
            r is True for r in check_results[:2]
        )

        return results

    async def check_store(self) -> bool:
        try:
            if self.c.store._conn is None:
                return False
            await self.c.store.get_state("test_health_check_id")
            return True
        except Exception:
            logger.warning("健康检查失败", exc_info=True)
            return False

    async def check_loop(self) -> bool:
        try:
            return self.c.task is not None and not self.c.task.done()
        except Exception:
            return False

    async def check_chroma(self) -> bool:
        try:
            stats = self.c.chroma.get_error_statistics()
            return isinstance(stats, dict)
        except Exception:
            return False
