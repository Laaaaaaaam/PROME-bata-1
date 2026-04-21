import asyncio
import os
import threading
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from prome.core.event_bus import (
    UnifiedEventBus,
    EventType,
    Event,
    get_bus,
    reset_event_bus
)
from prome.core.exploration_tracker import ExplorationTracker
from prome.meta.controller import (
    MetaController,
    MetaConfig,
    SessionManager,
    LLMAdapter,
    LLMClient
)
from prome.distillation.engine import DistillationEngine, DistillationStats
from prome.loops.orchestrator import ThreeLoopOrchestrator


class TestUnifiedEventBus:
    @pytest.mark.asyncio
    async def test_singleton_pattern(self):
        bus1 = get_bus()
        bus2 = get_bus()
        assert bus1 is bus2

    @pytest.mark.asyncio
    async def test_singleton_reset(self):
        bus1 = get_bus()
        reset_event_bus()
        bus2 = get_bus()
        assert bus1 is not bus2

    def test_thread_safe_singleton(self):
        instances = []

        def create_instance():
            instances.append(get_bus())

        threads = [threading.Thread(target=create_instance) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert all(inst is instances[0] for inst in instances)

    @pytest.mark.asyncio
    async def test_subscribe_and_publish(self):
        bus = get_bus()
        received = []

        async def handler(data):
            received.append(data)

        await bus.subscribe(EventType.SKILL_LEARNED, handler)
        await bus.publish(EventType.SKILL_LEARNED, {"skill": "test_skill"})

        assert len(received) == 1
        assert received[0]["skill"] == "test_skill"

    @pytest.mark.asyncio
    async def test_sync_handler(self):
        bus = get_bus()
        received = []

        def sync_handler(data):
            received.append(data)

        bus.subscribe_sync(EventType.SKILL_LEARNED, sync_handler)
        await bus.publish(EventType.SKILL_LEARNED, {"skill": "sync_skill"})

        assert len(received) == 1

    @pytest.mark.asyncio
    async def test_concurrent_handlers(self):
        bus = get_bus()
        order = []

        async def slow_handler(data):
            await asyncio.sleep(0.1)
            order.append("slow")

        async def fast_handler(data):
            order.append("fast")

        await bus.subscribe(EventType.SKILL_LEARNED, slow_handler, priority=1)
        await bus.subscribe(EventType.SKILL_LEARNED, fast_handler, priority=0)
        await bus.publish(EventType.SKILL_LEARNED, {"test": "concurrent"})

        assert "fast" in order
        assert "slow" in order

    @pytest.mark.asyncio
    async def test_duplicate_handler_prevention(self):
        bus = get_bus()
        call_count = [0]

        async def handler(data):
            call_count[0] += 1

        await bus.subscribe(EventType.SKILL_LEARNED, handler)
        await bus.subscribe(EventType.SKILL_LEARNED, handler)

        await bus.publish(EventType.SKILL_LEARNED, {"test": 1})
        assert call_count[0] == 1

    @pytest.mark.asyncio
    async def test_event_history(self):
        bus = get_bus()

        await bus.subscribe(EventType.SKILL_LEARNED, lambda x: None)
        await bus.publish(EventType.SKILL_LEARNED, {"skill": "s1"})
        await bus.publish(EventType.SKILL_LEARNED, {"skill": "s2"})
        await bus.publish(EventType.STATE_EXPLORED_ROOM, {"count": 100})

        history = bus.get_history()
        assert len(history) == 3

        skill_history = bus.get_history(EventType.SKILL_LEARNED)
        assert len(skill_history) == 2

    @pytest.mark.asyncio
    async def test_publish_nowait_with_loop(self):
        bus = get_bus()
        received = []

        async def handler(data):
            received.append(data)

        await bus.subscribe(EventType.SKILL_LEARNED, handler)

        async def run_in_loop():
            bus.publish_nowait(EventType.SKILL_LEARNED, {"test": "nowait"})
            await asyncio.sleep(0.1)

        await run_in_loop()
        assert len(received) == 1

    def test_publish_nowait_without_loop(self):
        bus = get_bus()
        received = []

        def sync_handler(data):
            received.append(data)

        bus.subscribe_sync(EventType.SKILL_LEARNED, sync_handler)
        bus.publish_nowait(EventType.SKILL_LEARNED, {"test": "sync"})

        assert len(received) == 1

    def test_reset_blocked_in_production(self):
        os.environ["PROME_ENV"] = "production"
        try:
            with pytest.raises(RuntimeError, match="禁止在生产环境重置EventBus"):
                reset_event_bus()
        finally:
            os.environ.pop("PROME_ENV", None)


class TestExplorationTracker:
    @pytest.mark.asyncio
    async def test_check_and_publish_when_explored(self):
        bus = get_bus()
        tracker = ExplorationTracker()
        events_received = []

        async def handler(data):
            events_received.append(data)

        await bus.subscribe(EventType.STATE_EXPLORED_ROOM, handler)

        result = await tracker.check_and_publish(
            bus, "state123", 1.0, ["game1"], "test_app"
        )

        assert result is True
        assert len(events_received) == 1

    @pytest.mark.asyncio
    async def test_no_publish_when_not_fully_explored(self):
        bus = get_bus()
        tracker = ExplorationTracker()
        events_received = []

        async def handler(data):
            events_received.append(data)

        await bus.subscribe(EventType.STATE_EXPLORED_ROOM, handler)

        result = await tracker.check_and_publish(
            bus, "state123", 0.5, ["game1"], "test_app"
        )

        assert result is False
        assert len(events_received) == 0

    @pytest.mark.asyncio
    async def test_no_duplicate_publish(self):
        bus = get_bus()
        tracker = ExplorationTracker()
        events_received = []

        async def handler(data):
            events_received.append(data)

        await bus.subscribe(EventType.STATE_EXPLORED_ROOM, handler)

        result1 = await tracker.check_and_publish(
            bus, "state123", 1.0, ["game1"], "test_app"
        )
        result2 = await tracker.check_and_publish(
            bus, "state123", 1.0, ["game1"], "test_app"
        )

        assert result1 is True
        assert result2 is False
        assert len(events_received) == 1

    @pytest.mark.asyncio
    async def test_reset(self):
        tracker = ExplorationTracker()
        await tracker.check_and_publish(
            get_bus(), "state1", 1.0, ["game1"], "app"
        )
        assert tracker.published_count == 1
        tracker.reset()
        assert tracker.published_count == 0

    @pytest.mark.asyncio
    async def test_increment_and_check_at_threshold(self):
        bus = get_bus()
        tracker = ExplorationTracker(count_threshold=100)
        events_received = []

        async def handler(data):
            events_received.append(data)

        await bus.subscribe(EventType.STATE_EXPLORED_100, handler)

        for i in range(99):
            result = await tracker.increment_and_check(
                bus, f"state{i}", ["game1"], "test_app"
            )
            assert result is False
        
        result = await tracker.increment_and_check(
            bus, "state99", ["game1"], "test_app"
        )
        assert result is True
        assert len(events_received) == 1
        assert events_received[0]["explored_count"] == 100

    @pytest.mark.asyncio
    async def test_increment_and_check_multiple_thresholds(self):
        bus = get_bus()
        tracker = ExplorationTracker(count_threshold=100)
        events_received = []

        async def handler(data):
            events_received.append(data)

        await bus.subscribe(EventType.STATE_EXPLORED_100, handler)

        for i in range(250):
            await tracker.increment_and_check(
                bus, f"state{i}", ["game1"], "test_app"
            )

        assert tracker.explored_count == 250
        assert len(events_received) == 2
        assert events_received[0]["explored_count"] == 100
        assert events_received[1]["explored_count"] == 200

    @pytest.mark.asyncio
    async def test_increment_and_check_no_duplicate_at_same_threshold(self):
        bus = get_bus()
        tracker = ExplorationTracker(count_threshold=100)
        events_received = []

        async def handler(data):
            events_received.append(data)

        await bus.subscribe(EventType.STATE_EXPLORED_100, handler)

        for i in range(100):
            await tracker.increment_and_check(
                bus, f"state{i}", ["game1"], "test_app"
            )

        assert len(events_received) == 1
        
        for i in range(100, 150):
            await tracker.increment_and_check(
                bus, f"state{i}", ["game1"], "test_app"
            )

        assert len(events_received) == 1

    @pytest.mark.asyncio
    async def test_custom_threshold(self):
        bus = get_bus()
        tracker = ExplorationTracker(count_threshold=50)
        events_received = []

        async def handler(data):
            events_received.append(data)

        await bus.subscribe(EventType.STATE_EXPLORED_100, handler)

        for i in range(50):
            await tracker.increment_and_check(
                bus, f"state{i}", ["game1"], "test_app"
            )

        assert len(events_received) == 1
        assert events_received[0]["explored_count"] == 50


class TestSessionManager:
    @pytest.mark.asyncio
    async def test_start_session(self):
        bus = get_bus()
        manager = SessionManager(bus)
        session_id = await manager.start_session("test_app")

        assert session_id is not None
        assert manager.session_id == session_id
        assert manager.is_active
        assert manager.app_name == "test_app"

    @pytest.mark.asyncio
    async def test_end_session_publishes_event(self):
        bus = get_bus()
        manager = SessionManager(bus)
        events_received = []

        async def handler(data):
            events_received.append(data)

        await bus.subscribe(EventType.GAME_SESSION_END, handler)

        await manager.start_session("test_app")
        await manager.end_session("test_app")

        assert len(events_received) == 1
        assert events_received[0]["app_name"] == "test_app"

    @pytest.mark.asyncio
    async def test_end_session_clears_state(self):
        bus = get_bus()
        manager = SessionManager(bus)
        await manager.start_session("test_app")
        assert manager.is_active

        await manager.end_session("test_app")
        assert not manager.is_active
        assert manager.session_id is None


class TestDistillationEngineIntegration:
    @pytest.mark.asyncio
    async def test_event_triggered_l0_l1_distillation(self, mock_store, mock_chroma, mock_graph, mock_llm):
        bus = get_bus()
        engine = DistillationEngine(
            bus=bus,
            store=mock_store,
            chroma=mock_chroma,
            graph=mock_graph,
            llm=mock_llm
        )

        await bus.publish(
            EventType.STATE_EXPLORED_ROOM,
            {"state_id": "state123456789", "env": ["game1"], "app_name": "game1"}
        )

        stats = engine.get_stats()
        assert stats["l0_l1_calls"] == 1

    @pytest.mark.asyncio
    async def test_state_explored_100_triggers_distillation(self, mock_store, mock_chroma, mock_graph, mock_llm):
        bus = get_bus()
        engine = DistillationEngine(
            bus=bus,
            store=mock_store,
            chroma=mock_chroma,
            graph=mock_graph,
            llm=mock_llm
        )

        await bus.publish(
            EventType.STATE_EXPLORED_100,
            {
                "state_id": "state123456789",
                "env": ["game1"],
                "app_name": "game1",
                "explored_count": 100
            }
        )

        stats = engine.get_stats()
        assert stats["l0_l1_calls"] == 1

    @pytest.mark.asyncio
    async def test_event_triggered_l1_l2_distillation(self, mock_store, mock_chroma, mock_graph, mock_llm):
        mock_chroma.query = AsyncMock(return_value=[
            {"metadata": {"app_name": f"game{i}"}} for i in range(5)
        ])

        bus = get_bus()
        engine = DistillationEngine(
            bus=bus,
            store=mock_store,
            chroma=mock_chroma,
            graph=mock_graph,
            llm=mock_llm
        )

        await bus.publish(
            EventType.GAME_SESSION_END,
            {"session_id": "session12345678", "app_name": "game1"}
        )

        stats = engine.get_stats()
        assert stats["l1_l2_calls"] == 1
        assert stats["l2_l3_calls"] == 1

    @pytest.mark.asyncio
    async def test_error_handling_in_on_room(self, mock_store, mock_chroma, mock_graph, mock_llm):
        mock_store.get_logs = AsyncMock(side_effect=Exception("DB error"))

        bus = get_bus()
        engine = DistillationEngine(
            bus=bus,
            store=mock_store,
            chroma=mock_chroma,
            graph=mock_graph,
            llm=mock_llm
        )

        await bus.publish(
            EventType.STATE_EXPLORED_ROOM,
            {"state_id": "state123456789", "env": ["game1"], "app_name": "game1"}
        )

        stats = engine.get_stats()
        assert stats["l0_l1_calls"] == 1
        assert len(stats["errors"]) == 1


class TestMetaControllerIntegration:
    def _create_mock_controller(self):
        config = MetaConfig(
            db_path="data/test_world_state.db",
            chroma_path="data/test_chroma",
            env=["test_game"]
        )
        with patch('prome.meta.controller.ChromaVectorDB') as mock_chroma_class:
            with patch('prome.meta.controller.SQLiteStore') as mock_store_class:
                mock_chroma = MagicMock()
                mock_store = MagicMock()
                mock_store.initialize = AsyncMock()
                mock_chroma_class.return_value = mock_chroma
                mock_store_class.return_value = mock_store

                controller = MetaController(config)
                controller._chroma_mock = mock_chroma
                controller._store_mock = mock_store
                return controller

    def test_event_bus_initialization(self):
        controller = self._create_mock_controller()
        assert controller.event_bus is not None
        assert isinstance(controller.event_bus, UnifiedEventBus)

    def test_exploration_tracker_initialization(self):
        controller = self._create_mock_controller()
        assert controller.exploration_tracker is not None
        assert isinstance(controller.exploration_tracker, ExplorationTracker)

    def test_session_manager_initialization(self):
        controller = self._create_mock_controller()
        assert controller.session_manager is not None
        assert isinstance(controller.session_manager, SessionManager)

    def test_distillation_engine_none_before_start(self):
        controller = self._create_mock_controller()
        assert controller.distillation_engine is None

    @pytest.mark.asyncio
    async def test_distillation_engine_initialized_after_start(self):
        controller = self._create_mock_controller()

        with patch.object(controller, '_loop', new_callable=AsyncMock):
            with patch.object(controller.perception, 'warmup', new_callable=AsyncMock):
                with patch.object(controller.perception, 'set_env'):
                    with patch.object(controller.graph, 'initialize', new_callable=AsyncMock):
                        await controller.start()

        assert controller.distillation_engine is not None
        assert isinstance(controller.distillation_engine, DistillationEngine)

    @pytest.mark.asyncio
    async def test_session_started_on_start(self):
        controller = self._create_mock_controller()

        with patch.object(controller, '_loop', new_callable=AsyncMock):
            with patch.object(controller.perception, 'warmup', new_callable=AsyncMock):
                with patch.object(controller.perception, 'set_env'):
                    with patch.object(controller.graph, 'initialize', new_callable=AsyncMock):
                        await controller.start()

        assert controller.session_manager.is_active

    @pytest.mark.asyncio
    async def test_session_ended_on_stop(self):
        controller = self._create_mock_controller()
        controller._store_mock.close = AsyncMock()
        events_received = []

        async def handler(data):
            events_received.append(data)

        controller.event_bus.subscribe_sync(EventType.GAME_SESSION_END, handler)

        with patch.object(controller, '_loop', new_callable=AsyncMock):
            with patch.object(controller.perception, 'warmup', new_callable=AsyncMock):
                with patch.object(controller.perception, 'set_env'):
                    with patch.object(controller.graph, 'initialize', new_callable=AsyncMock):
                        await controller.start()
                        await controller.stop()

        assert len(events_received) >= 1


class TestFullIntegration:
    @pytest.mark.asyncio
    async def test_exploration_triggers_distillation(self, mock_store, mock_chroma, mock_graph, mock_llm):
        bus = get_bus()
        engine = DistillationEngine(
            bus=bus,
            store=mock_store,
            chroma=mock_chroma,
            graph=mock_graph,
            llm=mock_llm
        )

        tracker = ExplorationTracker()
        await tracker.check_and_publish(bus, "state1", 1.0, ["game1"], "game1")

        stats = engine.get_stats()
        assert stats["l0_l1_calls"] == 1

    @pytest.mark.asyncio
    async def test_orchestrator_uses_same_event_bus(self):
        orchestrator1 = ThreeLoopOrchestrator()
        orchestrator2 = ThreeLoopOrchestrator()

        assert orchestrator1.event_bus is orchestrator2.event_bus
        assert orchestrator1.event_bus is get_bus()

    @pytest.mark.asyncio
    async def test_skill_learned_event_published(self):
        bus = get_bus()
        events_received = []

        async def handler(data):
            events_received.append(data)

        await bus.subscribe(EventType.SKILL_LEARNED, handler)

        mock_memory = MagicMock()
        mock_memory.store_log = MagicMock()
        mock_memory.store_hypothesis = MagicMock()

        orchestrator = ThreeLoopOrchestrator(
            memory_manager=mock_memory
        )

        with patch.object(orchestrator, '_run_inner_loop') as mock_inner:
            with patch.object(orchestrator, '_run_middle_loop') as mock_middle:
                with patch.object(orchestrator, '_run_outer_loop') as mock_outer:
                    mock_inner.return_value = {
                        "completed": False,
                        "new_state": MagicMock(),
                        "failed_logs": [MagicMock()]
                    }
                    mock_middle.return_value = {
                        "hypotheses": [MagicMock()]
                    }
                    mock_outer.return_value = {
                        "skills_registered": ["auto_new_skill"],
                        "hypotheses_distilled": 1,
                        "hypotheses_rejected": 0
                    }

                    from prome.core.schemas import State
                    initial_state = State(
                        state_id="test_state",
                        features={"task_type": "sorting", "objects": {}}
                    )
                    orchestrator.run_task(initial_state, "test goal")

        await asyncio.sleep(0.1)
        skill_events = [e for e in events_received if "skill_name" in e]
        assert len(skill_events) >= 1

    @pytest.mark.asyncio
    async def test_complete_flow_from_exploration_to_distillation(self, mock_store, mock_chroma, mock_graph, mock_llm):
        bus = get_bus()
        events_log = []

        async def log_event(data):
            events_log.append(data)

        await bus.subscribe(EventType.STATE_EXPLORED_ROOM, log_event)
        await bus.subscribe(EventType.GAME_SESSION_END, log_event)

        engine = DistillationEngine(
            bus=bus,
            store=mock_store,
            chroma=mock_chroma,
            graph=mock_graph,
            llm=mock_llm
        )

        tracker = ExplorationTracker()
        await tracker.check_and_publish(bus, "state1", 1.0, ["game1"], "game1")

        assert len(events_log) == 1

        manager = SessionManager(bus)
        await manager.start_session("game1")
        await manager.end_session("game1")

        assert len(events_log) == 2
