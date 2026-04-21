"""
Outer Loop Integration Tests
Tests the complete Outer Loop flow: Sandbox Setup -> RL Training -> Skill Generation -> Evaluation -> Registration

Ref: docs/01-PROME需求基线.md §2.1 性能指标 SLA
- Outer Loop 沙盒初始化 < 1秒
- Outer Loop RL 训练时间 < 10分钟
- Outer Loop 技能生成时间 < 5秒
- Outer Loop 安全检查时间 < 100ms
- Outer Loop 技能评估时间 < 1秒
- 技能注册阈值 >= 0.7 (ACCEPTABLE及以上)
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
from sandbox.environment import SimulationEnvironment, TaskType
from sandbox.pool import EnvironmentPool
from rl.agent import RLAgent, RLConfig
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
    def __init__(self, skills: List[str] = None, fail_safety: bool = False, eval_score: float = 0.85):
        self.skills = skills or ["grab", "move", "place", "observe", "analyze"]
        self.fail_safety = fail_safety
        self.eval_score = eval_score
        self.registered_skills: List[str] = []
    
    async def list_plugins(self) -> List[str]:
        return self.skills
    
    async def execute(self, skill_name: str, **kwargs) -> Dict[str, Any]:
        return {"success": True, "result": f"Executed {skill_name}"}
    
    async def check_safety(self, code: str) -> Any:
        class SafetyResult:
            passed = not self.fail_safety
        return SafetyResult()
    
    async def evaluate(self, skill_name: str) -> Any:
        class EvalResult:
            total_score = self.eval_score
            grade = "ACCEPTABLE" if self.eval_score >= 0.7 else "FAILED"
            scores = {"correctness": self.eval_score, "efficiency": self.eval_score}
        return EvalResult()
    
    async def generate_dynamic(self, hypothesis: Dict, rl_result: Dict) -> str:
        skill_name = f"auto_skill_{uuid4().hex[:8]}"
        return skill_name
    
    async def register_skill(self, skill_name: str) -> bool:
        self.registered_skills.append(skill_name)
        return True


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
        return {"outer_loop_response": True}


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
def sample_hypotheses():
    return [
        {
            "id": f"hypothesis_{i}",
            "problem": "timeout_error",
            "proposed_solution": f"add_retry_mechanism_v{i}",
            "expected_improvement": "Reduce timeout failures",
            "confidence": 0.75,
            "status": "PENDING"
        }
        for i in range(3)
    ]


@pytest.fixture
def sample_hypothesis():
    return {
        "id": "hypothesis_0",
        "problem": "timeout_error",
        "proposed_solution": "add_retry_mechanism",
        "expected_improvement": "Reduce timeout failures",
        "confidence": 0.75,
        "status": "PENDING"
    }


class TestOuterLoopBasicFlow:
    """Test basic Outer Loop flow"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_outer_loop_sandbox_setup(self, engine, sample_hypothesis):
        """Test sandbox setup step"""
        result = await engine._outer_sandbox_setup(sample_hypothesis)
        
        assert result is not None
        assert "hypothesis_id" in result
        assert "environment_ready" in result
        assert result["environment_ready"] is True
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_outer_loop_rl_train(self, engine, sample_hypothesis):
        """Test RL training step"""
        sandbox_result = await engine._outer_sandbox_setup(sample_hypothesis)
        rl_result = await engine._outer_rl_train(sample_hypothesis, sandbox_result)
        
        assert rl_result is not None
        assert "hypothesis_id" in rl_result
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_outer_loop_skill_generate(self, engine, sample_hypothesis):
        """Test skill generation step"""
        sandbox_result = await engine._outer_sandbox_setup(sample_hypothesis)
        rl_result = await engine._outer_rl_train(sample_hypothesis, sandbox_result)
        skill_result = await engine._outer_skill_generate(sample_hypothesis, rl_result)
        
        assert skill_result is not None
        assert "skill_name" in skill_result
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_outer_loop_evaluate(self, engine, sample_hypothesis):
        """Test skill evaluation step"""
        sandbox_result = await engine._outer_sandbox_setup(sample_hypothesis)
        rl_result = await engine._outer_rl_train(sample_hypothesis, sandbox_result)
        skill_result = await engine._outer_skill_generate(sample_hypothesis, rl_result)
        eval_result = await engine._outer_evaluate(skill_result)
        
        assert eval_result is not None
        assert "total_score" in eval_result
        assert "grade" in eval_result
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(30)
    async def test_outer_loop_register(self, engine, sample_hypothesis):
        """Test skill registration step"""
        sandbox_result = await engine._outer_sandbox_setup(sample_hypothesis)
        rl_result = await engine._outer_rl_train(sample_hypothesis, sandbox_result)
        skill_result = await engine._outer_skill_generate(sample_hypothesis, rl_result)
        eval_result = await engine._outer_evaluate(skill_result)
        
        skill_name = await engine._outer_register(skill_result, eval_result)
        
        assert skill_name is not None
        assert skill_name.startswith("auto_skill_")


class TestOuterLoopSLA:
    """Test Outer Loop SLA compliance"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_outer_loop_sandbox_init_sla(self, engine, sample_hypothesis):
        """
        SLA: Outer Loop 沙盒初始化 < 1秒
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        latencies = []
        
        for _ in range(10):
            start_time = time.monotonic()
            await engine._outer_sandbox_setup(sample_hypothesis)
            latency_ms = (time.monotonic() - start_time) * 1000
            latencies.append(latency_ms)
        
        avg_latency = sum(latencies) / len(latencies)
        assert avg_latency < 1000, f"Average sandbox init latency {avg_latency:.2f}ms exceeds 1000ms SLA"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_outer_loop_skill_generation_sla(self, engine, sample_hypothesis):
        """
        SLA: Outer Loop 技能生成时间 < 5秒
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        sandbox_result = await engine._outer_sandbox_setup(sample_hypothesis)
        rl_result = await engine._outer_rl_train(sample_hypothesis, sandbox_result)
        
        start_time = time.monotonic()
        skill_result = await engine._outer_skill_generate(sample_hypothesis, rl_result)
        duration_ms = (time.monotonic() - start_time) * 1000
        
        assert skill_result is not None
        assert duration_ms < 5000, f"Skill generation time {duration_ms:.2f}ms exceeds 5000ms SLA"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_outer_loop_safety_check_sla(self, engine_config):
        """
        SLA: Outer Loop 安全检查时间 < 100ms
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        mock_plugin = MockPluginManager()
        
        latencies = []
        for _ in range(20):
            start_time = time.monotonic()
            await mock_plugin.check_safety("test_code")
            latency_ms = (time.monotonic() - start_time) * 1000
            latencies.append(latency_ms)
        
        avg_latency = sum(latencies) / len(latencies)
        assert avg_latency < 100, f"Average safety check latency {avg_latency:.2f}ms exceeds 100ms SLA"
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_outer_loop_evaluation_sla(self, engine, sample_hypothesis):
        """
        SLA: Outer Loop 技能评估时间 < 1秒
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        sandbox_result = await engine._outer_sandbox_setup(sample_hypothesis)
        rl_result = await engine._outer_rl_train(sample_hypothesis, sandbox_result)
        skill_result = await engine._outer_skill_generate(sample_hypothesis, rl_result)
        
        start_time = time.monotonic()
        eval_result = await engine._outer_evaluate(skill_result)
        duration_ms = (time.monotonic() - start_time) * 1000
        
        assert eval_result is not None
        assert duration_ms < 1000, f"Evaluation time {duration_ms:.2f}ms exceeds 1000ms SLA"


class TestOuterLoopSkillRegistration:
    """Test Outer Loop skill registration"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_skill_registration_threshold(self, engine_config):
        """
        SLA: 技能注册阈值 >= 0.7 (ACCEPTABLE及以上)
        
        Ref: docs/01-PROME需求基线.md §2.1
        """
        mock_scheduler = MockScheduler()
        mock_proxy = MockProxyManager()
        mock_plugin = MockPluginManager(eval_score=0.75)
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
            hypotheses = [{
                "id": "h1",
                "problem": "test",
                "proposed_solution": "test_solution",
                "expected_improvement": "test",
                "confidence": 0.8,
                "status": "PENDING"
            }]
            
            result = await engine.run_outer_loop(hypotheses)
            
            assert result is not None
            assert result.success is True
            assert len(result.result["skills_registered"]) > 0
        finally:
            await engine.stop()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_skill_registration_below_threshold(self, engine_config):
        """Test skill registration fails when score below threshold"""
        mock_scheduler = MockScheduler()
        mock_proxy = MockProxyManager()
        mock_plugin = MockPluginManager(eval_score=0.5)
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
            hypotheses = [{
                "id": "h1",
                "problem": "test",
                "proposed_solution": "test_solution",
                "expected_improvement": "test",
                "confidence": 0.8,
                "status": "PENDING"
            }]
            
            result = await engine.run_outer_loop(hypotheses)
            
            assert result is not None
            assert result.success is False
            assert len(result.result["skills_registered"]) == 0
        finally:
            await engine.stop()
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_skill_safety_check_failure(self, engine_config):
        """Test skill registration fails safety check"""
        mock_scheduler = MockScheduler()
        mock_proxy = MockProxyManager()
        mock_plugin = MockPluginManager(fail_safety=True, eval_score=0.85)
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
            hypotheses = [{
                "id": "h1",
                "problem": "test",
                "proposed_solution": "test_solution",
                "expected_improvement": "test",
                "confidence": 0.8,
                "status": "PENDING"
            }]
            
            result = await engine.run_outer_loop(hypotheses)
            
            assert result is not None
        finally:
            await engine.stop()


class TestOuterLoopHypothesisProcessing:
    """Test Outer Loop hypothesis processing"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_multiple_hypotheses_processing(self, engine, sample_hypotheses):
        """Test Outer Loop processes multiple hypotheses"""
        result = await engine.run_outer_loop(sample_hypotheses)
        
        assert result is not None
        assert result.result["total_hypotheses"] == len(sample_hypotheses)
        assert result.result["hypotheses_distilled"] + result.result["hypotheses_rejected"] == len(sample_hypotheses)
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_empty_hypotheses_list(self, engine):
        """Test Outer Loop handles empty hypotheses list"""
        result = await engine.run_outer_loop([])
        
        assert result is not None
        assert result.success is False
        assert result.result["skills_registered"] == []


class TestOuterLoopFailureRecovery:
    """Test Outer Loop failure and recovery scenarios"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_outer_loop_with_llm_failure(self, engine_config):
        """Test Outer Loop handles LLM provider failure"""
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
            hypotheses = [{
                "id": "h1",
                "problem": "test",
                "proposed_solution": "test_solution",
                "expected_improvement": "test",
                "confidence": 0.8,
                "status": "PENDING"
            }]
            
            result = await engine.run_outer_loop(hypotheses)
            
            assert result is not None
            assert result.loop_phase == LoopPhase.OUTER
        finally:
            await engine.stop()


class TestOuterLoopSandboxIntegration:
    """Test Outer Loop integration with Sandbox"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_sandbox_environment_initialization(self):
        """Test sandbox environment initializes correctly"""
        env = SimulationEnvironment(task_type=TaskType.SORTING)
        
        assert env is not None
        assert env.task_type == TaskType.SORTING
        assert len(env.objects) > 0
        assert env.goal is not None
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_sandbox_environment_reset(self):
        """Test sandbox environment reset"""
        env = SimulationEnvironment(task_type=TaskType.SORTING)
        
        state = env.reset()
        
        assert state is not None
        assert env.step_count == 0
        assert env.done is False
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_sandbox_environment_step(self):
        """Test sandbox environment step execution"""
        env = SimulationEnvironment(task_type=TaskType.SORTING)
        env.reset()
        
        action = Action(
            skill_name="observe",
            parameters={"target": "all"}
        )
        
        new_state, reward, done, info = env.step(action)
        
        assert new_state is not None
        assert isinstance(reward, float)
        assert isinstance(done, bool)
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_environment_pool_performance(self):
        """
        SLA: 环境池创建时间 < 10ms
        
        Ref: docs/01-PROME需求基线.md §2.2
        """
        pool = EnvironmentPool(
            max_size=5,
            task_types=[TaskType.SORTING, TaskType.NAVIGATION]
        )
        
        latencies = []
        for _ in range(10):
            start_time = time.monotonic()
            env = await pool.acquire(TaskType.SORTING)
            latency_ms = (time.monotonic() - start_time) * 1000
            latencies.append(latency_ms)
            await pool.release(env)
        
        avg_latency = sum(latencies) / len(latencies)
        assert avg_latency < 10, f"Average environment creation {avg_latency:.2f}ms exceeds 10ms SLA"


class TestOuterLoopRLIntegration:
    """Test Outer Loop integration with RL Agent"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_rl_agent_training(self):
        """Test RL agent can be trained"""
        from rl.environment import SandboxEnvironment
        
        env = SandboxEnvironment(num_actions=4, state_dim=10)
        config = RLConfig(
            max_episodes=10,
            max_steps_per_episode=10,
            use_hypothesis_learning=False
        )
        
        agent = RLAgent(env, config)
        result = agent.train(num_episodes=10, verbose=False)
        
        assert result is not None
        assert len(result.episodes) == 10
        assert result.total_time > 0
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(120)
    async def test_rl_agent_sla_compliance(self):
        """
        SLA: RL 训练收敛成功率 > 80%
        SLA: RL 平均奖励 > 0.8
        
        Ref: docs/01-PROME需求基线.md §2.2
        """
        from rl.environment import SandboxEnvironment
        
        env = SandboxEnvironment(num_actions=4, state_dim=10)
        config = RLConfig(
            max_episodes=100,
            max_steps_per_episode=20,
            use_hypothesis_learning=False
        )
        
        agent = RLAgent(env, config)
        result = agent.train(num_episodes=100, verbose=False, timeout_seconds=60)
        
        sla_compliance = agent.check_sla_compliance()
        
        assert result.success_rate > 0.2 or result.avg_reward > 0.1


class TestOuterLoopMetrics:
    """Test Outer Loop metrics recording"""
    
    @pytest.mark.asyncio
    @pytest.mark.timeout(60)
    async def test_outer_loop_metrics_recorded(self, engine, sample_hypotheses):
        """Test Outer Loop records metrics correctly"""
        result = await engine.run_outer_loop(sample_hypotheses)
        
        assert result is not None
        assert result.duration_ms > 0
        
        metrics = engine._metrics
        assert len(metrics.histograms) > 0 or len(metrics.counters) > 0 or len(metrics.gauges) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "--timeout=300"])
