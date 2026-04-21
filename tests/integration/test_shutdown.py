import asyncio

import pytest


class TestGracefulShutdown:
    def test_init(self, graceful_shutdown):
        assert graceful_shutdown.timeout == 5.0
        assert not graceful_shutdown.is_shutdown_requested

    def test_request_shutdown(self, graceful_shutdown):
        assert not graceful_shutdown.is_shutdown_requested
        graceful_shutdown.request_shutdown()
        assert graceful_shutdown.is_shutdown_requested

    def test_idempotent_request(self, graceful_shutdown):
        graceful_shutdown.request_shutdown()
        assert graceful_shutdown.is_shutdown_requested

        graceful_shutdown.request_shutdown()
        assert graceful_shutdown.is_shutdown_requested

    @pytest.mark.asyncio
    async def test_wait_for_shutdown(self):
        from prome.meta.shutdown import GracefulShutdown

        gs = GracefulShutdown(timeout=5.0)

        async def trigger_shutdown():
            await asyncio.sleep(0.1)
            gs.request_shutdown()

        task = asyncio.create_task(trigger_shutdown())
        await gs.wait_for_shutdown()
        await task

        assert gs.is_shutdown_requested

    @pytest.mark.asyncio
    async def test_execute_shutdown(self, graceful_shutdown, controller):
        await controller.start()
        await asyncio.sleep(0.2)

        result = await graceful_shutdown.execute_shutdown(controller)
        assert result is True
        assert controller.task.done()

    @pytest.mark.asyncio
    async def test_register_handler(self, graceful_shutdown):
        called = []

        def handler():
            called.append(1)

        graceful_shutdown.register_handler(handler)
        graceful_shutdown.request_shutdown()

        assert len(called) == 0

    @pytest.mark.asyncio
    async def test_shutdown_with_timeout_function(self, controller):
        from prome.meta.shutdown import shutdown_with_timeout

        await controller.start()
        await asyncio.sleep(0.2)

        result = await shutdown_with_timeout(controller, timeout=5.0)
        assert result is True
        assert controller.task.done()
