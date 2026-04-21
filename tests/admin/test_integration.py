import asyncio
import base64
import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from fastapi import status

from prome.admin.app import app
from prome.admin.store import AdminStore
from prome.admin.models import ModelRoute, Provider
from prome.admin import vault


class TestKeyTestTimeout:
    @pytest.mark.asyncio
    async def test_key_test_timeout_returns_false(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            store = AdminStore(db=db_path)
            await store.init()
            await store.save_key(Provider.OPENAI, "invalid-key-for-timeout-test")
            result = await store.test_key(Provider.OPENAI)
            assert result is False
            rec = await store.get_key(Provider.OPENAI)
            assert rec is not None
            assert rec.status == "fail"


class TestFullIntegration:
    def test_full_workflow(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app, follow_redirects=False)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        resp = client.get("/admin/", headers=headers)
        assert resp.status_code == status.HTTP_200_OK

        route_data = {
            "module": "actor",
            "provider": "ollama",
            "model_name": "llama2",
            "temperature": 0.7,
            "max_tokens": 500,
            "enabled": True,
        }
        resp = client.post("/admin/routes", json=route_data, headers=headers)
        assert resp.status_code == status.HTTP_200_OK

        resp = client.get("/admin/routes/actor", headers=headers)
        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert data["model_name"] == "llama2"

        resp = client.get("/admin/roles", headers=headers)
        assert resp.status_code == status.HTTP_200_OK
        roles = resp.json()
        assert "roles" in roles

        resp = client.post(
            "/admin/keys/anthropic",
            data={"key": "sk-ant-test-key"},
            headers=headers,
        )
        assert resp.status_code == status.HTTP_303_SEE_OTHER

        resp = client.get("/admin/keys/anthropic", headers=headers)
        assert resp.status_code == status.HTTP_200_OK
        key_data = resp.json()
        assert key_data["provider"] == "anthropic"
        assert key_data["masked"] != "sk-ant-test-key"

        resp = client.delete("/admin/routes/actor", headers=headers)
        assert resp.status_code == status.HTTP_200_OK

        resp = client.get("/admin/routes/actor", headers=headers)
        assert resp.status_code == status.HTTP_404_NOT_FOUND


class TestEncryptionConsistency:
    def test_encryption_with_same_key(self, master_key: str) -> None:
        vault._KEY = None
        vault._FERNET = None
        plaintext = "my-secret-key-123"
        c1 = vault.enc(plaintext)
        c2 = vault.enc(plaintext)
        assert vault.dec(c1) == plaintext
        assert vault.dec(c2) == plaintext

    def test_mask_does_not_leak(self, master_key: str) -> None:
        key = "sk-super-secret-api-key-12345"
        masked = vault.mask(key)
        assert "super-secret" not in masked
        assert "api-key" not in masked
        assert masked.count("*") >= 10


class TestConcurrentAccess:
    @pytest.mark.asyncio
    async def test_concurrent_route_updates(self, master_key: str) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "concurrent.db")
            store = AdminStore(db=db_path)
            await store.init()

            async def update_route(module: str, model: str) -> None:
                route = ModelRoute(
                    module=module,
                    provider=Provider.OPENAI,
                    model_name=model,
                )
                await store.save_route(route)

            await asyncio.gather(
                update_route("archivist", "gpt-4"),
                update_route("planner", "gpt-3.5"),
                update_route("actor", "gpt-4-turbo"),
            )

            routes = await store.list_routes()
            assert len(routes) == 3
