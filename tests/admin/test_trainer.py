import asyncio
import base64
import os
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from prome.admin.yolo_trainer import YOLOTrainer, get_trainer


class MockEventBus:
    def __init__(self):
        self.events = []
        self._subscribers = {}

    async def publish(self, topic: str, data: dict):
        self.events.append({"topic": topic, "data": data})
        if topic in self._subscribers:
            for handler in self._subscribers[topic]:
                await handler(data)

    async def subscribe(self, topic: str, handler):
        if topic not in self._subscribers:
            self._subscribers[topic] = []
        self._subscribers[topic].append(handler)

    def unsubscribe(self, topic: str, handler):
        if topic in self._subscribers:
            self._subscribers[topic].remove(handler)


@pytest.fixture
def mock_bus():
    return MockEventBus()


@pytest.fixture
def fresh_trainer(mock_bus):
    YOLOTrainer._instance = None
    trainer = YOLOTrainer(bus=mock_bus)
    trainer._current_task = None
    trainer._stop_flag.clear()
    yield trainer
    trainer._current_task = None
    YOLOTrainer._instance = None


class TestYOLOTrainer:
    def test_trainer_singleton(self, mock_bus):
        YOLOTrainer._instance = None
        t1 = YOLOTrainer(bus=mock_bus)
        t2 = YOLOTrainer(bus=mock_bus)
        assert t1 is t2
        t1._current_task = None
        YOLOTrainer._instance = None

    def test_is_training_false_initially(self, fresh_trainer):
        assert fresh_trainer.is_training is False
        assert fresh_trainer.current_task_id is None

    def test_start_train_dataset_not_found(self, fresh_trainer):
        fresh_trainer._current_task = None

        with pytest.raises(FileNotFoundError, match="Dataset not found"):
            asyncio.run(fresh_trainer.start_train("nonexistent"))

    @pytest.mark.asyncio
    async def test_start_train_creates_task(self, fresh_trainer):
        dataset_dir = Path("data/yolo/datasets/test_start_task")
        dataset_dir.mkdir(parents=True, exist_ok=True)
        (dataset_dir / "images").mkdir(exist_ok=True)
        (dataset_dir / "labels").mkdir(exist_ok=True)
        (dataset_dir / "dataset.yaml").write_text("path: test\nnc: 1\nnames: ['a']")

        fresh_trainer._loop = asyncio.get_running_loop()
        fresh_trainer._current_task = None

        with patch.object(fresh_trainer, '_train_sync'):
            task_id = await fresh_trainer.start_train("test_start_task", epochs=3)

        assert task_id is not None
        assert len(task_id) == 8
        assert fresh_trainer.is_training is True

        fresh_trainer._current_task = None

    @pytest.mark.asyncio
    async def test_concurrent_train_blocked(self, fresh_trainer):
        dataset_dir = Path("data/yolo/datasets/test_concurrent")
        dataset_dir.mkdir(parents=True, exist_ok=True)
        (dataset_dir / "images").mkdir(exist_ok=True)
        (dataset_dir / "labels").mkdir(exist_ok=True)
        (dataset_dir / "dataset.yaml").write_text("path: test\nnc: 1\nnames: ['a']")

        fresh_trainer._loop = asyncio.get_running_loop()
        fresh_trainer._current_task = None

        with patch.object(fresh_trainer, '_train_sync'):
            await fresh_trainer.start_train("test_concurrent", epochs=3)

            with pytest.raises(RuntimeError, match="Training already in progress"):
                await fresh_trainer.start_train("test_concurrent", epochs=3)

        fresh_trainer._current_task = None

    def test_stop_train(self, fresh_trainer):
        fresh_trainer._current_task = "test_task"
        result = fresh_trainer.stop_train()
        assert result is True
        assert fresh_trainer._stop_flag.is_set()
        fresh_trainer._current_task = None

    def test_stop_train_no_training(self, fresh_trainer):
        fresh_trainer._current_task = None
        result = fresh_trainer.stop_train()
        assert result is False

    def test_get_model_path_exists(self, fresh_trainer):
        model_dir = Path("data/yolo/runs/test_model_path/weights")
        model_dir.mkdir(parents=True, exist_ok=True)
        (model_dir / "best.pt").write_bytes(b"mock model")

        fresh_trainer._current_task = None
        path = fresh_trainer.get_model_path("test_model_path")
        assert path is not None
        assert path.name == "best.pt"

    def test_get_model_path_not_exists(self, fresh_trainer):
        fresh_trainer._current_task = None
        path = fresh_trainer.get_model_path("nonexistent")
        assert path is None

    def test_list_runs(self, fresh_trainer):
        runs_dir = Path("data/yolo/runs")
        run1 = runs_dir / "list_run1" / "weights"
        run1.mkdir(parents=True, exist_ok=True)
        (run1 / "best.pt").write_bytes(b"model1")

        run2 = runs_dir / "list_run2"
        run2.mkdir(parents=True, exist_ok=True)

        fresh_trainer._current_task = None
        runs = fresh_trainer.list_runs()

        names = [r["task_id"] for r in runs]
        assert "list_run1" in names
        assert "list_run2" in names

    def test_delete_run(self, fresh_trainer):
        run_dir = Path("data/yolo/runs/to_delete_run")
        run_dir.mkdir(parents=True, exist_ok=True)

        fresh_trainer._current_task = None
        result = fresh_trainer.delete_run("to_delete_run")
        assert result is True
        assert not run_dir.exists()

    def test_delete_run_current_training(self, fresh_trainer):
        run_dir = Path("data/yolo/runs/current_training_task")
        run_dir.mkdir(parents=True, exist_ok=True)

        fresh_trainer._current_task = "current_training_task"
        result = fresh_trainer.delete_run("current_training_task")
        assert result is False
        assert run_dir.exists()

        fresh_trainer._current_task = None


class TestGetTrainer:
    def test_get_trainer_returns_singleton(self, mock_bus):
        YOLOTrainer._instance = None
        t1 = get_trainer()
        t1.set_bus(mock_bus)
        t2 = get_trainer()
        assert t1 is t2
        t1._current_task = None
        YOLOTrainer._instance = None
