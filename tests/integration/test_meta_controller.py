import asyncio

import pytest


class TestMetaController:
    @pytest.mark.asyncio
    async def test_controller_init(self, controller):
        assert controller.store is not None
        assert controller.chroma is not None
        assert controller.graph is not None
        assert controller.perception is not None
        assert controller.state is not None
        assert controller.shutdown_event is not None

    @pytest.mark.asyncio
    async def test_start_stop(self, controller):
        await controller.start()
        assert controller.task is not None
        assert not controller.task.done()
        assert controller.state.state == "running"

        await asyncio.sleep(0.3)

        await controller.stop()
        assert controller.task.done()
        assert controller.state.state == "stopped"

    @pytest.mark.asyncio
    async def test_stop_idempotent(self, controller):
        await controller.start()
        await asyncio.sleep(0.2)

        await controller.stop()
        assert controller.task.done()

        await controller.stop()
        assert controller.task.done()

    @pytest.mark.asyncio
    async def test_stop_with_timeout(self, controller):
        await controller.start()
        await asyncio.sleep(0.2)

        try:
            await asyncio.wait_for(controller.stop(), timeout=5.0)
        except asyncio.TimeoutError:
            pytest.fail("stop() should complete within timeout")

        assert controller.task.done()

    @pytest.mark.asyncio
    async def test_shutdown_event(self, controller):
        assert not controller.shutdown_event.is_set()

        await controller.start()
        assert not controller.shutdown_event.is_set()

        await controller.stop()
        assert controller.shutdown_event.is_set()


class TestEngineStateMachine:
    @pytest.mark.asyncio
    async def test_initial_state(self):
        from prome.meta.controller import EngineStateMachine

        sm = EngineStateMachine()
        assert sm.state == "idle"

    @pytest.mark.asyncio
    async def test_valid_transition(self):
        from prome.meta.controller import EngineStateMachine

        sm = EngineStateMachine()
        assert sm.can_transition("running")

        await sm.transition("running")
        assert sm.state == "running"

    @pytest.mark.asyncio
    async def test_invalid_transition(self):
        from prome.meta.controller import EngineStateMachine

        sm = EngineStateMachine()
        assert not sm.can_transition("stopped")

        with pytest.raises(ValueError):
            await sm.transition("stopped")

    @pytest.mark.asyncio
    async def test_transition_sequence(self):
        from prome.meta.controller import EngineStateMachine

        sm = EngineStateMachine()

        await sm.transition("running")
        assert sm.state == "running"

        await sm.transition("paused")
        assert sm.state == "paused"

        await sm.transition("running")
        assert sm.state == "running"

        await sm.transition("stopped")
        assert sm.state == "stopped"
