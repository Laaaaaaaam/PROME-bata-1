import asyncio
import logging
import time
from typing import Any, Callable, Optional

from fastapi import HTTPException

from .launcher import launcher
from .models import AutoEnd, LaunchTask

logger = logging.getLogger(__name__)


class TaskManager:
    def __init__(
        self,
        store: Any,
        meta: Any,
        distiller: Any,
        bus: Any,
    ):
        self.store = store
        self.meta = meta
        self.distiller = distiller
        self.bus = bus
        self.lock = asyncio.Lock()
        self.watcher: Optional[asyncio.Task] = None
        self._current_task: Optional[LaunchTask] = None

    async def run_task(self, task: LaunchTask) -> str:
        async with self.lock:
            active = await self.store.get_active_task()
            if active and active.status == "running":
                raise HTTPException(status_code=409, detail="Task already running")
            await self.store.save_task(task)
            self._current_task = task

        try:
            launcher.set_bus(self.bus)
            pid = await launcher.start(task.exe_path, task.args, task)
            task.pid = pid
            task.status = "running"
            await self.store.save_task(task)

            if self.meta:
                await self.meta.start()

            self.watcher = asyncio.create_task(self._watch(task))
            logger.info(f"Task {task.task_id} started with PID {pid}")
            return task.task_id
        except Exception as e:
            task.status = "error"
            await self.store.save_task(task)
            logger.error(f"Failed to start task: {e}")
            raise

    async def _watch(self, task: LaunchTask) -> None:
        try:
            if task.auto_end_type == AutoEnd.TIME:
                await asyncio.sleep(task.auto_end_value)
            elif task.auto_end_type == AutoEnd.RATIO:
                target_ratio = task.auto_end_value / 100.0
                while True:
                    await asyncio.sleep(3)
                    try:
                        if self.meta and hasattr(self.meta, "graph"):
                            ratio = await self.meta.graph.avg_explored()
                            await self.bus.publish(
                                "distill.progress",
                                {
                                    "level": "watch",
                                    "pct": int(ratio * 100),
                                    "stage": "exploring",
                                },
                            )
                            if ratio >= target_ratio:
                                break
                    except Exception as e:
                        logger.error(f"Error checking ratio: {e}")
            elif task.auto_end_type == AutoEnd.SESSION:
                if hasattr(self.bus, "wait_for"):
                    await self.bus.wait_for("game.session_end")
                else:
                    await asyncio.sleep(task.auto_end_value)
            elif task.auto_end_type == AutoEnd.IDLE:
                await asyncio.sleep(task.auto_end_value)
        except asyncio.CancelledError:
            logger.info(f"Watcher cancelled for task {task.task_id}")
            return

        await self.stop_task()

        if task.loop_enabled and task.loop_count > 1:
            task.loop_count -= 1
            task.status = "idle"
            await self.store.save_task(task)
            await asyncio.sleep(task.loop_delay)
            await self.run_task(task)

    async def stop_task(self) -> None:
        async with self.lock:
            task = await self.store.get_active_task()
            if task and task.pid:
                await launcher.stop(task.pid)
                task.status = "stopped"
                await self.store.save_task(task)
                logger.info(f"Task {task.task_id} stopped")

            if self.meta:
                try:
                    await self.meta.stop()
                except Exception as e:
                    logger.error(f"Error stopping meta: {e}")

            if self.watcher and not self.watcher.done():
                self.watcher.cancel()
                try:
                    await self.watcher
                except asyncio.CancelledError:
                    pass

            self._current_task = None

    async def get_status(self) -> Optional[LaunchTask]:
        return await self.store.get_active_task()


task_manager: Optional[TaskManager] = None


def init_task_manager(store: Any, meta: Any, distiller: Any, bus: Any) -> TaskManager:
    global task_manager
    task_manager = TaskManager(store, meta, distiller, bus)
    return task_manager


def get_task_manager() -> Optional[TaskManager]:
    return task_manager


def build_prompt(logs: Any) -> str:
    """Build LLM prompt from logs."""
    if isinstance(logs, str):
        return logs
    if isinstance(logs, list):
        return "\n".join(str(l) for l in logs)
    return str(logs)


async def _run_distill(
    level: str,
    prog: Callable[[int, str], Any],
    distiller: Any = None,
    llm: Any = None,
) -> None:
    """
    Run distillation with streaming progress.
    
    Args:
        level: Distillation level (l1 or l2)
        prog: Progress callback function
        distiller: Distillation engine
        llm: LLM provider with chat_stream method
    """
    try:
        await prog(5, "fetch")
        
        if distiller:
            logs = await distiller.fetch(level)
        else:
            logs = []
            await asyncio.sleep(0.3)
        
        await prog(10, "prepare")
        prompt = build_prompt(logs)
        est_tokens = max(len(prompt) // 4, 100)
        
        if llm and hasattr(llm, "chat_stream"):
            chunk_count = 0
            async for chunk in llm.chat_stream(prompt):
                chunk_count += 1
                pct = min(95, 10 + int(chunk_count / max(est_tokens // 10, 1) * 80))
                await prog(pct, "generating")
            
            await prog(100, "done")
        else:
            for pct in [20, 40, 60, 80, 95]:
                await asyncio.sleep(0.2)
                await prog(pct, "generating")
            
            if distiller:
                await distiller.save()
            
            await prog(100, "done")
            
    except Exception as e:
        logger.error(f"Distillation error: {e}")
        await prog(0, f"error: {str(e)}")
