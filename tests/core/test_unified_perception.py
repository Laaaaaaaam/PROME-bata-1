import pytest
from unittest.mock import MagicMock, patch, AsyncMock
import numpy as np

from prome.core.unified_perception import (
    UnifiedPerceptionSystem,
    PerceptionMode,
    PerceptionResult,
)


class TestPerceptionResult:
    def test_default_values(self):
        result = PerceptionResult()
        assert result.elements == []
        assert result.state_id == ""
        assert result.latency_ms == 0.0
        assert result.used_cache is False
        assert result.mode == ""
        assert result.image is None
        assert result.metadata == {}

    def test_custom_values(self):
        result = PerceptionResult(
            elements=[1, 2, 3],
            state_id="abc123",
            latency_ms=50.0,
            used_cache=True,
            mode="yolo_ocr",
            metadata={"key": "value"},
        )
        assert len(result.elements) == 3
        assert result.state_id == "abc123"
        assert result.latency_ms == 50.0
        assert result.used_cache is True
        assert result.mode == "yolo_ocr"

    def test_to_dict(self):
        result = PerceptionResult(
            elements=[1, 2],
            state_id="test_id",
            mode="yolo_ocr",
        )
        d = result.to_dict()
        assert d["state_id"] == "test_id"
        assert d["mode"] == "yolo_ocr"
        assert d["element_count"] == 2

    def test_to_frame_result(self):
        from prome.perception.types import FrameResult
        result = PerceptionResult(
            elements=[1, 2],
            state_id="test_id",
            latency_ms=100.0,
            used_cache=True,
        )
        frame = result.to_frame_result()
        assert isinstance(frame, FrameResult)
        assert frame.state_id == "test_id"
        assert frame.latency_ms == 100.0


class TestUnifiedPerceptionSystem:
    def test_init_default(self):
        ps = UnifiedPerceptionSystem()
        assert ps.mode == PerceptionMode.YOLO_OCR
        assert ps._llm_provider is None
        assert ps._warmed_up is False

    def test_init_with_mode(self):
        ps = UnifiedPerceptionSystem(mode=PerceptionMode.LLM)
        assert ps.mode == PerceptionMode.LLM

    def test_set_mode(self):
        ps = UnifiedPerceptionSystem()
        ps.set_mode(PerceptionMode.HYBRID)
        assert ps.mode == PerceptionMode.HYBRID

    def test_set_env(self):
        ps = UnifiedPerceptionSystem()
        ps.set_env(["web", "desktop"])
        assert ps._env == ["web", "desktop"]

    def test_capture_no_capture(self):
        ps = UnifiedPerceptionSystem()
        result = ps.capture()
        assert result is None

    def test_capture_with_mock_capture(self):
        ps = UnifiedPerceptionSystem()
        mock_capture = MagicMock()
        fake_img = np.zeros((100, 100, 3), dtype=np.uint8)
        mock_capture.grab.return_value = fake_img
        ps._capture = mock_capture

        result = ps.capture()
        assert result is not None
        mock_capture.grab.assert_called_once()

    def test_analyze_no_llm(self):
        ps = UnifiedPerceptionSystem()
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(ps.analyze())
        assert result["success"] is False
        assert "LLM" in result["error"]

    def test_analyze_no_image_no_capture(self):
        mock_llm = MagicMock()
        ps = UnifiedPerceptionSystem(llm_provider=mock_llm)
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(ps.analyze())
        assert result["success"] is False

    def test_perceive_result_mode_set(self):
        ps = UnifiedPerceptionSystem()
        ps._warmed_up = True
        ps._pipeline = None
        ps._capture = None

        import asyncio
        result = asyncio.get_event_loop().run_until_complete(ps.perceive())
        assert result.mode == PerceptionMode.YOLO_OCR.value


class TestPerceptionMode:
    def test_mode_values(self):
        assert PerceptionMode.YOLO_OCR.value == "yolo_ocr"
        assert PerceptionMode.LLM.value == "llm"
        assert PerceptionMode.HYBRID.value == "hybrid"
        assert PerceptionMode.FALLBACK.value == "fallback"
