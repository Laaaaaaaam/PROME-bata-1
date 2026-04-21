"""
Middle Loop Integration Tests
Tests the complete Middle Loop flow: Error Analysis -> Hypothesis Generation -> Verification

Ref: docs/01-PROME需求基线.md §2.1 性能指标 SLA
- Middle Loop 检索延迟 < 100ms
- Middle Loop 特征提取延迟 < 50ms
- Middle Loop 假设生成延迟 < 5秒
- Middle Loop 存储延迟 < 50ms
"""
import pytest
import pytest_asyncio
import asyncio
import time
from datetime import datetime
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any, List

import sys
sys.path.insert(0, 'e:\\PROME\\prome-claw')

from core.engine import EngineImpl, IEngine
from core.types import (
    TaskInput, TaskOutput, EngineConfig, EngineState, LoopPhase,
    State, Action, ExecutionLog, Hypothesis
)
from memory.manager import MemoryManager, MemoryManagerConfig
from memory.context_ram import ContextRAMConfig, ExecutionLog as RAMExecutionLog, Hypothesis as RAMHypothesis
from memory.vector_db import VectorDBConfig
from memory.graph_db import GraphDBConfig
from monitor.metrics import MetricsImpl, MetricsConfig, MetricsBackend


class MockScheduler:
    def __init__(self):
        self.started = False
        self.tasks: List[Any] = []
    
    async def start(self, config):
        self.started = True
    
    async def stop(self):
        self.started = False
    
    async def schedule(self, task_id, priority, phase):
        self.tasks.append({"id": task_id, "priority": priority, "phase": phase})


class MockProxyManager:
    def __init__(self, fail_llm: bool = False, delay_ms: float = 10):
        self.fail_llm = fail_llm
        self.delay_ms = delay_ms
        self.call_count = 0
    
    async def generate(self, prompt: str, **kwargs) -> str:
        self.call_count += 1
        if self.fail_llm:
            raise Exception("LLM Provider failure simulated")
        await asyncio.sleep(self.delay_ms / 1000)
        return f"Mock LLM response for: {prompt[:50]}..."
    
    async def health_check(self) -> Dict[str, Any]:
        return {"status": "healthy" if not self.fail_llm else "unhealthy"}


class MockPluginManager:
    def __init__(self, skills: List[str] = None):
        self.skills = skills or ["grab", "move", "place", "observe", "analyze"]
    
    async def list_plugins(self) -> List[str]:
        return self.skills
    
    async def execute(self, skill_name: str, **kwargs) -> Dict[str, Any]:
        return {"success": True, "result": f"Executed {skill_name}"}
    
    async def check_safety(self, code: str) -> Any:
        class SafetyResult:
            passed = True
        return SafetyResult()
    
    async def evaluate(self, skill_name: str) -> Dict[str, Any]:
        return {"total_score": 0.85, "grade": "ACCEPTABLE", "scores": {}}
    
    async def generate_dynamic(self, hypothesis: Dict, rl_result: Dict) -> str:
        return f"auto_skill_{uuid4().hex[:8]}"


class MockMetrics:
    def __init__(self):
        self.counters: Dict[str, float] = {}
        self.histograms: Dict[str, List[float]] = {}
        self.gauges: Dict[str, float] = {}
    
    def counter(self, name: str, labels: Dict[str, str] = None) -> str:
        key = f"{name}_{labels}" if labels else name
        if key not in self.counters:
            self.counters[key] = 0.0
        return key
    
    def histogram(self, name: str, labels: Dict[str, str] = None, buckets: List[float] = None) -> str:
        key = f"{name}_{labels}" if labels else name
        if key not in self.histograms:
            self.histograms[key] = []
        return key
    
    def gauge(self, name: str, labels: Dict[str, str] = None) -> str:
        key = f"{name}_{labels}" if labels else name
        return key
    
    def observe(self, metric: str, value: float, labels: Dict[str, str] = None) -> None:
        if metric in self.histograms:
            self.histograms[metric].append(value)
    
    def increment(self, metric: str, value: float = 1.0, labels: Dict[str, str] = None) -> None:
        if metric in self.counters:
            self.counters[metric] += value
    
    def set_gauge(self, metric: str, value: float, labels: Dict[str, str] = None) -> None:
        self.gauges[metric] = value
    
    async def check_sla_compliance(self) -> Dict[str, bool]:
        return {"middle_loop_response": True}


@pytest.fixture
def engine_config():
    return EngineConfig(
        max_inner_iterations=5,
        inner_timeout_seconds=30,
        middle_similarity_threshold=0.7,
        middle_max_hypotheses=5,
        outer_success_threshold=0.7,
        outer_max_sim_trials=2,
        enable_parallel=True,
        max_concurrent_tasks=4
    )


@pytest.fixture
def mock_scheduler():
    return MockScheduler()


@pytest.fixture
def mock_proxy_manager():
    return MockProxyManager()


@pytest.fixture
def mock_plugin_manager():
    return MockPluginManager()


@pytest.fixture
def mock_metrics():
    return MockMetrics()


@pytest_asyncio.fixture
async def engine(mock_scheduler, mock_proxy_manager, mock_plugin_manager, mock_metrics, engine_config):
    engine = EngineImpl(
        scheduler=mock_scheduler,
        proxy_manager=mock_proxy_manager,
        plugin_manager=mock_plugin_manager,
        metrics=mock_metrics,
        config=engine_config
    )
    await engine.start(engine_config)
    yield engine
    await engine.stop()


@pytest.fixture
def sample_error_log():
    return {
        "task_id": str(uuid4()),
        "error": "TimeoutError: Operation timed out after 30 seconds",
        "result": {"success": False, "partial_progress": 0.6},
        "loop_phase": "inner"
    }


@pytest.fixture
def sample_execution_error_log():
    return {
        "task_id": str(uuid4()),
        "error": "ParameterError: Invalid parameter 'target_id' not found",
        "result": {"success": False},
        "loop_phase": "inner"
    }


@pytest.fixture
def sample_not_found_error_log():
    return {
        "task_id": str(uuid4()),
        "error": "NotFoundError: Target object 'red_cube' not found in environment",
        "result": {"success": False},
        "loop_phase": "inner"
    }


class TestMiddleLoopBasicFlow:
    """Test basic Middle Loop flow"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_middle_loop_extract_error(self, engine, sample_error_log):
        """Test error feature extraction step"""
        result = await engine._middle_extract_error(sample_error_log)
        
        assert result is not None
        assert "error_type" in result
        assert "error_message" in result
        assert result["error_type"] == "timeout_error"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_middle_loop_extract_parameter_error(self, engine, sample_execution_error_log):
        """Test parameter error extraction"""
        result = await engine._middle_extract_error(sample_execution_error_log)
        
        assert result is not None
        assert result["error_type"] == "parameter_error"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_middle_loop_extract_not_found_error(self, engine, sample_not_found_error_log):
        """Test not found error extraction"""
        result = await engine._middle_extract_error(sample_not_found_error_log)
        
        assert result is not None
        assert result["error_type"] == "not_found_error"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_middle_loop_retrieve_similar(self, engine, sample_error_log):
        """Test similar case retrieval step"""
        error_features = await engine._middle_extract_error(sample_error_log)
        similar_cases = await engine._middle_retrieve_similar(error_features)
        
        assert similar_cases is not None
        assert isinstance(similar_cases, list)
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_middle_loop_attribute(self, engine, sample_error_log):
        """Test error attribution step"""
        error_features = await engine._middle_extract_error(sample_error_log)
        similar_cases = await engine._middle_retrieve_similar(error_features)
        attribution = await engine._middle_attribute(error_features, similar_cases)
        
        assert attribution is not None
        assert "root_cause" in attribution
        assert "contributing_factors" in attribution
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_middle_loop_refine(self, engine, sample_error_log):
        """Test analysis refinement step"""
        error_features = await engine._middle_extract_error(sample_error_log)
        similar_cases = await engine._middle_retrieve_similar(error_features)
        attribution = await engine._middle_attribute(error_features, similar_cases)
        refined = await engine._middle_refine(error_features, attribution)
        
        assert refined is not None
        assert "error_type" in refined
        assert "root_cause" in refined
        assert "refinement_suggestions" in refined
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_middle_loop_hypothesize(self, engine, sample_error_log):
        """Test hypothesis generation step"""
        error_features = await engine._middle_extract_error(sample_error_log)
        similar_cases = await engine._middle_retrieve_similar(error_features)
        attribution = await engine._middle_attribute(error_features, similar_cases)
        refined = await engine._middle_refine(error_features, attribution)
        hypotheses = await engine._middle_hypothesize(refined)
        
        assert hypotheses is not None
        assert isinstance(hypotheses, list)
        for h in hypotheses:
            assert "id" in h
            assert "problem" in h
            assert "proposed_solution" in h
            assert "expected_improvement" in h


class TestMiddleLoopSLA:
    """Test Middle Loop SLA compliance"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_middle_loop_response_time_sla(self, engine, sample_error_log):
        """
        SLA: Middle Loop 假设生成延迟 < 5秒
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        start_time = time.monotonic()
        result = await engine.run_middle_loop(sample_error_log)
        duration_ms = (time.monotonic() - start_time) * 1000
        
        assert result is not None
        assert result.loop_phase == LoopPhase.MIDDLE
        assert duration_ms < 5000, f"Middle Loop response time {duration_ms:.2f}ms exceeds 5000ms SLA"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_middle_loop_retrieve_latency_sla(self, engine, sample_error_log):
        """
        SLA: Middle Loop 检索延迟 < 100ms
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        error_features = await engine._middle_extract_error(sample_error_log)
        
        latencies = []
        for _ in range(10):
            start_time = time.monotonic()
            await engine._middle_retrieve_similar(error_features)
            latency_ms = (time.monotonic() - start_time) * 1000
            latencies.append(latency_ms)
        
        avg_latency = sum(latencies) / len(latencies)
        assert avg_latency < 100, f"Average retrieve latency {avg_latency:.2f}ms exceeds 100ms SLA"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_middle_loop_extract_latency_sla(self, engine, sample_error_log):
        """
        SLA: Middle Loop 特征提取延迟 < 50ms
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        latencies = []
        
        for _ in range(20):
            start_time = time.monotonic()
            await engine._middle_extract_error(sample_error_log)
            latency_ms = (time.monotonic() - start_time) * 1000
            latencies.append(latency_ms)
        
        avg_latency = sum(latencies) / len(latencies)
        assert avg_latency < 50, f"Average extract latency {avg_latency:.2f}ms exceeds 50ms SLA"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_middle_loop_store_latency_sla(self, engine, sample_error_log, mock_metrics):
        """
        SLA: Middle Loop 存储延迟 < 50ms
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        memory_manager = MemoryManager(metrics=mock_metrics)
        
        hypothesis = RAMHypothesis(
            hypothesis_id=uuid4(),
            source_log_ids=[uuid4()],
            problem_statement="Test problem",
            proposed_solution="Test solution",
            expected_improvement="Test improvement"
        )
        
        latencies = []
        for _ in range(10):
            start_time = time.monotonic()
            await memory_manager.store_hypothesis(hypothesis)
            latency_ms = (time.monotonic() - start_time) * 1000
            latencies.append(latency_ms)
        
        avg_latency = sum(latencies) / len(latencies)
        assert avg_latency < 50, f"Average store latency {avg_latency:.2f}ms exceeds 50ms SLA"
        
        memory_manager.close()


class TestMiddleLoopErrorTypes:
    """Test Middle Loop handling of different error types"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_middle_loop_timeout_error(self, engine, sample_error_log):
        """Test Middle Loop handles timeout errors correctly"""
        result = await engine.run_middle_loop(sample_error_log)
        
        assert result is not None
        assert result.success is True
        assert "hypotheses" in result.result
        assert len(result.result["hypotheses"]) > 0
        
        for h in result.result["hypotheses"]:
            assert "increase_timeout" in h["proposed_solution"] or "retry" in h["proposed_solution"]
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_middle_loop_parameter_error(self, engine, sample_execution_error_log):
        """Test Middle Loop handles parameter errors correctly"""
        result = await engine.run_middle_loop(sample_execution_error_log)
        
        assert result is not None
        assert result.success is True
        
        for h in result.result["hypotheses"]:
            assert "validate" in h["proposed_solution"] or "check" in h["proposed_solution"]
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_middle_loop_not_found_error(self, engine, sample_not_found_error_log):
        """Test Middle Loop handles not found errors correctly"""
        result = await engine.run_middle_loop(sample_not_found_error_log)
        
        assert result is not None
        assert result.success is True
        
        for h in result.result["hypotheses"]:
            assert "check" in h["proposed_solution"] or "fallback" in h["proposed_solution"]


class TestMiddleLoopMemoryIntegration:
    """Test Middle Loop integration with Memory system"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_middle_loop_with_memory_storage(self, engine, sample_error_log, mock_metrics):
        """Test Middle Loop stores hypotheses in memory"""
        memory_manager = MemoryManager(metrics=mock_metrics)
        
        result = await engine.run_middle_loop(sample_error_log)
        
        assert result is not None
        assert result.success is True
        
        for h in result.result["hypotheses"]:
            hypothesis = RAMHypothesis(
                hypothesis_id=uuid4(),
                source_log_ids=[uuid4()],
                problem_statement=h["problem"],
                proposed_solution=h["proposed_solution"],
                expected_improvement=h["expected_improvement"]
            )
            await memory_manager.store_hypothesis(hypothesis)
        
        hypotheses = await memory_manager.retrieve_hypotheses(status="PENDING")
        assert len(hypotheses["ram"]) > 0
        
        memory_manager.close()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_middle_loop_retrieves_similar_errors(self, engine, sample_error_log, mock_metrics):
        """Test Middle Loop retrieves similar errors from memory"""
        memory_manager = MemoryManager(metrics=mock_metrics)
        
        for i in range(3):
            log = RAMExecutionLog(
                log_id=uuid4(),
                action_name="test_action",
                success=False,
                expected_outcome="expected",
                actual_feedback={"error": "timeout error"},
                error_delta="timeout"
            )
            await memory_manager.store_experience(log, "error")
        
        result = await engine.run_middle_loop(sample_error_log)
        
        assert result is not None
        assert "similar_cases_count" in result.result
        
        memory_manager.close()


class TestMiddleLoopHypothesisGeneration:
    """Test Middle Loop hypothesis generation"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_hypothesis_count_limit(self, engine_config):
        """Test Middle Loop respects hypothesis count limit"""
        mock_scheduler = MockScheduler()
        mock_proxy = MockProxyManager()
        mock_plugin = MockPluginManager()
        mock_metrics = MockMetrics()
        
        engine = EngineImpl(
            scheduler=mock_scheduler,
            proxy_manager=mock_proxy,
            plugin_manager=mock_plugin,
            metrics=mock_metrics,
            config=engine_config
        )
        await engine.start(engine_config)
        
        try:
            error_log = {
                "task_id": str(uuid4()),
                "error": "Multiple issues detected",
                "result": {},
                "loop_phase": "inner"
            }
            
            result = await engine.run_middle_loop(error_log)
            
            assert result is not None
            assert len(result.result["hypotheses"]) <= engine_config.middle_max_hypotheses
        finally:
            await engine.stop()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_hypothesis_confidence_scores(self, engine, sample_error_log):
        """Test hypotheses have confidence scores"""
        result = await engine.run_middle_loop(sample_error_log)
        
        assert result is not None
        assert result.success is True
        
        for h in result.result["hypotheses"]:
            assert "confidence" in h
            assert 0 <= h["confidence"] <= 1
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_hypothesis_status_tracking(self, engine, sample_error_log):
        """Test hypotheses have correct initial status"""
        result = await engine.run_middle_loop(sample_error_log)
        
        assert result is not None
        
        for h in result.result["hypotheses"]:
            assert h["status"] == "PENDING"


class TestMiddleLoopFailureRecovery:
    """Test Middle Loop failure and recovery scenarios"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_middle_loop_with_llm_failure(self, engine_config):
        """Test Middle Loop handles LLM provider failure"""
        mock_scheduler = MockScheduler()
        mock_proxy = MockProxyManager(fail_llm=True)
        mock_plugin = MockPluginManager()
        mock_metrics = MockMetrics()
        
        engine = EngineImpl(
            scheduler=mock_scheduler,
            proxy_manager=mock_proxy,
            plugin_manager=mock_plugin,
            metrics=mock_metrics,
            config=engine_config
        )
        await engine.start(engine_config)
        
        try:
            error_log = {
                "task_id": str(uuid4()),
                "error": "Test error",
                "result": {},
                "loop_phase": "inner"
            }
            
            result = await engine.run_middle_loop(error_log)
            
            assert result is not None
            assert result.loop_phase == LoopPhase.MIDDLE
        finally:
            await engine.stop()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_middle_loop_with_empty_error(self, engine):
        """Test Middle Loop handles empty error log"""
        error_log = {
            "task_id": str(uuid4()),
            "error": "",
            "result": {},
            "loop_phase": "inner"
        }
        
        result = await engine.run_middle_loop(error_log)
        
        assert result is not None
        assert result.loop_phase == LoopPhase.MIDDLE


class TestMiddleLoopMetrics:
    """Test Middle Loop metrics recording"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_middle_loop_metrics_recorded(self, engine, sample_error_log):
        """Test Middle Loop records metrics correctly"""
        result = await engine.run_middle_loop(sample_error_log)
        
        assert result is not None
        assert result.duration_ms > 0
        
        metrics = engine._metrics
        assert len(metrics.histograms) > 0 or len(metrics.counters) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "--timeout=300"])
