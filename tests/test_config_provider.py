import pytest
import asyncio
import os
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch, MagicMock
import time

from prome_claw.config import (
    IConfigProvider,
    ConfigCenterConfig,
    ConsulConfig,
    EtcdConfig,
    BackendType,
    EnvProvider,
    ConsulProvider,
    EtcdProvider,
    ConfigProviderFactory,
)


class TestEnvProvider:
    @pytest.fixture
    def temp_env_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write("TEST_KEY1=value1\n")
            f.write("TEST_KEY2=123\n")
            f.write("TEST_KEY3=true\n")
            f.write("TEST_JSON={\"key\": \"value\"}\n")
            temp_path = f.name
        
        yield temp_path
        
        if os.path.exists(temp_path):
            os.unlink(temp_path)
    
    @pytest.fixture
    def env_provider(self, temp_env_file):
        return EnvProvider(env_file=temp_env_file, prefix="PROME_")
    
    def test_get_string_value(self, env_provider):
        result = env_provider.get("TEST_KEY1")
        assert result == "value1"
    
    def test_get_integer_value(self, env_provider):
        result = env_provider.get("TEST_KEY2")
        assert result == 123
    
    def test_get_boolean_value(self, env_provider):
        result = env_provider.get("TEST_KEY3")
        assert result is True
    
    def test_get_json_value(self, env_provider):
        result = env_provider.get("TEST_JSON")
        assert result == {"key": "value"}
    
    def test_get_nonexistent_key(self, env_provider):
        result = env_provider.get("NONEXISTENT_KEY")
        assert result is None
    
    def test_get_from_environment(self, env_provider):
        os.environ["PROME_ENV_TEST"] = "env_value"
        result = env_provider.get("ENV_TEST")
        assert result == "env_value"
        del os.environ["PROME_ENV_TEST"]
    
    def test_get_all(self, env_provider):
        all_config = env_provider.get_all()
        assert "TEST_KEY1" in all_config
        assert all_config["TEST_KEY1"] == "value1"
        assert "TEST_KEY2" in all_config
        assert all_config["TEST_KEY2"] == 123
    
    def test_set_value(self, env_provider, temp_env_file):
        env_provider.set("NEW_KEY", "new_value")
        result = env_provider.get("NEW_KEY")
        assert result == "new_value"
    
    def test_delete_value(self, env_provider):
        env_provider.set("DELETE_KEY", "delete_value")
        env_provider.delete("DELETE_KEY")
        result = env_provider.get("DELETE_KEY")
        assert result is None
    
    @pytest.mark.asyncio
    async def test_watch_hot_reload(self, env_provider, temp_env_file):
        callback_called = False
        received_value = None
        
        async def callback(value):
            nonlocal callback_called, received_value
            callback_called = True
            received_value = value
        
        await env_provider.watch("TEST_KEY1", callback)
        
        await asyncio.sleep(0.5)
        
        with open(temp_env_file, 'a') as f:
            f.write("TEST_KEY1=updated_value\n")
        
        start_time = time.time()
        while not callback_called and (time.time() - start_time) < 5:
            await asyncio.sleep(0.1)
        
        assert callback_called, "Hot reload callback was not triggered within 5 seconds"
        assert received_value == "updated_value"
        
        await env_provider.close()
    
    @pytest.mark.asyncio
    async def test_close(self, env_provider):
        await env_provider.close()
        assert not env_provider._running


class TestConsulProvider:
    @pytest.fixture
    def consul_config(self):
        return ConsulConfig(
            host="localhost",
            port=8500,
            prefix="prome-claw",
            watch_interval=0.5
        )
    
    @pytest.fixture
    def mock_consul_client(self):
        with patch('prome_claw.config.consul_provider.consul') as mock_consul:
            with patch('prome_claw.config.consul_provider.CONSUL_AVAILABLE', True):
                mock_client = MagicMock()
                mock_consul.Consul.return_value = mock_client
                yield mock_client
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.consul_provider'), 'consul') or 
        __import__('prome_claw.config.consul_provider').consul is None,
        reason="python-consul not installed"
    )
    def test_get_value(self, consul_config, mock_consul_client):
        mock_consul_client.kv.get.return_value = (
            1,
            {'Key': 'prome-claw/test_key', 'Value': b'"test_value"'}
        )
        
        provider = ConsulProvider(consul_config)
        result = provider.get("test_key")
        
        assert result == "test_value"
        mock_consul_client.kv.get.assert_called_once_with("prome-claw/test_key")
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.consul_provider'), 'consul') or 
        __import__('prome_claw.config.consul_provider').consul is None,
        reason="python-consul not installed"
    )
    def test_get_integer_value(self, consul_config, mock_consul_client):
        mock_consul_client.kv.get.return_value = (
            1,
            {'Key': 'prome-claw/int_key', 'Value': b'123'}
        )
        
        provider = ConsulProvider(consul_config)
        result = provider.get("int_key")
        
        assert result == 123
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.consul_provider'), 'consul') or 
        __import__('prome_claw.config.consul_provider').consul is None,
        reason="python-consul not installed"
    )
    def test_get_nonexistent_key(self, consul_config, mock_consul_client):
        mock_consul_client.kv.get.return_value = (1, None)
        
        provider = ConsulProvider(consul_config)
        result = provider.get("nonexistent_key")
        
        assert result is None
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.consul_provider'), 'consul') or 
        __import__('prome_claw.config.consul_provider').consul is None,
        reason="python-consul not installed"
    )
    def test_set_value(self, consul_config, mock_consul_client):
        provider = ConsulProvider(consul_config)
        provider.set("new_key", "new_value")
        
        mock_consul_client.kv.put.assert_called_once_with(
            "prome-claw/new_key",
            '"new_value"'
        )
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.consul_provider'), 'consul') or 
        __import__('prome_claw.config.consul_provider').consul is None,
        reason="python-consul not installed"
    )
    def test_delete_value(self, consul_config, mock_consul_client):
        provider = ConsulProvider(consul_config)
        provider._cache["delete_key"] = "delete_value"
        provider.delete("delete_key")
        
        mock_consul_client.kv.delete.assert_called_once_with("prome-claw/delete_key")
        assert "delete_key" not in provider._cache
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.consul_provider'), 'consul') or 
        __import__('prome_claw.config.consul_provider').consul is None,
        reason="python-consul not installed"
    )
    def test_get_all(self, consul_config, mock_consul_client):
        mock_consul_client.kv.get.return_value = (
            1,
            [
                {'Key': 'prome-claw/key1', 'Value': b'"value1"'},
                {'Key': 'prome-claw/key2', 'Value': b'123'},
            ]
        )
        
        provider = ConsulProvider(consul_config)
        result = provider.get_all()
        
        assert result == {"key1": "value1", "key2": 123}
    
    @pytest.mark.asyncio
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.consul_provider'), 'consul') or 
        __import__('prome_claw.config.consul_provider').consul is None,
        reason="python-consul not installed"
    )
    async def test_watch_hot_reload(self, consul_config, mock_consul_client):
        provider = ConsulProvider(consul_config)
        
        call_count = 0
        received_value = None
        
        async def callback(value):
            nonlocal call_count, received_value
            call_count += 1
            received_value = value
        
        mock_consul_client.kv.get.side_effect = [
            (1, {'Key': 'prome-claw/watch_key', 'Value': b'"initial_value"'}),
            (2, {'Key': 'prome-claw/watch_key', 'Value': b'"updated_value"'}),
        ]
        
        await provider.watch("watch_key", callback)
        
        start_time = time.time()
        while call_count < 1 and (time.time() - start_time) < 5:
            await asyncio.sleep(0.1)
        
        assert call_count >= 1, "Hot reload callback was not triggered within 5 seconds"
        assert received_value == "updated_value"
        
        await provider.close()
    
    @pytest.mark.asyncio
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.consul_provider'), 'consul') or 
        __import__('prome_claw.config.consul_provider').consul is None,
        reason="python-consul not installed"
    )
    async def test_close(self, consul_config, mock_consul_client):
        provider = ConsulProvider(consul_config)
        await provider.close()
        
        assert not provider._running
        assert len(provider._watch_tasks) == 0


class TestEtcdProvider:
    @pytest.fixture
    def etcd_config(self):
        return EtcdConfig(
            endpoints=["http://localhost:2379"],
            prefix="/prome-claw",
            watch_timeout=5.0
        )
    
    @pytest.fixture
    def mock_etcd_client(self):
        with patch('prome_claw.config.etcd_provider.etcd3') as mock_etcd3:
            with patch('prome_claw.config.etcd_provider.ETCD_AVAILABLE', True):
                mock_client = MagicMock()
                mock_etcd3.client.return_value = mock_client
                yield mock_client
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.etcd_provider'), 'etcd3') or 
        __import__('prome_claw.config.etcd_provider').etcd3 is None,
        reason="etcd3 not installed"
    )
    def test_get_value(self, etcd_config, mock_etcd_client):
        mock_etcd_client.get.return_value = (b'"test_value"', MagicMock(key=b'/prome-claw/test_key'))
        
        provider = EtcdProvider(etcd_config)
        result = provider.get("test_key")
        
        assert result == "test_value"
        mock_etcd_client.get.assert_called_once_with("/prome-claw/test_key")
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.etcd_provider'), 'etcd3') or 
        __import__('prome_claw.config.etcd_provider').etcd3 is None,
        reason="etcd3 not installed"
    )
    def test_get_integer_value(self, etcd_config, mock_etcd_client):
        mock_etcd_client.get.return_value = (b'123', MagicMock(key=b'/prome-claw/int_key'))
        
        provider = EtcdProvider(etcd_config)
        result = provider.get("int_key")
        
        assert result == 123
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.etcd_provider'), 'etcd3') or 
        __import__('prome_claw.config.etcd_provider').etcd3 is None,
        reason="etcd3 not installed"
    )
    def test_get_nonexistent_key(self, etcd_config, mock_etcd_client):
        mock_etcd_client.get.return_value = (None, None)
        
        provider = EtcdProvider(etcd_config)
        result = provider.get("nonexistent_key")
        
        assert result is None
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.etcd_provider'), 'etcd3') or 
        __import__('prome_claw.config.etcd_provider').etcd3 is None,
        reason="etcd3 not installed"
    )
    def test_set_value(self, etcd_config, mock_etcd_client):
        provider = EtcdProvider(etcd_config)
        provider.set("new_key", "new_value")
        
        mock_etcd_client.put.assert_called_once_with(
            "/prome-claw/new_key",
            '"new_value"'
        )
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.etcd_provider'), 'etcd3') or 
        __import__('prome_claw.config.etcd_provider').etcd3 is None,
        reason="etcd3 not installed"
    )
    def test_delete_value(self, etcd_config, mock_etcd_client):
        provider = EtcdProvider(etcd_config)
        provider._cache["delete_key"] = "delete_value"
        provider.delete("delete_key")
        
        mock_etcd_client.delete.assert_called_once_with("/prome-claw/delete_key")
        assert "delete_key" not in provider._cache
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.etcd_provider'), 'etcd3') or 
        __import__('prome_claw.config.etcd_provider').etcd3 is None,
        reason="etcd3 not installed"
    )
    def test_get_all(self, etcd_config, mock_etcd_client):
        mock_etcd_client.get_prefix.return_value = [
            (b'"value1"', MagicMock(key=b'/prome-claw/key1')),
            (b'123', MagicMock(key=b'/prome-claw/key2')),
        ]
        
        provider = EtcdProvider(etcd_config)
        result = provider.get_all()
        
        assert result == {"key1": "value1", "key2": 123}
    
    @pytest.mark.asyncio
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.etcd_provider'), 'etcd3') or 
        __import__('prome_claw.config.etcd_provider').etcd3 is None,
        reason="etcd3 not installed"
    )
    async def test_close(self, etcd_config, mock_etcd_client):
        provider = EtcdProvider(etcd_config)
        await provider.close()
        
        assert not provider._running
        assert len(provider._watch_tasks) == 0


class TestConfigProviderFactory:
    def test_create_env_provider(self):
        config = ConfigCenterConfig(backend=BackendType.ENV)
        provider = ConfigProviderFactory.create(config)
        
        assert isinstance(provider, EnvProvider)
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.consul_provider'), 'consul') or 
        __import__('prome_claw.config.consul_provider').consul is None,
        reason="python-consul not installed"
    )
    def test_create_consul_provider(self):
        config = ConfigCenterConfig(
            backend=BackendType.CONSUL,
            consul=ConsulConfig(host="localhost", port=8500)
        )
        
        with patch('prome_claw.config.consul_provider.consul'):
            with patch('prome_claw.config.consul_provider.CONSUL_AVAILABLE', True):
                provider = ConfigProviderFactory.create(config)
                assert isinstance(provider, ConsulProvider)
    
    @pytest.mark.skipif(
        not hasattr(__import__('prome_claw.config.etcd_provider'), 'etcd3') or 
        __import__('prome_claw.config.etcd_provider').etcd3 is None,
        reason="etcd3 not installed"
    )
    def test_create_etcd_provider(self):
        config = ConfigCenterConfig(
            backend=BackendType.ETCD,
            etcd=EtcdConfig(endpoints=["http://localhost:2379"])
        )
        
        with patch('prome_claw.config.etcd_provider.etcd3'):
            with patch('prome_claw.config.etcd_provider.ETCD_AVAILABLE', True):
                provider = ConfigProviderFactory.create(config)
                assert isinstance(provider, EtcdProvider)
    
    def test_create_from_yaml(self, tmp_path):
        yaml_content = """
config_center:
  backend: env
  env_file: .env
"""
        yaml_file = tmp_path / "test_config.yaml"
        yaml_file.write_text(yaml_content)
        
        provider = ConfigProviderFactory.create_from_yaml(str(yaml_file))
        assert isinstance(provider, EnvProvider)


class TestHotReloadPerformance:
    @pytest.mark.asyncio
    async def test_hot_reload_delay_under_5_seconds(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write("HOT_RELOAD_KEY=initial_value\n")
            temp_path = f.name
        
        try:
            provider = EnvProvider(env_file=temp_path, watch_interval=1.0)
            
            callback_times = []
            
            async def callback(value):
                callback_times.append(time.time())
            
            await provider.watch("HOT_RELOAD_KEY", callback)
            
            await asyncio.sleep(0.5)
            
            update_time = time.time()
            with open(temp_path, 'a') as f:
                f.write("HOT_RELOAD_KEY=updated_value\n")
            
            start_wait = time.time()
            while len(callback_times) < 1 and (time.time() - start_wait) < 10:
                await asyncio.sleep(0.1)
            
            assert len(callback_times) >= 1, "Hot reload did not trigger within 10 seconds"
            
            if callback_times:
                delay = callback_times[0] - update_time
                assert delay < 5.0, f"Hot reload delay {delay:.2f}s exceeds 5s threshold"
            
            await provider.close()
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class TestConfigPriority:
    def test_env_priority_over_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False) as f:
            f.write("PRIORITY_KEY=file_value\n")
            temp_path = f.name
        
        try:
            os.environ["PROME_PRIORITY_KEY"] = "env_value"
            
            provider = EnvProvider(env_file=temp_path, prefix="PROME_")
            result = provider.get("PRIORITY_KEY")
            
            assert result == "env_value", "Environment variable should have priority over file"
            
            del os.environ["PROME_PRIORITY_KEY"]
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
