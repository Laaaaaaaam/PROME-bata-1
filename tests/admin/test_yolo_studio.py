import asyncio
import base64
import json
import os
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from prome.admin.app import app
from prome.admin.yolo_trainer import YOLOTrainer, get_trainer


@pytest.fixture
def setup_trainer():
    YOLOTrainer._instance = None
    trainer = get_trainer()
    trainer._current_task = None
    trainer._stop_flag.clear()
    yield trainer
    trainer._current_task = None
    YOLOTrainer._instance = None


class TestTrainEndpoints:
    def test_train_no_dataset(self, master_key: str, admin_pass: str, setup_trainer):
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        setup_trainer._current_task = None

        resp = client.post(
            "/admin/yolo/train",
            data={"dataset": "nonexistent_ds"},
            headers=headers,
        )
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_train_empty_dataset(self, master_key: str, admin_pass: str, setup_trainer):
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        setup_trainer._current_task = None

        ds_name = f"empty_ds_{uuid.uuid4().hex[:8]}"
        client.post(
            "/admin/yolo/dataset",
            data={"name": ds_name, "classes": "a,b,c"},
            headers=headers,
        )

        resp = client.post(
            "/admin/yolo/train",
            data={"dataset": ds_name, "epochs": 3},
            headers=headers,
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST

        setup_trainer._current_task = None

    def test_train_stream_no_token(self, master_key: str, admin_pass: str):
        client = TestClient(app)
        resp = client.get("/admin/yolo/train/stream?task_id=test123")
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    def test_train_stream_invalid_token(self, master_key: str, admin_pass: str):
        client = TestClient(app)
        resp = client.get("/admin/yolo/train/stream?task_id=test123&token=invalid_token")
        assert resp.status_code == status.HTTP_403_FORBIDDEN

    def test_train_status_training(self, master_key: str, admin_pass: str, setup_trainer):
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        trainer = get_trainer()
        trainer._current_task = "test_task_123"

        resp = client.get("/admin/yolo/train/status", headers=headers)
        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert data["is_training"] is True

        trainer._current_task = None

    def test_stop_training(self, master_key: str, admin_pass: str, setup_trainer):
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        trainer = get_trainer()
        trainer._current_task = "task_to_stop"

        resp = client.post("/admin/yolo/train/stop", headers=headers)
        assert resp.status_code == status.HTTP_200_OK
        data = resp.json()
        assert data["ok"] is True

        trainer._current_task = None


class TestRunsEndpoints:
    def test_list_runs(self, master_key: str, admin_pass: str, setup_trainer):
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        setup_trainer._current_task = None

        resp = client.get("/admin/yolo/runs", headers=headers)
        assert resp.status_code == status.HTTP_200_OK
        assert isinstance(resp.json(), list)

    def test_get_run_not_found(self, master_key: str, admin_pass: str, setup_trainer):
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        setup_trainer._current_task = None

        resp = client.get("/admin/yolo/runs/nonexistent_run", headers=headers)
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_run_not_found(self, master_key: str, admin_pass: str, setup_trainer):
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        setup_trainer._current_task = None

        resp = client.delete("/admin/yolo/runs/nonexistent_run", headers=headers)
        assert resp.status_code == status.HTTP_404_NOT_FOUND

    def test_download_model_not_found(self, master_key: str, admin_pass: str, setup_trainer):
        client = TestClient(app)
        creds = base64.b64encode(f"admin:{admin_pass}".encode()).decode()
        headers = {"Authorization": f"Basic {creds}"}

        setup_trainer._current_task = None

        resp = client.get("/admin/yolo/runs/nonexistent_run/model", headers=headers)
        assert resp.status_code == status.HTTP_404_NOT_FOUND
