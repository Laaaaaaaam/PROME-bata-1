import os
import sys
import tempfile
import subprocess
import logging
from dataclasses import dataclass
from typing import Set

logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    success: bool
    stdout: str
    stderr: str
    was_timeout: bool = False


class SafeExecutor:
    ALLOWED: Set[str] = {"pyautogui", "time", "re"}
    TIMEOUT: int = 5

    def __init__(self, timeout: int = None, allowed: Set[str] = None):
        if timeout is not None:
            self.TIMEOUT = timeout
        if allowed is not None:
            self.ALLOWED = allowed

    def _build_safe_env(self) -> dict:
        env = {
            "PYTHONPATH": "",
            "PATH": os.environ.get("PATH", ""),
            "HOME": os.environ.get("HOME", ""),
            "USERPROFILE": os.environ.get("USERPROFILE", ""),
            "TEMP": os.environ.get("TEMP", ""),
            "TMP": os.environ.get("TMP", ""),
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        }
        return env

    def _get_creation_flags(self) -> int:
        if sys.platform == "win32":
            return subprocess.CREATE_NO_WINDOW
        return 0

    def execute(self, skill) -> ExecutionResult:
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.py', delete=False, encoding='utf-8'
        ) as f:
            f.write(skill.code)
            path = f.name
        try:
            temp_dir = tempfile.gettempdir()
            env = self._build_safe_env()
            kwargs = {
                "capture_output": True,
                "timeout": self.TIMEOUT,
                "env": env,
                "cwd": temp_dir,
            }
            if sys.platform == "win32":
                kwargs["creationflags"] = self._get_creation_flags()
            result = subprocess.run(
                [sys.executable, path],
                **kwargs,
            )
            return ExecutionResult(
                success=result.returncode == 0,
                stdout=result.stdout.decode('utf-8', errors='replace')[:1000],
                stderr=result.stderr.decode('utf-8', errors='replace')[:1000]
            )
        except subprocess.TimeoutExpired:
            return ExecutionResult(
                success=False,
                stdout="",
                stderr="timeout",
                was_timeout=True
            )
        except Exception as e:
            logger.warning(f"技能执行失败: {e}")
            return ExecutionResult(
                success=False,
                stdout="",
                stderr=str(e),
                was_timeout=False
            )
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass
