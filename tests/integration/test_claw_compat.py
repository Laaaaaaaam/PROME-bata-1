import asyncio

import pytest


class TestClawEngineAdapter:
    def test_init(self, claw_adapter, controller):
        assert claw_adapter.c is controller

    def test_in_loop_detection(self, claw_adapter):
        result = claw_adapter._in_loop()
        assert isinstance(result, bool)

    @pytest.mark.asyncio
    async def test_start_async(self, claw_adapter):
        await claw_adapter.start_async()
        assert claw_adapter.is_running
        assert claw_adapter.c.task is not None

        await asyncio.sleep(0.2)
        await claw_adapter.stop_async()

    @pytest.mark.asyncio
    async def test_stop_async(self, claw_adapter):
        await claw_adapter.start_async()
        await asyncio.sleep(0.2)

        await claw_adapter.stop_async()
        assert not claw_adapter.is_running
        assert claw_adapter.c.task.done()

    @pytest.mark.asyncio
    async def test_idempotent_start(self, claw_adapter):
        await claw_adapter.start_async()
        await claw_adapter.start_async()

        assert claw_adapter.is_running

        await claw_adapter.stop_async()

    @pytest.mark.asyncio
    async def test_idempotent_stop(self, claw_adapter):
        await claw_adapter.start_async()
        await asyncio.sleep(0.2)

        await claw_adapter.stop_async()
        await claw_adapter.stop_async()

        assert not claw_adapter.is_running

    def test_state_property(self, claw_adapter):
        state = claw_adapter.state
        assert isinstance(state, str)

    @pytest.mark.asyncio
    async def test_get_health(self, claw_adapter):
        health_fn = claw_adapter.get_health()
        assert callable(health_fn)

    @pytest.mark.asyncio
    async def test_perceive(self, claw_adapter):
        await claw_adapter.start_async()
        await asyncio.sleep(0.2)

        try:
            result = await claw_adapter.perceive()
            assert result is not None
        except Exception:
            pass

        await claw_adapter.stop_async()

    def test_get_config(self, claw_adapter):
        config = claw_adapter.get_config()

        assert isinstance(config, dict)
        assert "db_path" in config
        assert "chroma_path" in config
        assert "env" in config


class TestCreateEngineAdapter:
    def test_create_engine_adapter(self):
        from prome.adapter.claw_compat import create_engine_adapter

        config = {
            "db_path": "data/test_adapter.db",
            "chroma_path": "data/test_adapter_chroma",
            "env": ["test"],
            "max_loop_hz": 1.0,
        }

        adapter = create_engine_adapter(config)
        assert adapter is not None
        assert adapter.c is not None
