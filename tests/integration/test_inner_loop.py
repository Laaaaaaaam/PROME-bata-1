"""
Inner Loop Integration Tests
Tests the complete Inner Loop flow: Perceive -> Plan -> Execute -> Feedback -> Log

Ref: docs/01-PROME需求基线.md §2.1 性能指标 SLA
- Inner Loop 响应时间 < 1秒
- Inner Loop 单步执行延迟 < 100ms
- Inner Loop 日志记录延迟 < 10ms
- Inner Loop LLM 调用延迟 < 3秒
"""
import sys
import pytest
import pytest_asyncio
import asyncio
import time
from datetime import datetime
from uuid import uuid4
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any, List

sys.path.insert(0, 'e:\\PROME\\prome-claw')

from core.engine import EngineImpl, IEngine
from core.types import (
    TaskInput, TaskOutput, EngineConfig, EngineState, LoopPhase,
    State, Action, ExecutionLog
)
from memory.manager import MemoryManager, MemoryManagerConfig
from memory.context_ram import ContextRAMConfig, ExecutionLog as RAMExecutionLog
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
    def __init__(self, fail_llm: bool = False):
        self.fail_llm = fail_llm
        self.call_count = 0
    
    async def generate(self, prompt: str, **kwargs) -> str:
        self.call_count += 1
        if self.fail_llm:
            raise Exception("LLM Provider failure simulated")
        await asyncio.sleep(0.01)
        return f"Mock response for: {prompt[:50]}..."
    
    async def health_check(self) -> Dict[str, Any]:
        return {"status": "healthy" if not self.fail_llm else "unhealthy"}


class MockPluginManager:
    def __init__(self, skills: List[str] = None, fail_execute: bool = False):
        self.skills = skills or ["grab", "move", "place", "observe", "analyze"]
        self.fail_execute = fail_execute
        self.execution_count = 0
    
    async def list_plugins(self) -> List[str]:
        return self.skills
    
    async def execute(self, skill_name: str, **kwargs) -> Dict[str, Any]:
        self.execution_count += 1
        if self.fail_execute:
            return {"success": False, "error": f"Execution failed for {skill_name}"}
        await asyncio.sleep(0.005)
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
        return {"inner_loop_response": True}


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
def sample_task():
    return TaskInput(
        goal="抓取红色立方体并放置到目标位置",
        context={"target_color": "red", "target_position": {"x": 1.0, "y": 0.0, "z": 0.0}},
        priority=0.8
    )


class TestInnerLoopBasicFlow:
    """Test basic Inner Loop flow"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_inner_loop_perceive(self, engine, sample_task):
        """Test perceive step: gather environment state"""
        result = await engine._inner_perceive(sample_task)
        
        assert result is not None
        assert "task_id" in result
        assert "goal" in result
        assert result["goal"] == sample_task.goal
        assert "available_skills" in result
        assert isinstance(result["available_skills"], list)
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_inner_loop_react_plan(self, engine, sample_task):
        """Test ReAct planning step"""
        perceive_result = {
            "task_id": str(sample_task.task_id),
            "goal": sample_task.goal,
            "context": sample_task.context,
            "available_skills": ["grab", "move", "place"]
        }
        
        plan_result = await engine._inner_react_plan(sample_task, perceive_result)
        
        assert plan_result is not None
        assert "action" in plan_result
        assert "goal" in plan_result
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_inner_loop_execute(self, engine, sample_task):
        """Test execution step"""
        plan_result = {
            "action": "grab",
            "goal": sample_task.goal,
            "context": sample_task.context
        }
        
        exec_result = await engine._inner_execute(sample_task, plan_result)
        
        assert exec_result is not None
        assert "success" in exec_result
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_inner_loop_log(self, engine, sample_task):
        """Test logging step"""
        result_data = {"success": True, "result": "Task completed"}
        error = None
        
        await engine._inner_log(sample_task, result_data, error)


class TestInnerLoopSLA:
    """Test Inner Loop SLA compliance"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_inner_loop_response_time_sla(self, engine, sample_task):
        """
        SLA: Inner Loop 响应时间 < 1秒
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        start_time = time.monotonic()
        result = await engine.run_inner_loop(sample_task)
        duration_ms = (time.monotonic() - start_time) * 1000
        
        assert result is not None
        assert result.loop_phase == LoopPhase.INNER
        assert duration_ms < 1000, f"Inner Loop response time {duration_ms:.2f}ms exceeds 1000ms SLA"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_inner_loop_step_latency_sla(self, engine, sample_task):
        """
        SLA: Inner Loop 单步执行延迟 < 100ms
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        latencies = []
        
        for _ in range(10):
            start_time = time.monotonic()
            await engine._inner_perceive(sample_task)
            latency_ms = (time.monotonic() - start_time) * 1000
            latencies.append(latency_ms)
        
        avg_latency = sum(latencies) / len(latencies)
        max_latency = max(latencies)
        
        assert avg_latency < 100, f"Average step latency {avg_latency:.2f}ms exceeds 100ms SLA"
        assert max_latency < 200, f"Max step latency {max_latency:.2f}ms exceeds 200ms"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_inner_loop_log_latency_sla(self, engine, sample_task):
        """
        SLA: Inner Loop 日志记录延迟 < 10ms
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        latencies = []
        
        for _ in range(20):
            start_time = time.monotonic()
            await engine._inner_log(sample_task, {"success": True}, None)
            latency_ms = (time.monotonic() - start_time) * 1000
            latencies.append(latency_ms)
        
        avg_latency = sum(latencies) / len(latencies)
        
        assert avg_latency < 10, f"Average log latency {avg_latency:.2f}ms exceeds 10ms SLA"


class TestInnerLoopFailureRecovery:
    """Test Inner Loop failure and recovery scenarios"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_inner_loop_with_llm_failure(self, engine_config):
        """Test Inner Loop handles LLM provider failure"""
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
            task = TaskInput(goal="Test task with LLM failure")
            result = await engine.run_inner_loop(task)
            
            assert result is not None
            assert result.loop_phase == LoopPhase.INNER
        finally:
            await engine.stop()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_inner_loop_with_execution_failure(self, engine_config):
        """Test Inner Loop handles execution failure"""
        mock_scheduler = MockScheduler()
        mock_proxy = MockProxyManager()
        mock_plugin = MockPluginManager(fail_execute=True)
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
            task = TaskInput(goal="Test task with execution failure")
            result = await engine.run_inner_loop(task)
            
            assert result is not None
            assert result.loop_phase == LoopPhase.INNER
            assert result.success is False
        finally:
            await engine.stop()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_inner_loop_iteration_limit(self, engine_config):
        """Test Inner Loop respects iteration limit"""
        mock_scheduler = MockScheduler()
        mock_proxy = MockProxyManager()
        mock_plugin = MockPluginManager(fail_execute=True)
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
            task = TaskInput(goal="Test iteration limit")
            result = await engine.run_inner_loop(task)
            
            assert result is not None
            assert mock_plugin.execution_count <= engine_config.max_inner_iterations
        finally:
            await engine.stop()


class TestInnerLoopConcurrency:
    """Test Inner Loop concurrent execution"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_inner_loop_concurrent_tasks(self, engine_config):
        """Test Inner Loop handles multiple concurrent tasks"""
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
            tasks = [
                TaskInput(goal=f"Concurrent task {i}", priority=0.5)
                for i in range(5)
            ]
            
            start_time = time.monotonic()
            results = await asyncio.gather(*[
                engine.run_inner_loop(task) for task in tasks
            ])
            total_duration = (time.monotonic() - start_time) * 1000
            
            assert len(results) == 5
            for result in results:
                assert result is not None
                assert result.loop_phase == LoopPhase.INNER
            
            assert total_duration < 5000, f"Concurrent execution took {total_duration:.2f}ms"
        finally:
            await engine.stop()


class TestInnerLoopMemoryIntegration:
    """Test Inner Loop integration with Memory system"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_inner_loop_with_memory(self, engine_config):
        """Test Inner Loop stores results in memory"""
        mock_scheduler = MockScheduler()
        mock_proxy = MockProxyManager()
        mock_plugin = MockPluginManager()
        mock_metrics = MockMetrics()
        
        memory_manager = MemoryManager(metrics=mock_metrics)
        
        engine = EngineImpl(
            scheduler=mock_scheduler,
            proxy_manager=mock_proxy,
            plugin_manager=mock_plugin,
            metrics=mock_metrics,
            config=engine_config
        )
        await engine.start(engine_config)
        
        try:
            task = TaskInput(goal="Test memory integration")
            result = await engine.run_inner_loop(task)
            
            assert result is not None
            
            log = RAMExecutionLog(
                log_id=result.task_id,
                action_name="inner_loop_test",
                success=result.success,
                expected_outcome=task.goal,
                actual_feedback=result.result
            )
            await memory_manager.store_experience(log)
            
            recent_logs = memory_manager.get_recent_logs(1)
            assert len(recent_logs) == 1
        finally:
            await engine.stop()
            memory_manager.close()


class TestInnerLoopMetrics:
    """Test Inner Loop metrics recording"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_inner_loop_metrics_recorded(self, engine, sample_task):
        """Test Inner Loop records metrics correctly"""
        result = await engine.run_inner_loop(sample_task)
        
        assert result is not None
        assert result.duration_ms > 0
        
        metrics = engine._metrics
        assert len(metrics.histograms) > 0 or len(metrics.counters) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "--timeout=300"])
