import os
import sqlite3

import pytest
import pytest_asyncio

from prome.admin.models import ModelRoute, Provider
from prome.admin.store import AdminStore


class TestWALEnabled:
    @pytest.mark.asyncio
    async def test_wal_enabled(self, store: AdminStore) -> None:
        conn = sqlite3.connect(store.db)
        cursor = conn.execute("PRAGMA journal_mode")
        mode = cursor.fetchone()[0]
        conn.close()
        assert mode.lower() == "wal"


class TestRouteCRUD:
    @pytest.mark.asyncio
    async def test_save_and_get_route(self, store: AdminStore) -> None:
        route = ModelRoute(
            module="archivist",
            provider=Provider.OPENAI,
            model_name="gpt-4",
            temperature=0.5,
            max_tokens=2000,
        )
        await store.save_route(route)
        retrieved = await store.get_route("archivist")
        assert retrieved is not None
        assert retrieved.module == "archivist"
        assert retrieved.provider == Provider.OPENAI
        assert retrieved.model_name == "gpt-4"
        assert retrieved.temperature == 0.5
        assert retrieved.max_tokens == 2000

    @pytest.mark.asyncio
    async def test_list_routes(self, store: AdminStore) -> None:
        route1 = ModelRoute(module="archivist", provider=Provider.OPENAI, model_name="gpt-4")
        route2 = ModelRoute(module="planner", provider=Provider.ANTHROPIC, model_name="claude-3")
        await store.save_route(route1)
        await store.save_route(route2)
        routes = await store.list_routes()
        assert len(routes) == 2
        modules = {r.module for r in routes}
        assert "archivist" in modules
        assert "planner" in modules

    @pytest.mark.asyncio
    async def test_delete_route(self, store: AdminStore) -> None:
        route = ModelRoute(module="actor", provider=Provider.OLLAMA, model_name="llama2")
        await store.save_route(route)
        await store.delete_route("actor")
        retrieved = await store.get_route("actor")
        assert retrieved is None


class TestKeyCRUD:
    @pytest.mark.asyncio
    async def test_save_and_get_key(self, store: AdminStore) -> None:
        await store.save_key(Provider.OPENAI, "sk-test-key-12345")
        rec = await store.get_key(Provider.OPENAI)
        assert rec is not None
        assert rec.provider == Provider.OPENAI
        assert rec.masked.startswith("sk-t")
        assert rec.status == "unknown"

    @pytest.mark.asyncio
    async def test_list_keys(self, store: AdminStore) -> None:
        await store.save_key(Provider.OPENAI, "sk-openai-key")
        await store.save_key(Provider.ANTHROPIC, "sk-ant-key")
        keys = await store.list_keys()
        assert len(keys) == 2
        providers = {k.provider for k in keys}
        assert Provider.OPENAI in providers
        assert Provider.ANTHROPIC in providers

    @pytest.mark.asyncio
    async def test_delete_key(self, store: AdminStore) -> None:
        await store.save_key(Provider.OPENAI, "sk-test")
        await store.delete_key(Provider.OPENAI)
        rec = await store.get_key(Provider.OPENAI)
        assert rec is None

    @pytest.mark.asyncio
    async def test_update_key_status(self, store: AdminStore) -> None:
        await store.save_key(Provider.OPENAI, "sk-test")
        await store.update_key_status(Provider.OPENAI, "ok")
        rec = await store.get_key(Provider.OPENAI)
        assert rec is not None
        assert rec.status == "ok"
        assert rec.last_test is not None
