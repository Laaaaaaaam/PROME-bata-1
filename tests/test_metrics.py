import pytest
import asyncio
import os
import tempfile
import json
from unittest.mock import patch, MagicMock

from prome_claw.monitor import (
    MetricType,
    MetricsBackend,
    MetricsConfig,
    MetricsImpl,
    create_metrics,
    NoopMetrics,
    FileLogMetrics,
    PrometheusMetrics,
    SLA_THRESHOLDS,
)


class TestMetricsConfig:
    def test_default_config(self):
        config = MetricsConfig()
        assert config.backend == MetricsBackend.NOOP
        assert config.prometheus_port == 9090
        assert config.file_log_path == "logs/metrics.jsonl"
        assert config.collect_interval_seconds == 15.0

    def test_custom_config(self):
        config = MetricsConfig(
            backend=MetricsBackend.PROMETHEUS,
            prometheus_port=8080,
            file_log_path="custom/metrics.log",
            collect_interval_seconds=30.0
        )
        assert config.backend == MetricsBackend.PROMETHEUS
        assert config.prometheus_port == 8080
        assert config.file_log_path == "custom/metrics.log"
        assert config.collect_interval_seconds == 30.0


class TestNoopMetrics:
    @pytest.fixture
    def metrics(self):
        config = MetricsConfig(backend=MetricsBackend.NOOP)
        impl = MetricsImpl(config)
        return impl

    @pytest.mark.asyncio
    async def test_noop_initialize(self, metrics):
        config = MetricsConfig(backend=MetricsBackend.NOOP)
        await metrics.initialize(config)
        assert metrics._backend is not None

    @pytest.mark.asyncio
    async def test_noop_counter(self, metrics):
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        counter = metrics.counter("test_counter")
        metrics.increment(counter)
        metrics.increment(counter, 5.0)

    @pytest.mark.asyncio
    async def test_noop_histogram(self, metrics):
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        histogram = metrics.histogram("test_histogram")
        metrics.observe(histogram, 0.5)
        metrics.observe(histogram, 1.5)

    @pytest.mark.asyncio
    async def test_noop_gauge(self, metrics):
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        gauge = metrics.gauge("test_gauge")
        metrics.set_gauge(gauge, 42.0)

    @pytest.mark.asyncio
    async def test_noop_get_all_metrics(self, metrics):
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        all_metrics = metrics.get_all_metrics()
        assert all_metrics["backend"] == "noop"

    @pytest.mark.asyncio
    async def test_noop_check_sla_compliance(self, metrics):
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        compliance = await metrics.check_sla_compliance()
        assert all(compliance.values())


class TestFileLogMetrics:
    @pytest.fixture
    def temp_log_path(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
            path = f.name
        yield path
        if os.path.exists(path):
            os.unlink(path)

    @pytest.mark.asyncio
    async def test_file_log_counter(self, temp_log_path):
        config = MetricsConfig(
            backend=MetricsBackend.FILE_LOG,
            file_log_path=temp_log_path
        )
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        counter = metrics.counter("prome_llm_call_total", {"provider": "zhipu", "model": "glm-4", "cached": "true"})
        metrics.increment(counter)
        metrics.increment(counter, 2.0)
        
        with open(temp_log_path, 'r') as f:
            lines = f.readlines()
        
        assert len(lines) == 2
        for line in lines:
            entry = json.loads(line)
            assert "timestamp" in entry
            assert "prome_llm_call_total" in entry["metric"]
            assert entry["operation"] == "increment"

    @pytest.mark.asyncio
    async def test_file_log_histogram(self, temp_log_path):
        config = MetricsConfig(
            backend=MetricsBackend.FILE_LOG,
            file_log_path=temp_log_path
        )
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        histogram = metrics.histogram("prome_loop_duration_seconds", {"phase": "inner"})
        metrics.observe(histogram, 0.5)
        metrics.observe(histogram, 1.2)
        
        with open(temp_log_path, 'r') as f:
            lines = f.readlines()
        
        assert len(lines) == 2
        for line in lines:
            entry = json.loads(line)
            assert entry["operation"] == "observe"

    @pytest.mark.asyncio
    async def test_file_log_gauge(self, temp_log_path):
        config = MetricsConfig(
            backend=MetricsBackend.FILE_LOG,
            file_log_path=temp_log_path
        )
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        gauge = metrics.gauge("prome_llm_cache_hit_ratio", {"layer": "l1"})
        metrics.set_gauge(gauge, 0.85)
        
        with open(temp_log_path, 'r') as f:
            lines = f.readlines()
        
        assert len(lines) == 1
        entry = json.loads(lines[0])
        assert entry["operation"] == "set"
        assert entry["value"] == 0.85

    @pytest.mark.asyncio
    async def test_file_log_get_all_metrics(self, temp_log_path):
        config = MetricsConfig(
            backend=MetricsBackend.FILE_LOG,
            file_log_path=temp_log_path
        )
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        counter = metrics.counter("test_metric")
        metrics.increment(counter, 5.0)
        
        all_metrics = metrics.get_all_metrics()
        assert all_metrics["backend"] == "file_log"


class TestMetricsImpl:
    @pytest.mark.asyncio
    async def test_initialize_noop(self):
        metrics = MetricsImpl()
        config = MetricsConfig(backend=MetricsBackend.NOOP)
        await metrics.initialize(config)
        assert metrics._backend is not None
        assert isinstance(metrics._backend, NoopMetrics)

    @pytest.mark.asyncio
    async def test_initialize_file_log(self):
        with tempfile.NamedTemporaryFile(suffix='.jsonl', delete=False) as f:
            temp_path = f.name
        
        try:
            metrics = MetricsImpl()
            config = MetricsConfig(
                backend=MetricsBackend.FILE_LOG,
                file_log_path=temp_path
            )
            await metrics.initialize(config)
            assert metrics._backend is not None
            assert isinstance(metrics._backend, FileLogMetrics)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    @pytest.mark.asyncio
    async def test_shutdown(self):
        metrics = MetricsImpl()
        config = MetricsConfig(backend=MetricsBackend.NOOP)
        await metrics.initialize(config)
        await metrics.shutdown()
        assert metrics._backend is not None

    @pytest.mark.asyncio
    async def test_record_loop_duration(self):
        metrics = MetricsImpl()
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        
        metrics.record_loop_duration("inner", 0.5)
        metrics.record_loop_duration("middle", 2.0)
        metrics.record_loop_duration("outer", 10.0)

    @pytest.mark.asyncio
    async def test_record_llm_call(self):
        metrics = MetricsImpl()
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        
        metrics.record_llm_call("zhipu", "glm-4", False, 1.5)
        metrics.record_llm_call("zhipu", "glm-4", True, 0.01)

    @pytest.mark.asyncio
    async def test_set_cache_hit_ratio(self):
        metrics = MetricsImpl()
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        
        metrics.set_cache_hit_ratio("l1", 0.85)
        metrics.set_cache_hit_ratio("l2", 0.72)

    @pytest.mark.asyncio
    async def test_record_memory_access(self):
        metrics = MetricsImpl()
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        
        metrics.record_memory_access("ram", 0.005)
        metrics.record_memory_access("vector", 0.08)
        metrics.record_memory_access("graph", 0.3)

    @pytest.mark.asyncio
    async def test_record_skill_execution(self):
        metrics = MetricsImpl()
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        
        metrics.record_skill_execution("calculate", "built_in", "success")
        metrics.record_skill_execution("search", "managed", "failure")

    @pytest.mark.asyncio
    async def test_set_skill_evaluation_score(self):
        metrics = MetricsImpl()
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        
        metrics.set_skill_evaluation_score("custom_skill", 0.85)

    @pytest.mark.asyncio
    async def test_set_rl_training_reward(self):
        metrics = MetricsImpl()
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        
        metrics.set_rl_training_reward("exploration", 0.75)

    @pytest.mark.asyncio
    async def test_record_error(self):
        metrics = MetricsImpl()
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        
        metrics.record_error("timeout", "high", "inner")
        metrics.record_error("network_error", "critical", "llm")

    @pytest.mark.asyncio
    async def test_set_active_tasks_count(self):
        metrics = MetricsImpl()
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        
        metrics.set_active_tasks_count("inner", 5)
        metrics.set_active_tasks_count("outer", 2)


class TestSLACompliance:
    @pytest.mark.asyncio
    async def test_sla_compliance_noop(self):
        metrics = MetricsImpl()
        await metrics.initialize(MetricsConfig(backend=MetricsBackend.NOOP))
        
        compliance = await metrics.check_sla_compliance()
        
        assert "inner_loop_response" in compliance
        assert "memory_ram_latency" in compliance
        assert "memory_vector_latency" in compliance
        assert "memory_graph_latency" in compliance
        assert "llm_call_latency" in compliance
        
        assert all(compliance.values())

    @pytest.mark.asyncio
    async def test_sla_compliance_file_log(self):
        with tempfile.NamedTemporaryFile(suffix='.jsonl', delete=False) as f:
            temp_path = f.name
        
        try:
            metrics = MetricsImpl()
            config = MetricsConfig(
                backend=MetricsBackend.FILE_LOG,
                file_log_path=temp_path
            )
            await metrics.initialize(config)
            
            histogram = metrics.histogram("prome_loop_duration_seconds", {"phase": "inner"})
            metrics.observe(histogram, 0.5)
            metrics.observe(histogram, 0.8)
            
            compliance = await metrics.check_sla_compliance()
            assert compliance["inner_loop_response"] is True
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class TestCreateMetrics:
    def test_create_metrics_default(self):
        metrics = create_metrics()
        assert isinstance(metrics, MetricsImpl)

    def test_create_metrics_with_config(self):
        config = MetricsConfig(backend=MetricsBackend.NOOP)
        metrics = create_metrics(config)
        assert isinstance(metrics, MetricsImpl)


class TestPrometheusMetrics:
    @pytest.mark.asyncio
    async def test_prometheus_initialize(self):
        config = MetricsConfig(
            backend=MetricsBackend.PROMETHEUS,
            prometheus_port=9091
        )
        metrics = MetricsImpl()
        await metrics.initialize(config)
        assert metrics._backend is not None
        assert isinstance(metrics._backend, PrometheusMetrics)

    @pytest.mark.asyncio
    async def test_prometheus_counter(self):
        config = MetricsConfig(
            backend=MetricsBackend.PROMETHEUS,
            prometheus_port=9092
        )
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        counter = metrics.counter("prome_llm_call_total", {"provider": "zhipu", "model": "glm-4", "cached": "false"})
        metrics.increment(counter)
        metrics.increment(counter, 5.0)

    @pytest.mark.asyncio
    async def test_prometheus_histogram(self):
        config = MetricsConfig(
            backend=MetricsBackend.PROMETHEUS,
            prometheus_port=9093
        )
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        histogram = metrics.histogram("prome_loop_duration_seconds", {"phase": "inner"})
        metrics.observe(histogram, 0.5)
        metrics.observe(histogram, 1.2)

    @pytest.mark.asyncio
    async def test_prometheus_gauge(self):
        config = MetricsConfig(
            backend=MetricsBackend.PROMETHEUS,
            prometheus_port=9094
        )
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        gauge = metrics.gauge("prome_llm_cache_hit_ratio", {"layer": "l1"})
        metrics.set_gauge(gauge, 0.85)

    @pytest.mark.asyncio
    async def test_prometheus_get_all_metrics(self):
        config = MetricsConfig(
            backend=MetricsBackend.PROMETHEUS,
            prometheus_port=9095
        )
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        all_metrics = metrics.get_all_metrics()
        assert isinstance(all_metrics, dict)
        assert all_metrics["backend"] == "prometheus"
