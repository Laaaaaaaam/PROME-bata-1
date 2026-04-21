import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from prome.distillation import L0L1, L1L2, L2L3, DistillationEngine, extract_chain
from prome.core.event_bus import UnifiedEventBus, EventType, reset_event_bus


class TestL0L1:
    @pytest.mark.asyncio
    async def test_idempotent(self, mock_store, mock_chroma, mock_llm):
        mock_chroma.exists = AsyncMock(return_value=True)
        l0l1 = L0L1(mock_store, mock_chroma, mock_llm)
        result = await l0l1.distill("state12345678", ["game1"])
        assert result == "l1_state1234567"
        mock_llm.chat.assert_not_called()

    @pytest.mark.asyncio
    async def test_retry_backoff(self, mock_store, mock_chroma):
        mock_llm = MagicMock()
        call_times = []
        call_count = 0
        
        async def failing_chat(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            call_times.append(asyncio.get_event_loop().time())
            raise Exception("LLM error")
        
        mock_llm.chat = failing_chat
        l0l1 = L0L1(mock_store, mock_chroma, mock_llm)
        
        with patch('asyncio.sleep', new_callable=AsyncMock) as mock_sleep:
            mock_sleep.return_value = None
            result = await l0l1.distill("state12345678", ["game1"])
            assert result is None
            
            assert call_count >= 3
            assert mock_sleep.call_count >= 2
            
            for i in range(min(2, mock_sleep.call_count)):
                expected = 2 ** i
                actual = mock_sleep.call_args_list[i][0][0]
                assert actual == expected, f"Backoff delay mismatch at call {i}: expected {expected}, got {actual}"

    @pytest.mark.asyncio
    async def test_successful_distillation(self, mock_store, mock_chroma, mock_llm):
        l0l1 = L0L1(mock_store, mock_chroma, mock_llm)
        result = await l0l1.distill("state12345678", ["game1", "digital"])
        assert result == "l1_state1234567"
        mock_chroma.add.assert_called_once()
        call_args = mock_chroma.add.call_args
        assert call_args[0][0] == "l1_room"
        assert call_args[0][3] == "l1_state1234567"


class TestL1L2:
    @pytest.mark.asyncio
    async def test_idempotent(self, mock_chroma, mock_llm):
        mock_chroma.exists = AsyncMock(return_value=True)
        l1l2 = L1L2(mock_chroma, mock_llm)
        result = await l1l2.distill("session12345678", "game1")
        assert result == "l2_session12345"
        mock_llm.chat.assert_not_called()

    @pytest.mark.asyncio
    async def test_successful_distillation(self, mock_chroma, mock_llm):
        mock_chroma.query = AsyncMock(return_value=[
            {"id": "doc1", "document": "Room facts here"}
        ])
        l1l2 = L1L2(mock_chroma, mock_llm)
        result = await l1l2.distill("session12345678", "game1")
        assert result == "l2_session12345"
        mock_chroma.add.assert_called_once()


class TestL2L3:
    @pytest.mark.asyncio
    async def test_l3_threshold_4games(self, mock_chroma, mock_graph, mock_llm):
        mock_chroma.query = AsyncMock(return_value=[
            {"metadata": {"app_name": f"game{i}"}} for i in range(4)
        ])
        l2l3 = L2L3(mock_chroma, mock_graph, mock_llm)
        result = await l2l3.check()
        assert result is False
        mock_graph.add_entity.assert_not_called()

    @pytest.mark.asyncio
    async def test_l3_threshold_5games(self, mock_chroma, mock_graph, mock_llm):
        mock_chroma.query = AsyncMock(return_value=[
            {"metadata": {"app_name": f"game{i}"}, "document": f"- strategy {i}"} for i in range(5)
        ])
        
        call_seq = [
            "原则1\n原则2\n原则3",
            "0.9", "0.85", "0.92", "0.88", "0.91",
            "0.9", "0.88",
        ]
        call_idx = 0
        
        async def chat_seq(*args, **kwargs):
            nonlocal call_idx
            resp = call_seq[call_idx % len(call_seq)]
            call_idx += 1
            return resp
        
        mock_llm.chat = chat_seq
        
        l2l3 = L2L3(mock_chroma, mock_graph, mock_llm)
        result = await l2l3.check()
        assert result is True
        mock_graph.add_entity.assert_called_once()


class TestProtocol:
    @pytest.mark.asyncio
    async def test_chain_maxdepth(self):
        mock_chroma = MagicMock()
        mock_chroma.exists = AsyncMock(return_value=True)
        mock_chroma.query = AsyncMock(return_value=[
            {"metadata": {"sources": '["child1"]'}}
        ])
        
        result = await extract_chain("doc1", mock_chroma, depth=11)
        assert result == []

    @pytest.mark.asyncio
    async def test_chain_depth_10_processes(self):
        mock_chroma = MagicMock()
        mock_chroma.exists = AsyncMock(return_value=True)
        mock_chroma.query = AsyncMock(return_value=[
            {"metadata": {"sources": '[]'}}
        ])
        
        result = await extract_chain("doc1", mock_chroma, depth=10)
        assert "doc1" in result

    @pytest.mark.asyncio
    async def test_chain_circular(self):
        mock_chroma = MagicMock()
        mock_chroma.exists = AsyncMock(return_value=True)
        mock_chroma.query = AsyncMock(return_value=[
            {"metadata": {"sources": '["doc1"]'}}
        ])
        
        result = await extract_chain("doc1", mock_chroma)
        assert "doc1" in result


class TestDistillationEngine:
    @pytest.fixture(autouse=True)
    def setup(self):
        reset_event_bus()
        yield
        reset_event_bus()

    @pytest.mark.asyncio
    async def test_on_room(self, mock_store, mock_chroma, mock_graph, mock_llm):
        bus = UnifiedEventBus()
        engine = DistillationEngine(bus, mock_store, mock_chroma, mock_graph, mock_llm)
        await bus.publish(EventType.STATE_EXPLORED_ROOM, {
            "state_id": "state123456789",
            "env": ["game1"],
            "app_name": "game1"
        })
        mock_chroma.add.assert_called()

    @pytest.mark.asyncio
    async def test_on_session(self, mock_store, mock_chroma, mock_graph, mock_llm):
        mock_chroma.query = AsyncMock(return_value=[
            {"metadata": {"app_name": f"game{i}"}} for i in range(5)
        ])
        bus = UnifiedEventBus()
        engine = DistillationEngine(bus, mock_store, mock_chroma, mock_graph, mock_llm)
        await bus.publish(EventType.GAME_SESSION_END, {
            "session_id": "session12345678",
            "app_name": "game1"
        })
        assert mock_chroma.add.call_count >= 1
