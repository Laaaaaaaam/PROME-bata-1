"""
Comprehensive tests for enhanced Proxy Manager features
Tests Metrics, Auth, Circuit Breaker, and new Providers
"""
import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch, MagicMock

from prome_claw.downloader import (
    ProxyManagerImpl,
    ProxyConfig,
    ProviderProfile,
    ProviderType,
    AuthMethod,
    AuthManager,
    APIKeyAuth,
    OAuth2Auth,
    JWTAuth
)
from prome_claw.monitor import (
    MetricsImpl,
    MetricsConfig,
    MetricsBackend,
    NoopMetrics,
    FileLogMetrics
)
from prome_claw.scheduler.circuit_breaker import CircuitBreaker, CircuitState


class TestMetrics:
    """Tests for Metrics implementation"""
    
    @pytest.mark.asyncio
    async def test_noop_metrics(self):
        """Test NoopMetrics backend"""
        config = MetricsConfig(backend=MetricsBackend.NOOP)
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        counter = metrics.counter("test_counter")
        metrics.increment(counter)
        
        histogram = metrics.histogram("test_histogram")
        metrics.observe(histogram, 0.5)
        
        gauge = metrics.gauge("test_gauge")
        metrics.set_gauge(gauge, 100)
        
        all_metrics = metrics.get_all_metrics()
        assert all_metrics["backend"] == "noop"
        assert all_metrics["initialized"] is True
        
        await metrics.shutdown()
    
    @pytest.mark.asyncio
    async def test_file_log_metrics(self, tmp_path):
        """Test FileLogMetrics backend"""
        log_file = tmp_path / "metrics.jsonl"
        config = MetricsConfig(
            backend=MetricsBackend.FILE_LOG,
            file_log_path=str(log_file)
        )
        
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        counter = metrics.counter("test_counter", labels={"service": "test"})
        metrics.increment(counter, value=5.0)
        
        histogram = metrics.histogram("test_histogram")
        metrics.observe(histogram, 0.123)
        
        import time
        time.sleep(0.1)
        
        assert log_file.exists()
        
        with open(log_file, 'r') as f:
            content = f.read()
            assert "test_counter" in content
        
        await metrics.shutdown()
    
    @pytest.mark.asyncio
    async def test_prometheus_metrics(self):
        """Test PrometheusMetrics backend"""
        config = MetricsConfig(
            backend=MetricsBackend.PROMETHEUS,
            prometheus_port=9091
        )
        
        metrics = MetricsImpl()
        await metrics.initialize(config)
        
        counter = metrics.counter("prome_test_counter", labels={"provider": "test"})
        metrics.increment(counter, labels={"provider": "test"})
        
        histogram = metrics.histogram(
            "prome_test_histogram",
            buckets=[0.1, 0.5, 1.0, 5.0]
        )
        metrics.observe(histogram, 0.5)
        
        gauge = metrics.gauge("prome_test_gauge")
        metrics.set_gauge(gauge, 42.0)
        
        all_metrics = metrics.get_all_metrics()
        assert all_metrics["backend"] in ["prometheus", "noop"]
        
        await metrics.shutdown()


class TestAuth:
    """Tests for Authentication adapters"""
    
    @pytest.mark.asyncio
    async def test_api_key_auth(self):
        """Test API Key authentication"""
        auth = APIKeyAuth()
        
        context = await auth.authenticate({"api_key": "test-api-key-123"})
        
        assert context.is_valid()
        assert context.access_token == "test-api-key-123"
        assert "full_access" in context.scopes
        
        authorized = await auth.authorize(context, "llm:generate")
        assert authorized is True
        
        revoked = await auth.revoke(context)
        assert revoked is True
    
    @pytest.mark.asyncio
    async def test_jwt_auth(self):
        """Test JWT authentication"""
        auth = JWTAuth(
            secret="test-secret-key",
            algorithm="HS256",
            expiry_seconds=3600
        )
        
        context = await auth.authenticate({
            "user_id": "user123",
            "scopes": ["read", "write"]
        })
        
        assert context.is_valid()
        assert context.user_id == "user123"
        assert "read" in context.scopes
        assert "write" in context.scopes
        
        new_context = await auth.refresh_token(context)
        assert new_context.is_valid()
        
        import time
        time.sleep(0.1)
        
        new_context2 = await auth.refresh_token(context)
        assert new_context2.is_valid()
    
    @pytest.mark.asyncio
    async def test_auth_manager(self):
        """Test Auth Manager with multiple adapters"""
        manager = AuthManager()
        
        manager.register_adapter("api_key", APIKeyAuth())
        manager.register_adapter("jwt", JWTAuth(secret="test-secret"))
        
        api_context = await manager.authenticate(
            "api_key",
            {"api_key": "test-key"}
        )
        assert api_context.is_valid()
        
        jwt_context = await manager.authenticate(
            "jwt",
            {"user_id": "user123"}
        )
        assert jwt_context.is_valid()


class TestCircuitBreaker:
    """Tests for Circuit Breaker integration"""
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_creation(self):
        """Test circuit breaker is created for each provider"""
        profiles = [
            ProviderProfile(
                provider=ProviderType.ZHIPU,
                model="glm-4-flash",
                api_key="test-key",
                priority=0
            ),
            ProviderProfile(
                provider=ProviderType.OPENAI,
                model="gpt-4",
                api_key="test-key",
                priority=1
            )
        ]
        
        config = ProxyConfig(profiles=profiles, failover_enabled=True)
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        assert len(manager.circuit_breakers) == 2
        assert "zhipu:glm-4-flash" in manager.circuit_breakers
        assert "openai:gpt-4" in manager.circuit_breakers
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_status(self):
        """Test getting circuit breaker status"""
        profiles = [
            ProviderProfile(
                provider=ProviderType.ZHIPU,
                model="glm-4-flash",
                api_key="test-key",
                priority=0
            )
        ]
        
        config = ProxyConfig(profiles=profiles)
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        status = manager.get_circuit_breaker_status()
        
        assert "zhipu:glm-4-flash" in status
        assert status["zhipu:glm-4-flash"]["state"] == "closed"
    
    @pytest.mark.asyncio
    async def test_circuit_breaker_reset(self):
        """Test resetting circuit breaker"""
        profiles = [
            ProviderProfile(
                provider=ProviderType.ZHIPU,
                model="glm-4-flash",
                api_key="test-key",
                priority=0
            )
        ]
        
        config = ProxyConfig(profiles=profiles)
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        result = manager.reset_circuit_breaker("zhipu", "glm-4-flash")
        assert result is True
        
        result = manager.reset_circuit_breaker("unknown", "model")
        assert result is False


class TestNewProviders:
    """Tests for new provider implementations"""
    
    @pytest.mark.asyncio
    async def test_claude_provider_call(self):
        """Test Claude provider call structure"""
        profiles = [
            ProviderProfile(
                provider=ProviderType.CLAUDE,
                model="claude-3-opus",
                api_key="test-key",
                priority=0
            )
        ]
        
        config = ProxyConfig(profiles=profiles)
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        with patch.object(manager, '_call_claude', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = "Claude response"
            
            result = await manager.generate("test prompt")
            assert result == "Claude response"
    
    @pytest.mark.asyncio
    async def test_gemini_provider_call(self):
        """Test Gemini provider call structure"""
        profiles = [
            ProviderProfile(
                provider=ProviderType.GEMINI,
                model="gemini-pro",
                api_key="test-key",
                priority=0
            )
        ]
        
        config = ProxyConfig(profiles=profiles)
        manager = ProxyManagerImpl()
        await manager.initialize(config)
        
        with patch.object(manager, '_call_gemini', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = "Gemini response"
            
            result = await manager.generate("test prompt")
            assert result == "Gemini response"


class TestIntegration:
    """Integration tests for all enhanced features"""
    
    @pytest.mark.asyncio
    async def test_full_integration(self, tmp_path):
        """Test full integration of all features"""
        metrics_config = MetricsConfig(
            backend=MetricsBackend.FILE_LOG,
            file_log_path=str(tmp_path / "metrics.jsonl")
        )
        
        metrics = MetricsImpl()
        await metrics.initialize(metrics_config)
        
        profiles = [
            ProviderProfile(
                provider=ProviderType.ZHIPU,
                model="glm-4-flash",
                api_key="test-key-1",
                priority=0
            ),
            ProviderProfile(
                provider=ProviderType.OPENAI,
                model="gpt-4",
                api_key="test-key-2",
                priority=1
            )
        ]
        
        config = ProxyConfig(
            profiles=profiles,
            failover_enabled=True,
            cache_enabled=True
        )
        
        manager = ProxyManagerImpl(metrics=metrics)
        await manager.initialize(config)
        
        assert manager.cache is not None
        assert manager.health_checker is not None
        assert len(manager.circuit_breakers) == 2
        
        with patch.object(manager, '_call_llm', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = "test response"
            
            result = await manager.generate("test prompt")
            assert result == "test response"
        
        stats = manager.get_stats()
        assert stats["total_calls"] == 1
        assert stats["successful_calls"] == 1
        
        cb_status = manager.get_circuit_breaker_status()
        assert len(cb_status) == 2
        
        await metrics.shutdown()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
