import asyncio
import time
from uuid import uuid4

import pytest
import pytest_asyncio

from prome_claw.scheduler.scheduler import (
    SchedulerImpl,
    SchedulerConfig,
    SchedulePolicy,
    TaskStatus,
    CircuitBreakerOpenError,
)
from prome_claw.scheduler.rate_limiter import TokenBucket


@pytest_asyncio.fixture
def config():
    return SchedulerConfig(
        policy=SchedulePolicy.PRIORITY,
        max_concurrent=4,
        retry_delay_seconds=0.01,
        max_retries=2,
        enable_circuit_breaker=True,
        circuit_breaker_threshold=3,
        circuit_breaker_reset_seconds=0.3,
        rate_limit_per_second=1000.0,
    )


@pytest_asyncio.fixture
async def scheduler(config: SchedulerConfig):
    s = SchedulerImpl(config)
    await s.start(config)
    yield s
    await s.stop()


class TestSchedulerStartStop:
    @pytest.mark.asyncio
    async def test_start_initializes_components(self, config: SchedulerConfig):
        s = SchedulerImpl(config)
        await s.start(config)
        assert s._semaphore is not None
        assert s._circuit_breaker is not None
        assert s._rate_limiter is not None
        assert s._running is True
        await s.stop()

    @pytest.mark.asyncio
    async def test_stop_sets_running_false(self, scheduler: SchedulerImpl):
        assert scheduler._running is True
        await scheduler.stop()
        assert scheduler._running is False


class TestSchedulerSchedule:
    @pytest.mark.asyncio
    async def test_schedule_creates_entry(self, scheduler: SchedulerImpl):
        task_id = uuid4()
        entry = await scheduler.schedule(task_id, priority=0.5, phase="inner")
        assert entry.task_id == task_id
        assert entry.priority == 0.5
        assert entry.phase == "inner"
        assert entry.status == TaskStatus.SCHEDULED

    @pytest.mark.asyncio
    async def test_get_status_returns_entry(self, scheduler: SchedulerImpl):
        task_id = uuid4()
        await scheduler.schedule(task_id, priority=0.5, phase="inner")
        entry = await scheduler.get_status(task_id)
        assert entry is not None
        assert entry.task_id == task_id

    @pytest.mark.asyncio
    async def test_get_status_returns_none_for_unknown(self, scheduler: SchedulerImpl):
        entry = await scheduler.get_status(uuid4())
        assert entry is None

    @pytest.mark.asyncio
    async def test_get_pending_returns_scheduled_tasks(self, scheduler: SchedulerImpl):
        id1, id2 = uuid4(), uuid4()
        await scheduler.schedule(id1, priority=0.5, phase="inner")
        await scheduler.schedule(id2, priority=0.8, phase="middle")
        pending = await scheduler.get_pending()
        assert len(pending) == 2


class TestSchedulerCancel:
    @pytest.mark.asyncio
    async def test_cancel_scheduled_task(self, scheduler: SchedulerImpl):
        task_id = uuid4()
        await scheduler.schedule(task_id, priority=0.5, phase="inner")
        result = await scheduler.cancel(task_id)
        assert result is True
        entry = await scheduler.get_status(task_id)
        assert entry.status == TaskStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_cancel_unknown_task_returns_false(self, scheduler: SchedulerImpl):
        result = await scheduler.cancel(uuid4())
        assert result is False

    @pytest.mark.asyncio
    async def test_cancel_running_task_returns_false(self, scheduler: SchedulerImpl):
        task_id = uuid4()
        entry = await scheduler.schedule(task_id, priority=0.5, phase="inner")
        entry.status = TaskStatus.RUNNING
        result = await scheduler.cancel(task_id)
        assert result is False


class TestSchedulerPriorityQueue:
    @pytest.mark.asyncio
    async def test_priority_ordering(self, config: SchedulerConfig):
        config.policy = SchedulePolicy.PRIORITY
        s = SchedulerImpl(config)
        await s.start(config)

        low_id, mid_id, high_id = uuid4(), uuid4(), uuid4()
        await s.schedule(low_id, priority=0.9, phase="inner")
        await s.schedule(high_id, priority=0.1, phase="inner")
        await s.schedule(mid_id, priority=0.5, phase="inner")

        first = await s.fetch_next()
        second = await s.fetch_next()
        third = await s.fetch_next()

        assert first.priority <= second.priority <= third.priority
        await s.stop()

    @pytest.mark.asyncio
    async def test_fifo_ordering(self, config: SchedulerConfig):
        config.policy = SchedulePolicy.FIFO
        s = SchedulerImpl(config)
        await s.start(config)

        id1, id2, id3 = uuid4(), uuid4(), uuid4()
        await s.schedule(id1, priority=0.9, phase="inner")
        await s.schedule(id2, priority=0.1, phase="inner")
        await s.schedule(id3, priority=0.5, phase="inner")

        first = await s.fetch_next()
        second = await s.fetch_next()
        third = await s.fetch_next()

        assert first.task_id == id1
        assert second.task_id == id2
        assert third.task_id == id3
        await s.stop()


class TestSchedulerRoundRobin:
    @pytest.mark.asyncio
    async def test_round_robin_phases(self, config: SchedulerConfig):
        config.policy = SchedulePolicy.ROUND_ROBIN
        s = SchedulerImpl(config)
        await s.start(config)

        await s.schedule(uuid4(), priority=0.5, phase="inner")
        await s.schedule(uuid4(), priority=0.5, phase="middle")
        await s.schedule(uuid4(), priority=0.5, phase="inner")
        await s.schedule(uuid4(), priority=0.5, phase="outer")

        phases = []
        for _ in range(4):
            entry = await s.fetch_next()
            if entry:
                phases.append(entry.phase)

        assert "inner" in phases
        assert "middle" in phases
        assert "outer" in phases
        await s.stop()


class TestSchedulerConcurrency:
    @pytest.mark.asyncio
    async def test_semaphore_limits_concurrency(self, config: SchedulerConfig):
        config.max_concurrent = 2
        s = SchedulerImpl(config)
        await s.start(config)

        active_count = 0
        max_active = 0
        lock = asyncio.Lock()

        async def tracked_task():
            nonlocal active_count, max_active
            await s.acquire_slot()
            async with lock:
                active_count += 1
                max_active = max(max_active, active_count)
            await asyncio.sleep(0.05)
            async with lock:
                active_count -= 1
            await s.release_slot()

        tasks = [asyncio.create_task(tracked_task()) for _ in range(10)]
        await asyncio.gather(*tasks)

        assert max_active <= 2
        await s.stop()

    @pytest.mark.asyncio
    async def test_100_concurrent_tasks_no_deadlock(self, config: SchedulerConfig):
        config.max_concurrent = 10
        s = SchedulerImpl(config)
        await s.start(config)

        results = []

        async def simple_task(idx):
            await s.acquire_slot()
            await asyncio.sleep(0.01)
            results.append(idx)
            await s.release_slot()

        tasks = [asyncio.create_task(simple_task(i)) for i in range(100)]
        await asyncio.wait_for(asyncio.gather(*tasks), timeout=30)

        assert len(results) == 100
        await s.stop()


class TestSchedulerCircuitBreaker:
    @pytest.mark.asyncio
    async def test_circuit_breaker_state_accessible(self, scheduler: SchedulerImpl):
        state = scheduler.circuit_breaker_state()
        assert "state" in state
        assert state["state"] == "closed"

    @pytest.mark.asyncio
    async def test_execute_with_protection_opens_circuit(self, config: SchedulerConfig):
        config.circuit_breaker_threshold = 2
        s = SchedulerImpl(config)
        await s.start(config)

        task_id = uuid4()
        await s.schedule(task_id, priority=0.5, phase="inner")

        async def failing_func():
            raise RuntimeError("fail")

        for _ in range(config.circuit_breaker_threshold):
            try:
                await s.execute_with_protection(failing_func, task_id)
            except RuntimeError:
                pass
            except CircuitBreakerOpenError:
                break

        state = s.circuit_breaker_state()
        assert state["state"] == "open"
        await s.stop()

    @pytest.mark.asyncio
    async def test_circuit_breaker_disabled(self, config: SchedulerConfig):
        config.enable_circuit_breaker = False
        s = SchedulerImpl(config)
        await s.start(config)

        task_id = uuid4()
        await s.schedule(task_id, priority=0.5, phase="inner")

        call_count = 0

        async def failing_func():
            nonlocal call_count
            call_count += 1
            raise RuntimeError("fail")

        with pytest.raises(RuntimeError):
            await s.execute_with_protection(failing_func, task_id)

        assert call_count == config.max_retries + 1
        await s.stop()


class TestSchedulerRetry:
    @pytest.mark.asyncio
    async def test_retry_with_exponential_backoff(self, config: SchedulerConfig):
        config.max_retries = 3
        config.retry_delay_seconds = 0.01
        s = SchedulerImpl(config)
        await s.start(config)

        task_id = uuid4()
        await s.schedule(task_id, priority=0.5, phase="inner")

        call_count = 0

        async def eventually_succeeds():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RuntimeError("not yet")
            return "ok"

        result = await s.execute_with_protection(eventually_succeeds, task_id)
        assert result == "ok"
        assert call_count == 3
        await s.stop()

    @pytest.mark.asyncio
    async def test_retry_exhausted_raises(self, config: SchedulerConfig):
        config.max_retries = 2
        config.retry_delay_seconds = 0.01
        s = SchedulerImpl(config)
        await s.start(config)

        task_id = uuid4()
        await s.schedule(task_id, priority=0.5, phase="inner")

        async def always_fails():
            raise RuntimeError("always")

        with pytest.raises(RuntimeError, match="always"):
            await s.execute_with_protection(always_fails, task_id)

        entry = await s.get_status(task_id)
        assert entry.status == TaskStatus.FAILED
        assert entry.retry_count == config.max_retries + 1
        await s.stop()


class TestSchedulerRateLimit:
    @pytest.mark.asyncio
    async def test_rate_limit_allows_within_capacity(self, scheduler: SchedulerImpl):
        for _ in range(10):
            result = await scheduler.check_rate_limit()
            assert result is True

    @pytest.mark.asyncio
    async def test_rate_limit_blocks_over_capacity(self, config: SchedulerConfig):
        config.rate_limit_per_second = 5.0
        s = SchedulerImpl(config)
        await s.start(config)

        allowed = 0
        for _ in range(20):
            if await s.check_rate_limit():
                allowed += 1

        assert allowed <= 8
        await s.stop()


class TestTokenBucket:
    @pytest.mark.asyncio
    async def test_initial_tokens_equal_capacity(self):
        tb = TokenBucket(rate=10.0, capacity=10.0)
        assert tb.tokens == 10.0

    @pytest.mark.asyncio
    async def test_acquire_reduces_tokens(self):
        tb = TokenBucket(rate=10.0, capacity=10.0)
        result = await tb.acquire(3.0)
        assert result is True
        assert tb.tokens == 7.0

    @pytest.mark.asyncio
    async def test_acquire_fails_when_insufficient(self):
        tb = TokenBucket(rate=10.0, capacity=5.0)
        result = await tb.acquire(6.0)
        assert result is False

    @pytest.mark.asyncio
    async def test_tokens_refill_over_time(self):
        tb = TokenBucket(rate=100.0, capacity=100.0)
        await tb.acquire(100.0)
        assert tb.tokens == 0.0

        await asyncio.sleep(0.05)

        result = await tb.acquire(1.0)
        assert result is True

    @pytest.mark.asyncio
    async def test_check_does_not_consume_token(self):
        tb = TokenBucket(rate=10.0, capacity=10.0)
        result = await tb.check()
        assert result is True
        assert tb.tokens == 10.0

    @pytest.mark.asyncio
    async def test_get_state_returns_info(self):
        tb = TokenBucket(rate=50.0, capacity=100.0)
        state = tb.get_state()
        assert state["rate"] == 50.0
        assert state["capacity"] == 100.0
        assert "tokens" in state

    @pytest.mark.asyncio
    async def test_wait_and_acquire_blocks_until_available(self):
        tb = TokenBucket(rate=1000.0, capacity=5.0)
        for _ in range(5):
            await tb.acquire(1.0)

        start = time.monotonic()
        await tb.wait_and_acquire(1.0)
        elapsed = time.monotonic() - start
        assert elapsed < 0.1
