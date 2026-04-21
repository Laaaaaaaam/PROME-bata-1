import pytest
import asyncio
import time
from datetime import datetime
from uuid import uuid4

import sys
sys.path.insert(0, 'e:\\PROME\\prome-claw')

from memory.context_ram import ContextRAM, ContextRAMConfig, ExecutionLog, Hypothesis
from memory.vector_db import ChromaVectorDB, VectorDBConfig
from memory.graph_db import KnowledgeGraph, GraphDBConfig
from memory.manager import MemoryManager, MemoryManagerConfig


class MockMetrics:
    def __init__(self):
        self.records = []
    
    def record_memory_access(self, layer: str, latency: float):
        self.records.append({"layer": layer, "latency": latency})


@pytest.fixture
def mock_metrics():
    return MockMetrics()


@pytest.fixture
def context_ram_config():
    return ContextRAMConfig(max_size=100, enable_metrics=True)


@pytest.fixture
def vector_db_config():
    return VectorDBConfig(
        backend="chroma",
        persist_directory="data/test_chroma_db",
        embedding_model="all-MiniLM-L6-v2",
        quantized=True,
        pool_max_connections=5,
        pool_min_connections=1,
        enable_metrics=True,
    )


@pytest.fixture
def graph_db_config():
    return GraphDBConfig(
        backend="neo4j",
        uri=None,
        username=None,
        password=None,
        pool_max_connections=5,
        pool_min_connections=1,
        enable_metrics=True,
    )


@pytest.fixture
def sample_execution_log():
    return ExecutionLog(
        log_id=uuid4(),
        timestamp=datetime.utcnow(),
        action_name="test_action",
        parameters={"param1": "value1"},
        success=False,
        expected_outcome="expected result",
        actual_feedback={"result": "actual result"},
        error_delta="timeout error",
    )


@pytest.fixture
def sample_hypothesis():
    return Hypothesis(
        hypothesis_id=uuid4(),
        created_at=datetime.utcnow(),
        source_log_ids=[uuid4()],
        problem_statement="Test problem",
        proposed_solution="Test solution",
        expected_improvement="Test improvement",
        status="PENDING",
    )


class TestContextRAM:
    def test_context_ram_initialization(self, context_ram_config, mock_metrics):
        ram = ContextRAM(context_ram_config, mock_metrics)
        assert ram.config.max_size == 100
        assert ram._max_size == 100
    
    def test_add_execution_log(self, context_ram_config, mock_metrics, sample_execution_log):
        ram = ContextRAM(context_ram_config, mock_metrics)
        log_id = ram.add_execution_log(sample_execution_log)
        assert log_id == str(sample_execution_log.log_id)
        assert len(ram._execution_logs) == 1
    
    def test_add_hypothesis(self, context_ram_config, mock_metrics, sample_hypothesis):
        ram = ContextRAM(context_ram_config, mock_metrics)
        hypothesis_id = ram.add_hypothesis(sample_hypothesis)
        assert hypothesis_id == str(sample_hypothesis.hypothesis_id)
        assert len(ram._hypotheses) == 1
    
    def test_get_recent_logs(self, context_ram_config, mock_metrics, sample_execution_log):
        ram = ContextRAM(context_ram_config, mock_metrics)
        for i in range(15):
            log = ExecutionLog(
                log_id=uuid4(),
                action_name=f"action_{i}",
                success=True,
                expected_outcome="expected",
                actual_feedback={},
            )
            ram.add_execution_log(log)
        
        recent_logs = ram.get_recent_logs(10)
        assert len(recent_logs) == 10
    
    def test_get_log_by_id(self, context_ram_config, mock_metrics, sample_execution_log):
        ram = ContextRAM(context_ram_config, mock_metrics)
        ram.add_execution_log(sample_execution_log)
        
        retrieved_log = ram.get_log_by_id(str(sample_execution_log.log_id))
        assert retrieved_log is not None
        assert retrieved_log.log_id == sample_execution_log.log_id
    
    def test_circular_buffer_behavior(self, mock_metrics):
        config = ContextRAMConfig(max_size=10, enable_metrics=True)
        ram = ContextRAM(config, mock_metrics)
        
        for i in range(15):
            log = ExecutionLog(
                log_id=uuid4(),
                action_name=f"action_{i}",
                success=True,
                expected_outcome="expected",
                actual_feedback={},
            )
            ram.add_execution_log(log)
        
        assert len(ram._execution_logs) == 10
    
    def test_performance_sla(self, context_ram_config, mock_metrics, sample_execution_log):
        ram = ContextRAM(context_ram_config, mock_metrics)
        
        latencies = []
        for i in range(100):
            start = time.time()
            ram.add_execution_log(sample_execution_log)
            latency = (time.time() - start) * 1000
            latencies.append(latency)
        
        avg_latency = sum(latencies) / len(latencies)
        assert avg_latency < 10, f"Average latency {avg_latency}ms exceeds 10ms SLA"
    
    def test_get_stats(self, context_ram_config, mock_metrics, sample_execution_log):
        ram = ContextRAM(context_ram_config, mock_metrics)
        ram.add_execution_log(sample_execution_log)
        
        stats = ram.get_stats()
        assert stats["current_log_count"] == 1
        assert stats["max_size"] == 100


class TestChromaVectorDB:
    def test_vector_db_initialization(self, vector_db_config, mock_metrics):
        vdb = ChromaVectorDB(vector_db_config, mock_metrics)
        assert vdb.config.persist_directory == "data/test_chroma_db"
        assert vdb.config.quantized is True
    
    def test_store_error_case(self, vector_db_config, mock_metrics, sample_execution_log):
        vdb = ChromaVectorDB(vector_db_config, mock_metrics)
        log_id = vdb.store_error_case(sample_execution_log)
        assert log_id == str(sample_execution_log.log_id)
    
    def test_store_success_case(self, vector_db_config, mock_metrics):
        vdb = ChromaVectorDB(vector_db_config, mock_metrics)
        log = ExecutionLog(
            log_id=uuid4(),
            action_name="success_action",
            success=True,
            expected_outcome="expected",
            actual_feedback={},
        )
        log_id = vdb.store_success_case(log)
        assert log_id == str(log.log_id)
    
    def test_retrieve_similar_errors(self, vector_db_config, mock_metrics, sample_execution_log):
        vdb = ChromaVectorDB(vector_db_config, mock_metrics)
        vdb.store_error_case(sample_execution_log)
        
        similar = vdb.retrieve_similar_errors("timeout error")
        assert isinstance(similar, list)
    
    def test_get_statistics(self, vector_db_config, mock_metrics, sample_execution_log):
        vdb = ChromaVectorDB(vector_db_config, mock_metrics)
        vdb.store_error_case(sample_execution_log)
        
        stats = vdb.get_statistics()
        assert "error_count" in stats
        assert "model_info" in stats


class TestKnowledgeGraph:
    def test_graph_db_initialization(self, graph_db_config, mock_metrics):
        kg = KnowledgeGraph(graph_db_config, mock_metrics)
        assert kg.config.backend == "neo4j"
        assert kg._enabled is False
    
    def test_store_execution_log_disabled(self, graph_db_config, mock_metrics, sample_execution_log):
        kg = KnowledgeGraph(graph_db_config, mock_metrics)
        log_id = kg.store_execution_log(sample_execution_log)
        assert log_id == str(sample_execution_log.log_id)
    
    def test_store_hypothesis_disabled(self, graph_db_config, mock_metrics, sample_hypothesis):
        kg = KnowledgeGraph(graph_db_config, mock_metrics)
        hypothesis_id = kg.store_hypothesis(sample_hypothesis)
        assert hypothesis_id == str(sample_hypothesis.hypothesis_id)
    
    def test_get_statistics_disabled(self, graph_db_config, mock_metrics):
        kg = KnowledgeGraph(graph_db_config, mock_metrics)
        stats = kg.get_statistics()
        assert stats["enabled"] is False


class TestMemoryManager:
    def test_memory_manager_initialization(self, mock_metrics):
        manager = MemoryManager(metrics=mock_metrics)
        assert manager.context_ram is not None
        assert manager.vector_db is not None
        assert manager.graph_db is not None
    
    @pytest.mark.asyncio
    async def test_store_experience(self, mock_metrics, sample_execution_log):
        manager = MemoryManager(metrics=mock_metrics)
        await manager.store_experience(sample_execution_log, "error")
        
        recent_logs = manager.get_recent_logs(1)
        assert len(recent_logs) == 1
    
    @pytest.mark.asyncio
    async def test_retrieve_relevant_context(self, mock_metrics, sample_execution_log):
        manager = MemoryManager(metrics=mock_metrics)
        await manager.store_experience(sample_execution_log, "error")
        
        context = await manager.retrieve_relevant_context("timeout error")
        assert "ram" in context
        assert "vector" in context
        assert "graph" in context
    
    @pytest.mark.asyncio
    async def test_store_hypothesis(self, mock_metrics, sample_hypothesis):
        manager = MemoryManager(metrics=mock_metrics)
        hypothesis_id = await manager.store_hypothesis(sample_hypothesis)
        assert hypothesis_id == str(sample_hypothesis.hypothesis_id)
    
    @pytest.mark.asyncio
    async def test_retrieve_hypotheses(self, mock_metrics, sample_hypothesis):
        manager = MemoryManager(metrics=mock_metrics)
        await manager.store_hypothesis(sample_hypothesis)
        
        hypotheses = await manager.retrieve_hypotheses(status="PENDING")
        assert "ram" in hypotheses
        assert len(hypotheses["ram"]) == 1
    
    @pytest.mark.asyncio
    async def test_update_hypothesis_status(self, mock_metrics, sample_hypothesis):
        manager = MemoryManager(metrics=mock_metrics)
        await manager.store_hypothesis(sample_hypothesis)
        
        success = await manager.update_hypothesis_status(
            str(sample_hypothesis.hypothesis_id),
            "TESTING"
        )
        assert success is True
        
        hypothesis = manager.get_hypothesis_by_id(str(sample_hypothesis.hypothesis_id))
        assert hypothesis.status == "TESTING"
    
    @pytest.mark.asyncio
    async def test_query_error_patterns(self, mock_metrics, sample_execution_log):
        manager = MemoryManager(metrics=mock_metrics)
        await manager.store_experience(sample_execution_log, "error")
        
        patterns = await manager.query_error_patterns("timeout error")
        assert "similar_errors" in patterns
        assert "graph_patterns" in patterns
        assert "successful_solutions" in patterns
    
    def test_get_statistics(self, mock_metrics):
        manager = MemoryManager(metrics=mock_metrics)
        stats = manager.get_statistics()
        
        assert "context_ram" in stats
        assert "vector_db" in stats
        assert "graph_db" in stats
    
    @pytest.mark.asyncio
    async def test_performance_sla_integration(self, mock_metrics, sample_execution_log):
        manager = MemoryManager(metrics=mock_metrics)
        
        ram_latencies = []
        for i in range(50):
            start = time.time()
            manager.context_ram.add_execution_log(sample_execution_log)
            latency = (time.time() - start) * 1000
            ram_latencies.append(latency)
        
        avg_ram_latency = sum(ram_latencies) / len(ram_latencies)
        assert avg_ram_latency < 10, f"Context RAM average latency {avg_ram_latency}ms exceeds 10ms SLA"
    
    def test_clear_all(self, mock_metrics):
        manager = MemoryManager(metrics=mock_metrics)
        manager.clear_all()
        
        stats = manager.get_statistics()
        assert stats["context_ram"]["current_log_count"] == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
