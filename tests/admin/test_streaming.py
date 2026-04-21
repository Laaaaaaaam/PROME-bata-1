import asyncio
import os
import tempfile
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from prome.admin.tasks import _run_distill, build_prompt


class TestStreamingProgress:
    @pytest.mark.asyncio
    async def test_streaming_progress_with_llm(self, master_key: str) -> None:
        progress_events = []
        
        async def prog(pct: int, stage: str):
            progress_events.append({"pct": pct, "stage": stage})
        
        async def mock_chat_stream(prompt):
            for i in range(10):
                yield f"chunk_{i}"
        
        mock_llm = MagicMock()
        mock_llm.chat_stream = mock_chat_stream
        
        await _run_distill("l1", prog, distiller=None, llm=mock_llm)
        
        assert len(progress_events) >= 5
        assert progress_events[0]["pct"] == 5
        assert progress_events[0]["stage"] == "fetch"
        
        pcts = [e["pct"] for e in progress_events]
        assert 5 in pcts
        assert 100 in pcts

    @pytest.mark.asyncio
    async def test_streaming_progress_without_llm(self, master_key: str) -> None:
        progress_events = []
        
        async def prog(pct: int, stage: str):
            progress_events.append({"pct": pct, "stage": stage})
        
        mock_distiller = MagicMock()
        mock_distiller.fetch = AsyncMock(return_value=["log1", "log2"])
        mock_distiller.save = AsyncMock()
        
        await _run_distill("l1", prog, distiller=mock_distiller, llm=None)
        
        assert len(progress_events) >= 5
        assert progress_events[-1]["pct"] == 100
        assert progress_events[-1]["stage"] == "done"

    @pytest.mark.asyncio
    async def test_streaming_progress_smooth(self, master_key: str) -> None:
        progress_events = []
        
        async def prog(pct: int, stage: str):
            progress_events.append({"pct": pct, "stage": stage})
        
        async def mock_chat_stream(prompt):
            for i in range(20):
                yield f"chunk_{i}"
        
        mock_llm = MagicMock()
        mock_llm.chat_stream = mock_chat_stream
        
        await _run_distill("l1", prog, distiller=None, llm=mock_llm)
        
        pcts = [e["pct"] for e in progress_events]
        
        for i in range(1, len(pcts)):
            assert pcts[i] >= pcts[i-1] or pcts[i] == 100

    @pytest.mark.asyncio
    async def test_streaming_error_handling(self, master_key: str) -> None:
        progress_events = []
        
        async def prog(pct: int, stage: str):
            progress_events.append({"pct": pct, "stage": stage})
        
        async def mock_chat_stream(prompt):
            yield "chunk_1"
            raise Exception("LLM error")
        
        mock_llm = MagicMock()
        mock_llm.chat_stream = mock_chat_stream
        
        await _run_distill("l1", prog, distiller=None, llm=mock_llm)
        
        error_events = [e for e in progress_events if "error" in e["stage"]]
        assert len(error_events) >= 1


class TestBuildPrompt:
    def test_build_prompt_string(self, master_key: str) -> None:
        result = build_prompt("test prompt")
        assert result == "test prompt"

    def test_build_prompt_list(self, master_key: str) -> None:
        result = build_prompt(["log1", "log2", "log3"])
        assert result == "log1\nlog2\nlog3"

    def test_build_prompt_empty(self, master_key: str) -> None:
        result = build_prompt([])
        assert result == ""

    def test_build_prompt_dict(self, master_key: str) -> None:
        result = build_prompt({"key": "value"})
        assert "key" in result or "value" in result
