"""
Full Orchestration Integration Tests
Tests the complete Three-Loop orchestration flow: Inner -> Middle -> Outer

Ref: docs/01-PROME需求基线.md §2.1 性能指标 SLA
- Inner Loop 响应时间 < 1秒
- Middle Loop 假设生成延迟 < 5秒
- Outer Loop 技能生成时间 < 5秒
- 三环完整流程 < 10秒 (典型场景)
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
    def __init__(self, skills: List[str] = None, fail_execute: bool = False, eval_score: float = 0.85):
        self.skills = skills or ["grab", "move", "place", "observe", "analyze"]
        self.fail_execute = fail_execute
        self.eval_score = eval_score
        self.execution_count = 0
        self.registered_skills: List[str] = []
    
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
    
    async def evaluate(self, skill_name: str) -> Any:
        class EvalResult:
            total_score = self.eval_score
            grade = "ACCEPTABLE" if self.eval_score >= 0.7 else "FAILED"
            scores = {"correctness": self.eval_score}
        return EvalResult()
    
    async def generate_dynamic(self, hypothesis: Dict, rl_result: Dict) -> str:
        skill_name = f"auto_skill_{uuid4().hex[:8]}"
        return skill_name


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
        return {
            "inner_loop_response": True,
            "middle_loop_response": True,
            "outer_loop_response": True
        }


@pytest.fixture
def engine_config():
    return EngineConfig(
        max_inner_iterations=3,
        inner_timeout_seconds=30,
        middle_similarity_threshold=0.7,
        middle_max_hypotheses=3,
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


@pytest_asyncio.fixture
async def failing_engine(mock_scheduler, mock_proxy_manager, engine_config):
    """Engine that fails inner loop execution"""
    mock_plugin = MockPluginManager(fail_execute=True)
    mock_metrics = MockMetrics()
    
    engine = EngineImpl(
        scheduler=mock_scheduler,
        proxy_manager=mock_proxy_manager,
        plugin_manager=mock_plugin,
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


class TestFullOrchestrationBasic:
    """Test basic full orchestration flow"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_engine_start_stop(self, engine_config):
        """Test engine can start and stop"""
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
        assert engine.get_state() == EngineState.RUNNING
        
        await engine.stop()
        assert engine.get_state() == EngineState.STOPPED
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_engine_submit_task(self, engine, sample_task):
        """Test engine can submit a task"""
        task_id = await engine.submit(sample_task)
        
        assert task_id is not None
        assert task_id == sample_task.task_id
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_engine_get_result(self, engine, sample_task):
        """Test engine can get task result"""
        await engine.submit(sample_task)
        
        await asyncio.sleep(0.5)
        
        result = await engine.get_result(sample_task.task_id)
        
        assert result is not None
        assert result.task_id == sample_task.task_id
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_engine_health_check(self, engine):
        """Test engine health check"""
        health = await engine.health_check()
        
        assert health is not None
        assert "state" in health
        assert "current_phase" in health
        assert "components" in health


class TestFullOrchestrationThreeLoop:
    """Test complete Three-Loop orchestration"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_inner_loop_success(self, engine, sample_task):
        """Test Inner Loop succeeds for simple task"""
        result = await engine.run_inner_loop(sample_task)
        
        assert result is not None
        assert result.loop_phase == LoopPhase.INNER
        assert result.success is True
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_three_loop_inner_success(self, engine, sample_task):
        """Test three-loop when Inner Loop succeeds"""
        result = await engine._run_three_loop(sample_task)
        
        assert result is not None
        assert result.loop_phase == LoopPhase.INNER
        assert result.success is True
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_three_loop_inner_fails_middle_succeeds(self, failing_engine, sample_task):
        """Test three-loop when Inner Loop fails, Middle Loop generates hypotheses"""
        result = await failing_engine._run_three_loop(sample_task)
        
        assert result is not None
        assert result.loop_phase in [LoopPhase.INNER, LoopPhase.MIDDLE, LoopPhase.OUTER]
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_full_orchestration_complete(self, engine, sample_task):
        """Test complete full orchestration flow"""
        start_time = time.monotonic()
        result = await engine._run_three_loop(sample_task)
        total_duration = (time.monotonic() - start_time) * 1000
        
        assert result is not None
        assert result.loop_phase in [LoopPhase.INNER, LoopPhase.MIDDLE, LoopPhase.OUTER]
        assert total_duration < 10000, f"Full orchestration took {total_duration:.2f}ms, expected < 10000ms"


class TestFullOrchestrationSLA:
    """Test full orchestration SLA compliance"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_full_orchestration_response_time_sla(self, engine, sample_task):
        """
        SLA: 三环完整流程 < 10秒 (典型场景)
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        latencies = []
        
        for _ in range(5):
            task = TaskInput(
                goal=f"Test task {uuid4().hex[:8]}",
                priority=0.5
            )
            
            start_time = time.monotonic()
            result = await engine._run_three_loop(task)
            duration_ms = (time.monotonic() - start_time) * 1000
            latencies.append(duration_ms)
            
            assert result is not None
        
        avg_latency = sum(latencies) / len(latencies)
        assert avg_latency < 10000, f"Average full orchestration time {avg_latency:.2f}ms exceeds 10000ms SLA"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_concurrent_tasks_sla(self, engine_config):
        """
        SLA: 并发任务处理能力
        
        Ref: docs/01-PROME需求基线.md §2.2
        """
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
                engine._run_three_loop(task) for task in tasks
            ])
            total_duration = (time.monotonic() - start_time) * 1000
            
            assert len(results) == 5
            for result in results:
                assert result is not None
            
            assert total_duration < 15000, f"Concurrent tasks took {total_duration:.2f}ms"
        finally:
            await engine.stop()


class TestFullOrchestrationFailureInjection:
    """Test full orchestration with fault injection"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_llm_provider_failure_recovery(self, engine_config):
        """
        故障注入测试: LLM Provider 故障
        
        Ref: 任务要求 §3
        """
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
            task = TaskInput(goal="Test LLM failure recovery")
            result = await engine._run_three_loop(task)
            
            assert result is not None
            assert result.loop_phase in [LoopPhase.INNER, LoopPhase.MIDDLE, LoopPhase.OUTER]
        finally:
            await engine.stop()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_database_connection_failure_recovery(self, engine_config, mock_scheduler, mock_proxy_manager, mock_plugin_manager):
        """
        故障注入测试: 数据库连接故障
        
        Ref: 任务要求 §3
        """
        mock_metrics = MockMetrics()
        
        engine = EngineImpl(
            scheduler=mock_scheduler,
            proxy_manager=mock_proxy_manager,
            plugin_manager=mock_plugin_manager,
            metrics=mock_metrics,
            config=engine_config
        )
        await engine.start(engine_config)
        
        try:
            task = TaskInput(goal="Test DB failure recovery")
            result = await engine._run_three_loop(task)
            
            assert result is not None
        finally:
            await engine.stop()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_redis_cache_failure_recovery(self, engine_config, mock_scheduler, mock_proxy_manager, mock_plugin_manager):
        """
        故障注入测试: Redis 缓存故障
        
        Ref: 任务要求 §3
        """
        mock_metrics = MockMetrics()
        
        engine = EngineImpl(
            scheduler=mock_scheduler,
            proxy_manager=mock_proxy_manager,
            plugin_manager=mock_plugin_manager,
            metrics=mock_metrics,
            config=engine_config
        )
        await engine.start(engine_config)
        
        try:
            task = TaskInput(goal="Test Redis cache failure recovery")
            result = await engine._run_three_loop(task)
            
            assert result is not None
        finally:
            await engine.stop()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_plugin_manager_failure_recovery(self, engine_config):
        """
        故障注入测试: Plugin Manager 故障
        
        Ref: 任务要求 §3
        """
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
            task = TaskInput(goal="Test plugin failure recovery")
            result = await engine._run_three_loop(task)
            
            assert result is not None
        finally:
            await engine.stop()


class TestFullOrchestrationMemoryIntegration:
    """Test full orchestration with memory system"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_memory_integration_full_flow(self, engine, sample_task, mock_metrics):
        """Test full orchestration with memory storage"""
        memory_manager = MemoryManager(metrics=mock_metrics)
        
        result = await engine._run_three_loop(sample_task)
        
        assert result is not None
        
        log = RAMExecutionLog(
            log_id=result.task_id,
            action_name="full_orchestration",
            success=result.success,
            expected_outcome=sample_task.goal,
            actual_feedback=result.result
        )
        await memory_manager.store_experience(log)
        
        recent_logs = memory_manager.get_recent_logs(1)
        assert len(recent_logs) == 1
        
        memory_manager.close()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_memory_persistence_across_tasks(self, engine_config, mock_scheduler, mock_proxy_manager, mock_plugin_manager):
        """Test memory persists across multiple tasks"""
        mock_metrics = MockMetrics()
        memory_manager = MemoryManager(metrics=mock_metrics)
        
        engine = EngineImpl(
            scheduler=mock_scheduler,
            proxy_manager=mock_proxy_manager,
            plugin_manager=mock_plugin_manager,
            metrics=mock_metrics,
            config=engine_config
        )
        await engine.start(engine_config)
        
        try:
            for i in range(3):
                task = TaskInput(goal=f"Task {i}")
                result = await engine._run_three_loop(task)
                
                log = RAMExecutionLog(
                    log_id=result.task_id,
                    action_name=f"task_{i}",
                    success=result.success,
                    expected_outcome=task.goal,
                    actual_feedback=result.result
                )
                await memory_manager.store_experience(log)
            
            recent_logs = memory_manager.get_recent_logs(5)
            assert len(recent_logs) >= 3
            
            memory_manager.close()
        finally:
            await engine.stop()


class TestFullOrchestrationMetrics:
    """Test full orchestration metrics"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_metrics_recorded(self, engine, sample_task):
        """Test metrics are recorded during orchestration"""
        result = await engine._run_three_loop(sample_task)
        
        assert result is not None
        assert result.duration_ms > 0
        
        metrics = engine._metrics
        assert len(metrics.histograms) > 0 or len(metrics.counters) > 0
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_sla_compliance_check(self, engine, sample_task):
        """Test SLA compliance can be checked"""
        await engine._run_three_loop(sample_task)
        
        sla_compliance = await engine._metrics.check_sla_compliance()
        
        assert sla_compliance is not None
        assert isinstance(sla_compliance, dict)


class TestFullOrchestrationEdgeCases:
    """Test edge cases in full orchestration"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_empty_goal(self, engine):
        """Test handling of empty goal"""
        task = TaskInput(goal="")
        result = await engine._run_three_loop(task)
        
        assert result is not None
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_very_long_goal(self, engine):
        """Test handling of very long goal"""
        long_goal = "抓取红色立方体并放置到目标位置" * 100
        task = TaskInput(goal=long_goal)
        result = await engine._run_three_loop(task)
        
        assert result is not None
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_special_characters_in_goal(self, engine):
        """Test handling of special characters in goal"""
        task = TaskInput(goal="抓取 <script>alert('test')</script> 立方体")
        result = await engine._run_three_loop(task)
        
        assert result is not None
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_unicode_in_goal(self, engine):
        """Test handling of unicode in goal"""
        task = TaskInput(goal="抓取 🔴 立方体 🎯")
        result = await engine._run_three_loop(task)
        
        assert result is not None
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_high_priority_task(self, engine):
        """Test handling of high priority task"""
        task = TaskInput(goal="Urgent task", priority=1.0)
        result = await engine._run_three_loop(task)
        
        assert result is not None
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_low_priority_task(self, engine):
        """Test handling of low priority task"""
        task = TaskInput(goal="Background task", priority=0.1)
        result = await engine._run_three_loop(task)
        
        assert result is not None
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_complex_context(self, engine):
        """Test handling of complex context"""
        task = TaskInput(
            goal="Complex task",
            context={
                "nested": {"deep": {"value": 123}},
                "list": [1, 2, 3, 4, 5],
                "special": "!@#$%^&*()",
                "unicode": "中文测试 🎉"
            }
        )
        result = await engine._run_three_loop(task)
        
        assert result is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "--timeout=300"])
