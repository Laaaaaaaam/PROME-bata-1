import pytest
import pytest_asyncio
import numpy as np
import asyncio
import time

from prome.perception import (
    PerceptionPipeline,
    reset_pipeline,
    FrameResult,
    ScreenCapture,
    YOLODetector,
    PaddleOCREngine,
    ElementExtractor,
    compute_state_id,
    FallbackProcessor,
)
from prome.world_state import Element, ElementType, Affordance


def has_ultralytics():
    try:
        import ultralytics
        return True
    except ImportError:
        return False


def has_paddleocr():
    try:
        import paddleocr
        return True
    except ImportError:
        return False


class TestPerceptionPipelineSingleton:
    def test_singleton_instance(self, pipeline):
        pipeline2 = PerceptionPipeline()
        assert pipeline is pipeline2

    def test_singleton_init_once(self, pipeline):
        assert pipeline._init is True
        pipeline2 = PerceptionPipeline()
        assert pipeline2._init is True

    def test_reset_singleton(self, pipeline):
        assert PerceptionPipeline._instance is pipeline
        reset_pipeline()
        assert PerceptionPipeline._instance is None
        
        new_pipeline = PerceptionPipeline()
        assert new_pipeline is not pipeline
        reset_pipeline()


class TestPerceptionPipelineEnv:
    def test_set_env(self, pipeline, sample_env):
        pipeline.set_env(sample_env)
        assert pipeline.env == sample_env

    def test_process_without_env_raises(self, pipeline):
        with pytest.raises(RuntimeError, match="未set_env"):
            asyncio.run(pipeline.process())


class TestPerceptionPipelineWarmup:
    @pytest.mark.asyncio
    async def test_warmup_fallback(self, pipeline, sample_env, monkeypatch):
        def mock_init_model(self):
            raise RuntimeError("Mock error")
        
        monkeypatch.setattr(YOLODetector, "_init_model", mock_init_model)
        
        pipeline.set_env(sample_env)
        await pipeline.warmup()
        
        assert pipeline.fallback_mode is True
        assert pipeline.fallback_processor is not None

    @pytest.mark.asyncio
    @pytest.mark.skipif(not has_ultralytics() or not has_paddleocr(), reason="需要安装ultralytics和paddleocr")
    async def test_warmup_success(self, pipeline, sample_env):
        pipeline.set_env(sample_env)
        await pipeline.warmup()
        
        assert pipeline.fallback_mode is False
        assert pipeline.detector is not None
        assert pipeline.ocr is not None


class TestPerceptionPipelineFrameDedup:
    @pytest.mark.asyncio
    async def test_frame_dedup_same_image(self, pipeline, sample_env):
        pipeline.set_env(sample_env)
        await pipeline.warmup()
        
        class MockCapture:
            def __init__(self):
                self.call_count = 0
                self._img = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
            
            def grab(self, region=None):
                self.call_count += 1
                return self._img.copy()
        
        pipeline.capture = MockCapture()
        
        result1 = await pipeline.process()
        result2 = await pipeline.process()
        
        assert result1.used_cache is False
        assert result2.used_cache is True
        assert result2.latency_ms < 1

    @pytest.mark.asyncio
    async def test_frame_dedup_different_image(self, pipeline, sample_env):
        pipeline.set_env(sample_env)
        await pipeline.warmup()
        
        class MockCapture:
            def __init__(self):
                self.call_count = 0
            
            def grab(self, region=None):
                self.call_count += 1
                return np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
        
        pipeline.capture = MockCapture()
        
        result1 = await pipeline.process()
        result2 = await pipeline.process()
        
        assert result1.used_cache is False
        assert result2.used_cache is False


class TestPerceptionPipelineLatency:
    @pytest.mark.asyncio
    async def test_latency_p50(self, pipeline, sample_env, benchmark_iterations):
        pipeline.set_env(sample_env)
        await pipeline.warmup()
        
        class MockCapture:
            def __init__(self):
                self.counter = 0
            
            def grab(self, region=None):
                self.counter += 1
                return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        pipeline.capture = MockCapture()
        
        latencies = []
        
        for _ in range(benchmark_iterations):
            result = await pipeline.process()
            latencies.append(result.latency_ms)
        
        latencies.sort()
        p50_index = len(latencies) // 2
        p50 = latencies[p50_index]
        
        print(f"\nLatency P50: {p50:.2f}ms")
        print(f"Latency P95: {latencies[int(len(latencies) * 0.95)]:.2f}ms")
        print(f"Latency Min: {min(latencies):.2f}ms")
        print(f"Latency Max: {max(latencies):.2f}ms")
        
        assert p50 < 50, f"P50 latency {p50}ms exceeds 50ms target"


class TestScreenCapture:
    def test_capture_init(self):
        capture = ScreenCapture()
        assert capture._mss is not None
        capture.close()

    def test_capture_grab(self):
        capture = ScreenCapture()
        img = capture.grab()
        
        assert img is not None
        assert img.ndim == 3
        assert img.shape[2] == 3
        capture.close()


class TestYOLODetector:
    @pytest.mark.skipif(not has_ultralytics(), reason="需要安装ultralytics")
    def test_detector_init(self):
        detector = YOLODetector()
        assert detector.model is not None

    @pytest.mark.skipif(not has_ultralytics(), reason="需要安装ultralytics")
    def test_detector_detect(self, sample_image):
        detector = YOLODetector()
        boxes = detector.detect(sample_image)
        
        assert isinstance(boxes, list)


class TestPaddleOCREngine:
    @pytest.mark.skipif(not has_paddleocr(), reason="需要安装paddleocr")
    def test_ocr_init(self):
        ocr = PaddleOCREngine()
        assert ocr.ocr is not None

    @pytest.mark.skipif(not has_paddleocr(), reason="需要安装paddleocr")
    def test_ocr_recognize(self, sample_image_small):
        ocr = PaddleOCREngine()
        results = ocr.recognize(sample_image_small)
        
        assert isinstance(results, list)

    @pytest.mark.skipif(not has_paddleocr(), reason="需要安装paddleocr")
    def test_ocr_recognize_batch(self, sample_image_small):
        ocr = PaddleOCREngine()
        crops = [sample_image_small, sample_image_small]
        results = ocr.recognize_batch(crops)
        
        assert isinstance(results, list)
        assert len(results) == 2


class TestElementExtractor:
    def test_merge_boxes_texts(self, sample_boxes, sample_texts):
        extractor = ElementExtractor()
        elements = extractor.merge(sample_boxes, sample_texts)
        
        assert len(elements) == 2
        assert elements[0].type == ElementType.BUTTON
        assert elements[0].name == "button"
        assert elements[1].type == ElementType.ICON
        assert elements[1].name == "icon_1"

    def test_merge_empty(self):
        extractor = ElementExtractor()
        elements = extractor.merge([], [])
        
        assert len(elements) == 0


class TestStateBuilder:
    def test_compute_state_id(self):
        elements = [
            Element(
                type=ElementType.BUTTON,
                name="test",
                position=(0, 0, 100, 50),
                affordances=[Affordance.CLICKABLE],
            )
        ]
        env = ["desktop"]
        
        state_id = compute_state_id(elements, env)
        
        assert len(state_id) == 16
        assert all(c in "0123456789abcdef" for c in state_id)

    def test_compute_state_id_deterministic(self):
        elements = [
            Element(
                type=ElementType.BUTTON,
                name="test",
                position=(0, 0, 100, 50),
                affordances=[Affordance.CLICKABLE],
            )
        ]
        env = ["desktop"]
        
        state_id1 = compute_state_id(elements, env)
        state_id2 = compute_state_id(elements, env)
        
        assert state_id1 == state_id2


class TestFallbackProcessor:
    @pytest.mark.skipif(not has_paddleocr(), reason="需要安装paddleocr")
    def test_fallback_init(self):
        processor = FallbackProcessor()
        assert processor.ocr is not None

    def test_fallback_process(self, sample_image_small):
        processor = FallbackProcessor()
        elements = processor.process(sample_image_small)
        
        assert isinstance(elements, list)
