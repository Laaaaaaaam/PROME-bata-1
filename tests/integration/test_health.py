import asyncio

import pytest


class TestHealthChecker:
    @pytest.mark.asyncio
    async def test_health_check_returns_dict(self, health_checker):
        result = await health_checker.check()
        assert isinstance(result, dict)

    @pytest.mark.asyncio
    async def test_health_check_has_required_keys(self, health_checker):
        result = await health_checker.check()
        assert "store" in result
        assert "loop" in result
        assert "healthy" in result

    @pytest.mark.asyncio
    async def test_health_check_before_start(self, health_checker, controller):
        result = await health_checker.check()
        assert result["loop"] is False
        assert result["store"] is False

    @pytest.mark.asyncio
    async def test_health_check_after_start(self, health_checker, controller):
        await controller.start()
        await asyncio.sleep(0.3)

        result = await health_checker.check()
        assert result["loop"] is True
        assert result["store"] is True
        assert result["healthy"] is True

        await controller.stop()

    @pytest.mark.asyncio
    async def test_health_check_after_stop(self, health_checker, controller):
        await controller.start()
        await asyncio.sleep(0.2)
        await controller.stop()

        result = await health_checker.check()
        assert result["loop"] is False

    @pytest.mark.asyncio
    async def test_no_false_positive(self, health_checker, controller):
        result = await health_checker.check()
        assert result["healthy"] is False

    @pytest.mark.asyncio
    async def test_check_store_method(self, health_checker, controller):
        result = await health_checker.check_store()
        assert isinstance(result, bool)

    @pytest.mark.asyncio
    async def test_check_loop_method(self, health_checker, controller):
        result = await health_checker.check_loop()
        assert isinstance(result, bool)

    @pytest.mark.asyncio
    async def test_check_chroma_method(self, health_checker, controller):
        result = await health_checker.check_chroma()
        assert isinstance(result, bool)
