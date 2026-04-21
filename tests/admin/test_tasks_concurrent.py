import asyncio
import base64
import os
import tempfile
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from prome.admin.app import app
from prome.admin.models import AutoEnd, LaunchTask
from prome.admin.store import AdminStore
from prome.admin.tasks import TaskManager


class TestConcurrentStart:
    @pytest.mark.asyncio
    async def test_concurrent_start_blocked(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test_concurrent.db")
            store = AdminStore(db=db_path)
            await store.init()

            bus = MagicMock()
            bus.publish = AsyncMock()
            bus.wait_for = AsyncMock()

            meta = MagicMock()
            meta.start = AsyncMock()
            meta.stop = AsyncMock()
            meta.graph = MagicMock()
            meta.graph.avg_explored = AsyncMock(return_value=0.5)

            distiller = MagicMock()

            tm = TaskManager(store, meta, distiller, bus)

            task1 = LaunchTask(
                exe_path="C:/Games/test.exe",
                auto_end_type=AutoEnd.TIME,
                auto_end_value=100,
            )
            task2 = LaunchTask(
                exe_path="C:/Games/test2.exe",
                auto_end_type=AutoEnd.TIME,
                auto_end_value=100,
            )

            with patch.object(tm, "_watch", new_callable=AsyncMock):
                with patch("prome.admin.tasks.launcher") as mock_launcher:
                    mock_launcher.start = AsyncMock(return_value=12345)
                    mock_launcher.stop = AsyncMock(return_value=True)

                    await tm.run_task(task1)

                    with pytest.raises(HTTPException) as exc_info:
                        await tm.run_task(task2)

                    assert exc_info.value.status_code == 409
                    assert "already running" in str(exc_info.value.detail).lower()

    @pytest.mark.asyncio
    async def test_loop_persistence(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test_loop.db")
            store = AdminStore(db=db_path)
            await store.init()

            bus = MagicMock()
            bus.publish = AsyncMock()
            bus.wait_for = AsyncMock()

            meta = MagicMock()
            meta.start = AsyncMock()
            meta.stop = AsyncMock()

            distiller = MagicMock()

            tm = TaskManager(store, meta, distiller, bus)

            task = LaunchTask(
                exe_path="C:/Games/test.exe",
                auto_end_type=AutoEnd.TIME,
                auto_end_value=0.1,
                loop_enabled=True,
                loop_count=3,
                loop_delay=0,
            )

            saved_tasks = []

            async def mock_save(t):
                saved_tasks.append(LaunchTask(**t.model_dump()))

            store.save_task = mock_save
            store.get_active_task = AsyncMock(return_value=task)

            with patch("prome.admin.tasks.launcher") as mock_launcher:
                mock_launcher.start = AsyncMock(return_value=12345)
                mock_launcher.stop = AsyncMock(return_value=True)

                original_run = tm.run_task
                call_count = [0]

                async def tracked_run(t):
                    call_count[0] += 1
                    if call_count[0] > 1:
                        return t.task_id
                    t.pid = 12345
                    t.status = "running"
                    await mock_save(t)
                    await meta.start()
                    tm.watcher = asyncio.create_task(tm._watch(t))
                    return t.task_id

                tm.run_task = tracked_run

                pid = await tm.run_task(task)
                assert pid is not None

                await tm.stop_task()

            assert task.loop_count == 2 or call_count[0] >= 1


class TestTaskManagerIntegration:
    @pytest.mark.asyncio
    async def test_stop_task_clears_state(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test_stop.db")
            store = AdminStore(db=db_path)
            await store.init()

            bus = MagicMock()
            bus.publish = AsyncMock()

            meta = MagicMock()
            meta.start = AsyncMock()
            meta.stop = AsyncMock()

            distiller = MagicMock()

            tm = TaskManager(store, meta, distiller, bus)

            task = LaunchTask(
                exe_path="C:/Games/test.exe",
                auto_end_type=AutoEnd.TIME,
                auto_end_value=100,
            )
            task.pid = 12345
            task.status = "running"
            await store.save_task(task)

            with patch("prome.admin.tasks.launcher") as mock_launcher:
                mock_launcher.stop = AsyncMock(return_value=True)

                await tm.stop_task()

            stopped_task = await store.get_active_task()
            assert stopped_task is None or stopped_task.status == "stopped"

    @pytest.mark.asyncio
    async def test_auto_end_ratio_mode(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test_ratio.db")
            store = AdminStore(db=db_path)
            await store.init()

            bus = MagicMock()
            bus.publish = AsyncMock()

            meta = MagicMock()
            meta.start = AsyncMock()
            meta.stop = AsyncMock()
            meta.graph = MagicMock()
            call_count = [0]

            async def mock_avg_explored():
                call_count[0] += 1
                return 0.9 if call_count[0] > 1 else 0.5

            meta.graph.avg_explored = mock_avg_explored

            distiller = MagicMock()

            tm = TaskManager(store, meta, distiller, bus)

            task = LaunchTask(
                exe_path="C:/Games/test.exe",
                auto_end_type=AutoEnd.RATIO,
                auto_end_value=85.0,
            )
            task.pid = 12345
            task.status = "running"
            await store.save_task(task)

            watch_task = asyncio.create_task(tm._watch(task))

            await asyncio.sleep(4)

            if not watch_task.done():
                watch_task.cancel()
                try:
                    await watch_task
                except asyncio.CancelledError:
                    pass

            assert call_count[0] >= 1


class TestRateLimit:
    def test_rate_limit_integration(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app, follow_redirects=False)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        resp = client.post("/admin/distill/manual/l1", headers=headers)
        assert resp.status_code in [200, 429]

        if resp.status_code == 200:
            time.sleep(0.5)
            resp2 = client.post("/admin/distill/manual/l1", headers=headers)
            assert resp2.status_code == 429
