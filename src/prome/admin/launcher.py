import asyncio
import logging
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

ALLOWED_STR = os.getenv("PROME_ALLOWED_EXE", "C:/Games")
ALLOWED: List[Path] = []
for p in ALLOWED_STR.split(";"):
    try:
        resolved = Path(p).resolve()
        if resolved.exists():
            ALLOWED.append(resolved)
    except Exception:
        logger.warning("路径解析失败", exc_info=True)

CACHE: Dict[str, Tuple[float, Dict]] = {}
CACHE_TTL = 300


class ProcessLauncher:
    def __init__(self):
        self._watchdogs: Dict[int, asyncio.Task] = {}
        self._bus: Any = None

    def set_bus(self, bus: Any) -> None:
        self._bus = bus

    def _safe_path(self, exe_path: str) -> Optional[Path]:
        try:
            rp = Path(exe_path).resolve(strict=False)
            if not rp.is_file():
                return None
            if rp.suffix.lower() != ".exe":
                return None
            for allowed_dir in ALLOWED:
                try:
                    if rp.is_relative_to(allowed_dir):
                        return rp
                except (ValueError, TypeError):
                    pass
            return None
        except Exception as e:
            logger.error(f"Path validation error: {e}")
            return None

    async def list_exes(
        self,
        page: int = 1,
        size: int = 50,
        q: str = ""
    ) -> Dict[str, Any]:
        """
        List executables with pagination and caching.
        
        Args:
            page: Page number (1-indexed)
            size: Items per page
            q: Search query filter
            
        Returns:
            Dict with items, total, page, size, has_more
        """
        key = f"{page}:{size}:{q.lower()}"
        now = time.time()
        
        if key in CACHE and now - CACHE[key][0] < CACHE_TTL:
            return CACHE[key][1]
        
        all_exes: List[str] = []
        for allowed_dir in ALLOWED:
            try:
                for f in allowed_dir.rglob("*.exe"):
                    if f.is_file():
                        if q.lower() in f.name.lower():
                            all_exes.append(str(f))
            except Exception as e:
                logger.error(f"Error listing exes in {allowed_dir}: {e}")
        
        all_exes.sort()
        total = len(all_exes)
        start = (page - 1) * size
        end = start + size
        items = all_exes[start:end]
        
        result = {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "has_more": end < total,
        }
        
        CACHE[key] = (now, result)
        return result

    async def start(self, exe_path: str, args: Optional[List[str]] = None, task: Any = None) -> int:
        """
        Start a process with resource monitoring.
        
        Args:
            exe_path: Path to executable
            args: Command line arguments
            task: LaunchTask with resource limits
            
        Returns:
            Process PID
            
        Raises:
            PermissionError: If path is not allowed
        """
        p = self._safe_path(exe_path)
        if not p:
            raise PermissionError("Path not allowed or outside whitelist")
        
        cmd_args = args or []
        proc = await asyncio.create_subprocess_exec(
            str(p),
            *cmd_args,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        logger.info(f"Started process {proc.pid}: {exe_path}")
        
        if task and self._bus:
            watchdog_task = asyncio.create_task(
                self._watchdog(proc.pid, task)
            )
            self._watchdogs[proc.pid] = watchdog_task
        
        return proc.pid

    async def _watchdog(self, pid: int, task: Any) -> None:
        """
        Monitor process resource usage.
        
        Args:
            pid: Process ID
            task: LaunchTask with cpu_limit and mem_limit
        """
        try:
            import psutil
            
            cpu_limit = getattr(task, "cpu_limit", 80)
            mem_limit = getattr(task, "mem_limit", 2048)
            violations = 0
            max_violations = 2
            
            await asyncio.sleep(2)
            
            while True:
                try:
                    p = psutil.Process(pid)
                    if not p.is_running():
                        break
                    
                    cpu = p.cpu_percent(interval=1.0)
                    mem_mb = p.memory_info().rss / 1024 / 1024
                    
                    if cpu > cpu_limit or mem_mb > mem_limit:
                        violations += 1
                        logger.warning(
                            f"Process {pid} resource violation: "
                            f"CPU={cpu:.1f}% (limit {cpu_limit}%), "
                            f"MEM={mem_mb:.1f}MB (limit {mem_limit}MB), "
                            f"violations={violations}"
                        )
                        
                        if violations >= max_violations:
                            logger.error(f"Process {pid} killed due to resource limits")
                            await self.stop(pid)
                            if self._bus:
                                await self._bus.publish(
                                    "task.killed",
                                    {"reason": "resource", "pid": pid}
                                )
                            break
                    else:
                        violations = 0
                    
                    await asyncio.sleep(5)
                    
                except psutil.NoSuchProcess:
                    break
                except Exception as e:
                    logger.error(f"Watchdog error for {pid}: {e}")
                    break
                    
        except ImportError:
            logger.warning("psutil not available, watchdog disabled")
        except Exception as e:
            logger.error(f"Watchdog failed: {e}")
        finally:
            self._watchdogs.pop(pid, None)

    async def stop(self, pid: int) -> bool:
        """
        Stop a process and its children.
        
        Args:
            pid: Process ID
            
        Returns:
            True if stopped successfully
        """
        if pid in self._watchdogs:
            self._watchdogs[pid].cancel()
            try:
                await self._watchdogs[pid]
            except asyncio.CancelledError:
                pass
            self._watchdogs.pop(pid, None)
        
        try:
            import psutil

            p = psutil.Process(pid)
            for child in p.children(recursive=True):
                try:
                    child.terminate()
                except psutil.NoSuchProcess:
                    pass
            p.terminate()
            logger.info(f"Terminated process tree for PID {pid}")
            return True
        except psutil.NoSuchProcess:
            return True
        except Exception as e:
            logger.error(f"Error stopping process {pid}: {e}")
            return False


launcher = ProcessLauncher()
