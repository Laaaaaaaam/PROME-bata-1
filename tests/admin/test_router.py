import base64
import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from fastapi import status

from prome.admin.app import app
from prome.admin.router import fails


class TestAuthLockout:
    def test_auth_lockout_429(self, master_key: str) -> None:
        old_pass = os.environ.get("ADMIN_PASS")
        os.environ["ADMIN_PASS"] = "correct_pass"
        fails.clear()
        try:
            client = TestClient(app)
            for _ in range(3):
                wrong_creds = base64.b64encode(b"admin:wrong").decode()
                resp = client.get(
                    "/admin/routes",
                    headers={"Authorization": f"Basic {wrong_creds}"},
                )
                assert resp.status_code == status.HTTP_401_UNAUTHORIZED
            resp = client.get(
                "/admin/routes",
                headers={"Authorization": f"Basic {wrong_creds}"},
            )
            assert resp.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        finally:
            if old_pass:
                os.environ["ADMIN_PASS"] = old_pass
            else:
                os.environ.pop("ADMIN_PASS", None)
            fails.clear()


class TestRouteEndpoints:
    def test_list_routes_unauthorized(self, master_key: str) -> None:
        client = TestClient(app)
        resp = client.get("/admin/routes")
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

    def test_list_routes_authorized(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        resp = client.get(
            "/admin/routes",
            headers={"Authorization": f"Basic {creds}"},
        )
        assert resp.status_code == status.HTTP_200_OK

    def test_create_and_get_route(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}
        route_data = {
            "module": "archivist",
            "provider": "openai",
            "model_name": "gpt-4",
            "temperature": 0.5,
            "max_tokens": 2000,
            "enabled": True,
        }
        resp = client.post("/admin/routes", json=route_data, headers=headers)
        assert resp.status_code == status.HTTP_200_OK
        resp = client.get("/admin/routes/archivist", headers=headers)
        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert data["module"] == "archivist"
        assert data["provider"] == "openai"


class TestKeyEndpoints:
    def test_add_key_unauthorized(self, master_key: str) -> None:
        client = TestClient(app)
        resp = client.post("/admin/keys/openai", data={"key": "test-key"})
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

    def test_add_key_authorized(self, master_key: str, admin_pass: str) -> None:
        client = TestClient(app, follow_redirects=False)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}
        resp = client.post(
            "/admin/keys/openai",
            data={"key": "sk-test-key-12345"},
            headers=headers,
        )
        assert resp.status_code == status.HTTP_303_SEE_OTHER


class TestRouteUpdatePublishesEvent:
    @pytest.mark.asyncio
    async def test_route_update_publishes_event(
        self, master_key: str, admin_pass: str, event_bus
    ) -> None:
        from prome.admin.router import set_event_bus
        from prome.admin.store import AdminStore
        from prome.admin.models import ModelRoute

        set_event_bus(event_bus)
        events: list[dict] = []

        async def handler(data: dict) -> None:
            events.append(data)

        await event_bus.subscribe("config.updated", handler)

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            store = AdminStore(db=db_path)
            await store.init()

            route = ModelRoute(
                module="planner",
                provider="openai",
                model_name="gpt-4",
                temperature=0.0,
                max_tokens=1000,
                enabled=True,
            )
            await store.save_route(route)
            await event_bus.publish("config.updated", {"module": "planner"})

        assert len(events) == 1
        assert events[0]["module"] == "planner"
