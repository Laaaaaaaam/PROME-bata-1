import pytest
import os
import tempfile
from unittest.mock import MagicMock

from prome.core.unified_config import UnifiedConfig, get_unified_config, reset_unified_config


class TestUnifiedConfig:
    def setup_method(self):
        reset_unified_config()

    def test_singleton(self):
        config1 = UnifiedConfig()
        config2 = UnifiedConfig()
        assert config1 is config2

    def test_reset(self):
        config1 = UnifiedConfig()
        reset_unified_config()
        config2 = UnifiedConfig()
        assert config1 is not config2

    def test_get_default(self):
        config = UnifiedConfig()
        result = config.get("nonexistent", "default_value")
        assert result == "default_value"

    def test_set_and_get(self):
        config = UnifiedConfig()
        config.set("test_key", "test_value")
        assert config.get("test_key") == "test_value"

    def test_get_from_settings(self):
        mock_settings = MagicMock()
        mock_settings.llm_model = "test-model"
        config = UnifiedConfig(settings=mock_settings)
        assert config.get("llm_model") == "test-model"

    def test_get_from_agent_config(self):
        mock_agent_config = MagicMock()
        mock_agent_config.llm.model = "agent-model"
        config = UnifiedConfig(agent_config=mock_agent_config)
        assert config.get("llm.model") == "agent-model"

    def test_get_from_env(self):
        os.environ["TEST_PROME_KEY"] = "env_value"
        try:
            config = UnifiedConfig()
            assert config.get("TEST_PROME_KEY") == "env_value"
        finally:
            del os.environ["TEST_PROME_KEY"]

    def test_cache(self):
        config = UnifiedConfig()
        config.set("cached_key", "cached_value")
        assert config.get("cached_key") == "cached_value"
        config.clear_cache()
        assert config.get("cached_key", "gone") == "gone"

    def test_watch(self):
        config = UnifiedConfig()
        changes = []
        config.watch("test_key", lambda k, old, new: changes.append((k, old, new)))
        config.set("test_key", "value1")
        assert len(changes) == 1
        assert changes[0] == ("test_key", None, "value1")

    def test_watch_no_change(self):
        config = UnifiedConfig()
        changes = []
        config.watch("test_key", lambda k, old, new: changes.append((k, old, new)))
        config.set("test_key", "value1")
        config.set("test_key", "value1")
        assert len(changes) == 1

    def test_unwatch(self):
        config = UnifiedConfig()
        changes = []
        callback = lambda k, old, new: changes.append((k, old, new))
        config.watch("test_key", callback)
        config.set("test_key", "value1")
        config.unwatch("test_key", callback)
        config.set("test_key", "value2")
        assert len(changes) == 1

    def test_to_dict(self):
        config = UnifiedConfig()
        config.set("key1", "value1")
        d = config.to_dict()
        assert "cache" in d
        assert d["cache"]["key1"] == "value1"

    def test_save_and_load(self):
        config = UnifiedConfig()
        config.set("persist_key", "persist_value")

        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
            path = f.name

        try:
            assert config.save(path) is True
            reset_unified_config()
            config2 = UnifiedConfig()
            assert config2.load(path) is True
            assert config2.get("persist_key") == "persist_value"
        finally:
            os.unlink(path)

    def test_get_unified_config(self):
        reset_unified_config()
        config = get_unified_config()
        assert isinstance(config, UnifiedConfig)

    def test_reset_unified_config(self):
        config1 = get_unified_config()
        reset_unified_config()
        config2 = get_unified_config()
        assert config1 is not config2
