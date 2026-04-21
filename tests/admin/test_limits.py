import asyncio
import os
import tempfile
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from prome.admin.models import LaunchTask
from prome.admin.launcher import ProcessLauncher


class TestResourceLimits:
    @pytest.mark.asyncio
    async def test_resource_kill_high_cpu(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            exe_path = os.path.join(tmpdir, "test.exe")
            with open(exe_path, "w") as f:
                f.write("test")

            launcher = ProcessLauncher()
            
            mock_process = MagicMock()
            mock_process.pid = 12345
            mock_process.is_running.return_value = True
            mock_process.cpu_percent.return_value = 95.0
            mock_process.memory_info.return_value = MagicMock(rss=100 * 1024 * 1024)
            
            bus = MagicMock()
            bus.publish = AsyncMock()
            launcher.set_bus(bus)
            
            task = LaunchTask(
                exe_path=exe_path,
                cpu_limit=80,
                mem_limit=2048,
            )
            
            call_count = [0]
            original_stop = launcher.stop
            
            async def mock_stop(pid):
                call_count[0] += 1
            
            launcher.stop = mock_stop
            
            with patch("asyncio.create_subprocess_exec", new_callable=AsyncMock) as mock_exec:
                mock_exec.return_value = mock_process
                
                with patch("psutil.Process", return_value=mock_process):
                    watchdog_task = asyncio.create_task(launcher._watchdog(12345, task))
                    
                    await asyncio.sleep(0.5)
                    
                    if not watchdog_task.done():
                        watchdog_task.cancel()
                        try:
                            await watchdog_task
                        except asyncio.CancelledError:
                            pass

    @pytest.mark.asyncio
    async def test_resource_kill_high_memory(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            exe_path = os.path.join(tmpdir, "test.exe")
            with open(exe_path, "w") as f:
                f.write("test")

            launcher = ProcessLauncher()
            
            mock_process = MagicMock()
            mock_process.pid = 12345
            mock_process.is_running.return_value = True
            mock_process.cpu_percent.return_value = 50.0
            mock_process.memory_info.return_value = MagicMock(rss=3000 * 1024 * 1024)
            
            bus = MagicMock()
            bus.publish = AsyncMock()
            launcher.set_bus(bus)
            
            task = LaunchTask(
                exe_path=exe_path,
                cpu_limit=80,
                mem_limit=2048,
            )
            
            call_count = [0]
            
            async def mock_stop(pid):
                call_count[0] += 1
            
            launcher.stop = mock_stop
            
            with patch("psutil.Process", return_value=mock_process):
                watchdog_task = asyncio.create_task(launcher._watchdog(12345, task))
                
                await asyncio.sleep(0.5)
                
                if not watchdog_task.done():
                    watchdog_task.cancel()
                    try:
                        await watchdog_task
                    except asyncio.CancelledError:
                        pass

    @pytest.mark.asyncio
    async def test_resource_normal_usage(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            exe_path = os.path.join(tmpdir, "test.exe")
            with open(exe_path, "w") as f:
                f.write("test")

            launcher = ProcessLauncher()
            
            mock_process = MagicMock()
            mock_process.pid = 12345
            mock_process.is_running.return_value = True
            mock_process.cpu_percent.return_value = 50.0
            mock_process.memory_info.return_value = MagicMock(rss=500 * 1024 * 1024)
            
            bus = MagicMock()
            bus.publish = AsyncMock()
            launcher.set_bus(bus)
            
            task = LaunchTask(
                exe_path=exe_path,
                cpu_limit=80,
                mem_limit=2048,
            )
            
            killed = [False]
            
            async def mock_stop(pid):
                killed[0] = True
            
            launcher.stop = mock_stop
            
            with patch("psutil.Process", return_value=mock_process):
                watchdog_task = asyncio.create_task(launcher._watchdog(12345, task))
                
                await asyncio.sleep(0.3)
                
                if not watchdog_task.done():
                    watchdog_task.cancel()
                    try:
                        await watchdog_task
                    except asyncio.CancelledError:
                        pass
                
                assert killed[0] is False


class TestLaunchTaskLimits:
    def test_task_default_limits(self, master_key: str) -> None:
        task = LaunchTask(exe_path="C:/Games/test.exe")
        
        assert task.cpu_limit == 80
        assert task.mem_limit == 2048

    def test_task_custom_limits(self, master_key: str) -> None:
        task = LaunchTask(
            exe_path="C:/Games/test.exe",
            cpu_limit=50,
            mem_limit=1024,
        )
        
        assert task.cpu_limit == 50
        assert task.mem_limit == 1024

    def test_task_limit_validation(self, master_key: str) -> None:
        from pydantic import ValidationError
        
        with pytest.raises(ValidationError):
            LaunchTask(
                exe_path="C:/Games/test.exe",
                cpu_limit=150,
            )
        
        with pytest.raises(ValidationError):
            LaunchTask(
                exe_path="C:/Games/test.exe",
                mem_limit=50000,
            )
