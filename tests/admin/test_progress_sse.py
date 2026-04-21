import asyncio
import base64
import os
import tempfile
import time

import pytest
from fastapi.testclient import TestClient
from fastapi import status

from prome.admin.app import app
from prome.admin.store import AdminStore


class TestProgressSSE:
    def test_manual_distill_rate_limit(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app, follow_redirects=False)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        resp = client.post("/admin/distill/manual/l2", headers=headers)
        assert resp.status_code == status.HTTP_200_OK

        time.sleep(0.5)

        resp = client.post("/admin/distill/manual/l2", headers=headers)
        assert resp.status_code == status.HTTP_429_TOO_MANY_REQUESTS


class TestDistillProgress:
    @pytest.mark.asyncio
    async def test_progress_sse(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            store = AdminStore(db=db_path)
            await store.init()

            from prome.core.event_bus import UnifiedEventBus

            bus = UnifiedEventBus()
            events: list = []

            async def handler(data):
                events.append(data)

            await bus.subscribe("distill.progress", handler)

            async def prog(pct: int, stage: str):
                await bus.publish("distill.progress", {"level": "l1", "pct": pct, "stage": stage})

            await prog(10, "fetch_logs")
            await asyncio.sleep(0.1)
            await prog(40, "llm_call")
            await asyncio.sleep(0.1)
            await prog(90, "saving")
            await asyncio.sleep(0.1)
            await prog(100, "done")

            assert len(events) == 4
            assert events[0]["pct"] == 10
            assert events[0]["stage"] == "fetch_logs"
            assert events[1]["pct"] == 40
            assert events[1]["stage"] == "llm_call"
            assert events[2]["pct"] == 90
            assert events[2]["stage"] == "saving"
            assert events[3]["pct"] == 100
            assert events[3]["stage"] == "done"

    @pytest.mark.asyncio
    async def test_distill_cooldown(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            store = AdminStore(db=db_path)
            await store.init()

            await store.save_distill_time("l1")
            last = await store.get_last_distill("l1")
            assert last > 0

            await store.save_distill_time("l1")
            new_last = await store.get_last_distill("l1")
            assert new_last >= last

    @pytest.mark.asyncio
    async def test_progress_sequence(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test_progress.db")
            store = AdminStore(db=db_path)
            await store.init()

            from prome.core.event_bus import UnifiedEventBus

            bus = UnifiedEventBus()
            events: list = []

            async def handler(data):
                events.append(data)

            await bus.subscribe("distill.progress", handler)

            progress_stages = [
                (10, "fetch_logs"),
                (40, "llm_call"),
                (90, "saving"),
                (100, "done"),
            ]

            for pct, stage in progress_stages:
                await bus.publish("distill.progress", {"level": "l1", "pct": pct, "stage": stage})
                await asyncio.sleep(0.05)

            assert len(events) == 4
            pcts = [e["pct"] for e in events]
            assert pcts == [10, 40, 90, 100]
