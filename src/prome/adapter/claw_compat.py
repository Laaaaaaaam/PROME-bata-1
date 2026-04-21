import asyncio
import logging
from typing import Any, Callable, Optional, Union

logger = logging.getLogger(__name__)


class ClawEngineAdapter:
    def __init__(self, ctrl) -> None:
        self.c = ctrl
        self._started = False
        self._stopped = False

    def _in_loop(self) -> bool:
        try:
            asyncio.get_running_loop()
            return True
        except RuntimeError:
            return False

    def start(self) -> Union[None, asyncio.Task]:
        if self._started:
            logger.warning("Engine already started")
            return None

        self._started = True
        self._stopped = False

        if self._in_loop():
            return asyncio.create_task(self.c.start())
        else:
            return asyncio.run(self.c.start())

    def stop(self) -> Union[None, asyncio.Task]:
        if self._stopped:
            logger.warning("Engine already stopped")
            return None

        self._stopped = True

        if self._in_loop():
            return asyncio.create_task(self.c.stop())
        else:
            return asyncio.run(self.c.stop())

    async def start_async(self) -> None:
        if self._started:
            return
        self._started = True
        self._stopped = False
        await self.c.start()

    async def stop_async(self) -> None:
        if self._stopped:
            return
        self._stopped = True
        await self.c.stop()

    @property
    def is_running(self) -> bool:
        return self._started and not self._stopped

    @property
    def state(self) -> str:
        return self.c.state.state

    def get_health(self) -> Callable:
        from ..meta.health import HealthChecker
        checker = HealthChecker(self.c)
        return checker.check

    async def execute_action(self, action: dict) -> Any:
        from ..brains.protocols import Action, ActionResult
        import time

        start = time.perf_counter()

        try:
            action_obj = Action(**action)
            edge = type(
                "Edge",
                (),
                {
                    "from_state_id": "current",
                    "to_state_id": None,
                    "action": action_obj.model_dump(),
                },
            )()

            result = await self.c.actor.execute(edge)
            return result
        except Exception as e:
            logger.error(f"Action execution failed: {e}")
            return ActionResult(
                success=False,
                message=str(e),
                before_state_id="current",
                after_state_id=None,
                execution_time_ms=(time.perf_counter() - start) * 1000,
                retry_count=0,
            )

    async def perceive(self) -> Any:
        return await self.c.perception.process()

    def get_config(self) -> dict:
        return {
            "db_path": self.c.cfg.db_path,
            "chroma_path": self.c.cfg.chroma_path,
            "env": self.c.cfg.env,
            "max_loop_hz": self.c.cfg.max_loop_hz,
        }


def create_engine_adapter(config: dict) -> ClawEngineAdapter:
    from ..meta.controller import MetaController, MetaConfig

    cfg = MetaConfig(
        db_path=config.get("db_path", "data/world_state.db"),
        chroma_path=config.get("chroma_path", "data/chroma_db"),
        env=config.get("env", ["default"]),
        max_loop_hz=config.get("max_loop_hz", 10.0),
    )

    controller = MetaController(cfg)
    return ClawEngineAdapter(controller)
