import pytest
from unittest.mock import AsyncMock, MagicMock

from prome.brains import Archivist, InferenceLeakError, LLMTimeoutError


class TestArchivist:
    @pytest.mark.asyncio
    async def test_observe_success(self, mock_store, mock_llm, mock_state, mock_action_result):
        mock_llm.chat.return_value = "- Button is visible\n- Page loaded successfully"
        archivist = Archivist(mock_store, mock_llm)

        log_id = await archivist.observe(mock_state, mock_action_result)

        assert log_id is not None
        mock_llm.chat.assert_called_once()
        call_args = mock_llm.chat.call_args
        assert call_args.kwargs["temperature"] == 0.0
        mock_store.save_log.assert_called_once()

    @pytest.mark.asyncio
    async def test_archivist_rejects_maybe(self, mock_store, mock_llm, mock_state, mock_action_result):
        mock_llm.chat.return_value = "- maybe works\n- probably correct"
        archivist = Archivist(mock_store, mock_llm)

        with pytest.raises(InferenceLeakError) as exc_info:
            await archivist.observe(mock_state, mock_action_result)

        assert "maybe" in str(exc_info.value.keyword).lower()

    @pytest.mark.asyncio
    async def test_archivist_rejects_probably(self, mock_store, mock_llm, mock_state, mock_action_result):
        mock_llm.chat.return_value = "- probably works"
        archivist = Archivist(mock_store, mock_llm)

        with pytest.raises(InferenceLeakError):
            await archivist.observe(mock_state, mock_action_result)

    @pytest.mark.asyncio
    async def test_archivist_rejects_should(self, mock_store, mock_llm, mock_state, mock_action_result):
        mock_llm.chat.return_value = "- 应该可以工作"
        archivist = Archivist(mock_store, mock_llm)

        with pytest.raises(InferenceLeakError):
            await archivist.observe(mock_state, mock_action_result)

    @pytest.mark.asyncio
    async def test_archivist_temperature_zero(self, mock_store, mock_llm, mock_state, mock_action_result):
        mock_llm.chat.return_value = "- fact 1\n- fact 2"
        archivist = Archivist(mock_store, mock_llm)

        await archivist.observe(mock_state, mock_action_result)

        call_args = mock_llm.chat.call_args
        assert call_args.kwargs["temperature"] == 0.0

    @pytest.mark.asyncio
    async def test_archivist_timeout(self, mock_store, mock_llm, mock_state, mock_action_result):
        async def slow_chat(*args, **kwargs):
            import asyncio
            await asyncio.sleep(15)
            return "- fact"

        mock_llm.chat = slow_chat
        archivist = Archivist(mock_store, mock_llm)

        with pytest.raises(LLMTimeoutError):
            await archivist.observe(mock_state, mock_action_result)
