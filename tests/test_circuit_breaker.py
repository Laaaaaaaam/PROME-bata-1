import asyncio
import time

import pytest
import pytest_asyncio

from prome_claw.scheduler.circuit_breaker import CircuitBreaker, CircuitBreakerOpenError, CircuitState


@pytest_asyncio.fixture
def cb():
    return CircuitBreaker(threshold=3, reset_seconds=0.5)


class TestCircuitBreakerInitialState:
    @pytest.mark.asyncio
    async def test_initial_state_is_closed(self, cb: CircuitBreaker):
        assert cb.state == CircuitState.CLOSED

    @pytest.mark.asyncio
    async def test_initial_failure_count_is_zero(self, cb: CircuitBreaker):
        assert cb.failure_count == 0

    @pytest.mark.asyncio
    async def test_initial_last_failure_time_is_none(self, cb: CircuitBreaker):
        assert cb.last_failure_time is None


class TestCircuitBreakerClosedToOpen:
    @pytest.mark.asyncio
    async def test_stays_closed_below_threshold(self, cb: CircuitBreaker):
        async def failing_func():
            raise RuntimeError("fail")

        for i in range(cb.threshold - 1):
            with pytest.raises(RuntimeError):
                await cb.call(failing_func)

        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == cb.threshold - 1

    @pytest.mark.asyncio
    async def test_transitions_to_open_at_threshold(self, cb: CircuitBreaker):
        async def failing_func():
            raise RuntimeError("fail")

        for i in range(cb.threshold):
            with pytest.raises(RuntimeError):
                await cb.call(failing_func)

        assert cb.state == CircuitState.OPEN
        assert cb.failure_count == cb.threshold

    @pytest.mark.asyncio
    async def test_open_circuit_rejects_calls(self, cb: CircuitBreaker):
        async def failing_func():
            raise RuntimeError("fail")

        for i in range(cb.threshold):
            with pytest.raises(RuntimeError):
                await cb.call(failing_func)

        with pytest.raises(CircuitBreakerOpenError):
            await cb.call(lambda: None)


class TestCircuitBreakerOpenToHalfOpen:
    @pytest.mark.asyncio
    async def test_transitions_to_half_open_after_reset(self, cb: CircuitBreaker):
        async def failing_func():
            raise RuntimeError("fail")

        for i in range(cb.threshold):
            with pytest.raises(RuntimeError):
                await cb.call(failing_func)

        assert cb.state == CircuitState.OPEN

        await asyncio.sleep(cb.reset_seconds + 0.1)

        assert cb.state == CircuitState.HALF_OPEN


class TestCircuitBreakerHalfOpenToClosed:
    @pytest.mark.asyncio
    async def test_half_open_to_closed_on_success(self, cb: CircuitBreaker):
        async def failing_func():
            raise RuntimeError("fail")

        for i in range(cb.threshold):
            with pytest.raises(RuntimeError):
                await cb.call(failing_func)

        await asyncio.sleep(cb.reset_seconds + 0.1)
        assert cb.state == CircuitState.HALF_OPEN

        async def success_func():
            return "ok"

        result = await cb.call(success_func)
        assert result == "ok"
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0


class TestCircuitBreakerHalfOpenToOpen:
    @pytest.mark.asyncio
    async def test_half_open_to_open_on_failure(self, cb: CircuitBreaker):
        async def failing_func():
            raise RuntimeError("fail")

        for i in range(cb.threshold):
            with pytest.raises(RuntimeError):
                await cb.call(failing_func)

        await asyncio.sleep(cb.reset_seconds + 0.1)
        assert cb.state == CircuitState.HALF_OPEN

        with pytest.raises(RuntimeError):
            await cb.call(failing_func)

        assert cb.state == CircuitState.OPEN


class TestCircuitBreakerReset:
    @pytest.mark.asyncio
    async def test_manual_reset_returns_to_closed(self, cb: CircuitBreaker):
        async def failing_func():
            raise RuntimeError("fail")

        for i in range(cb.threshold):
            with pytest.raises(RuntimeError):
                await cb.call(failing_func)

        assert cb.state == CircuitState.OPEN

        await cb.reset()
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0
        assert cb.last_failure_time is None

    @pytest.mark.asyncio
    async def test_reset_from_half_open(self, cb: CircuitBreaker):
        async def failing_func():
            raise RuntimeError("fail")

        for i in range(cb.threshold):
            with pytest.raises(RuntimeError):
                await cb.call(failing_func)

        await asyncio.sleep(cb.reset_seconds + 0.1)
        assert cb.state == CircuitState.HALF_OPEN

        await cb.reset()
        assert cb.state == CircuitState.CLOSED


class TestCircuitBreakerStateChangeCallback:
    @pytest.mark.asyncio
    async def test_callback_called_on_state_change(self):
        transitions = []

        def on_change(old, new):
            transitions.append((old, new))

        cb = CircuitBreaker(threshold=2, reset_seconds=0.2, on_state_change=on_change)

        async def failing_func():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            await cb.call(failing_func)
        with pytest.raises(RuntimeError):
            await cb.call(failing_func)

        assert len(transitions) == 1
        assert transitions[0] == (CircuitState.CLOSED, CircuitState.OPEN)

    @pytest.mark.asyncio
    async def test_callback_on_half_open_to_closed(self):
        transitions = []

        def on_change(old, new):
            transitions.append((old, new))

        cb = CircuitBreaker(threshold=2, reset_seconds=0.2, on_state_change=on_change)

        async def failing_func():
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            await cb.call(failing_func)
        with pytest.raises(RuntimeError):
            await cb.call(failing_func)

        await asyncio.sleep(cb.reset_seconds + 0.1)

        async def success_func():
            return "ok"

        await cb.call(success_func)

        assert (CircuitState.CLOSED, CircuitState.OPEN) in transitions
        assert (CircuitState.HALF_OPEN, CircuitState.CLOSED) in transitions


class TestCircuitBreakerGetStateInfo:
    @pytest.mark.asyncio
    async def test_get_state_info_returns_complete_dict(self, cb: CircuitBreaker):
        info = cb.get_state_info()
        assert "state" in info
        assert "failure_count" in info
        assert "success_count" in info
        assert "threshold" in info
        assert "reset_seconds" in info
        assert "last_failure_time" in info
        assert info["state"] == CircuitState.CLOSED.value
        assert info["threshold"] == 3
        assert info["reset_seconds"] == 0.5


class TestCircuitBreakerSuccessInClosed:
    @pytest.mark.asyncio
    async def test_success_does_not_change_closed_state(self, cb: CircuitBreaker):
        async def success_func():
            return "ok"

        result = await cb.call(success_func)
        assert result == "ok"
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0

    @pytest.mark.asyncio
    async def test_mixed_success_failure_stays_closed(self, cb: CircuitBreaker):
        call_count = 0

        async def intermittent_func():
            nonlocal call_count
            call_count += 1
            if call_count % 2 == 0:
                raise RuntimeError("fail")
            return "ok"

        for _ in range(cb.threshold - 1):
            try:
                await cb.call(intermittent_func)
            except RuntimeError:
                pass

        assert cb.state == CircuitState.CLOSED
