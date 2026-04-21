import asyncio
import logging
import os
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from uuid import uuid4

logger = logging.getLogger(__name__)

MAX_MEMORY_GB = 4
MEMORY_CHECK_INTERVAL = 5


class YOLOTrainer:
    _instance: Optional["YOLOTrainer"] = None
    _lock = threading.Lock()

    def __new__(cls, bus: Any = None) -> "YOLOTrainer":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self, bus: Any = None) -> None:
        if self._initialized:
            if bus is not None:
                self.bus = bus
            return

        self.bus = bus
        self.executor = ThreadPoolExecutor(max_workers=1)
        self._current_task: Optional[str] = None
        self._stop_flag = threading.Event()
        self._initialized = True
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        logger.info("YOLOTrainer initialized")

    def close(self) -> None:
        if self.executor:
            self.executor.shutdown(wait=False)
            self.executor = None

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def set_bus(self, bus: Any) -> None:
        self.bus = bus

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    @property
    def is_training(self) -> bool:
        return self._current_task is not None

    @property
    def current_task_id(self) -> Optional[str]:
        return self._current_task

    async def start_train(
        self,
        dataset: str,
        epochs: int = 50,
        imgsz: int = 640,
        base: str = "yolov8n.pt",
    ) -> str:
        if self.is_training:
            raise RuntimeError("Training already in progress")

        task_id = uuid4().hex[:8]
        self._current_task = task_id
        self._stop_flag.clear()

        data_yaml = Path(f"data/yolo/datasets/{dataset}/dataset.yaml")
        if not data_yaml.exists():
            self._current_task = None
            raise FileNotFoundError(f"Dataset not found: {dataset}")

        if self._loop is None:
            try:
                self._loop = asyncio.get_running_loop()
            except RuntimeError:
                self._loop = asyncio.new_event_loop()

        logger.info(f"Starting training task {task_id} for dataset {dataset}")

        self.executor.submit(
            self._train_sync,
            task_id,
            dataset,
            epochs,
            imgsz,
            base,
        )

        return task_id

    def _train_sync(
        self,
        tid: str,
        dataset: str,
        epochs: int,
        imgsz: int,
        base: str,
    ) -> Optional[str]:
        try:
            from ultralytics import YOLO

            data_yaml = Path(f"data/yolo/datasets/{dataset}/dataset.yaml")
            output_dir = Path("data/yolo/runs") / tid
            output_dir.mkdir(parents=True, exist_ok=True)

            model = YOLO(base)

            trainer_ref = [None]
            self_ref = self

            def on_epoch_end(trainer: Any) -> None:
                if self_ref._stop_flag.is_set():
                    trainer._stop_training = True
                    return

                try:
                    import psutil
                    mem = psutil.virtual_memory()
                    if mem.used > MAX_MEMORY_GB * 1024 * 1024 * 1024:
                        logger.warning(f"Memory usage > {MAX_MEMORY_GB}GB, stopping training")
                        trainer._stop_training = True
                        return
                except ImportError:
                    pass

                pct = int((trainer.epoch + 1) / trainer.epochs * 100)
                metrics = getattr(trainer, "metrics", {}) or {}
                loss = float(metrics.get("train/box_loss", 0))

                if self_ref.bus and self_ref._loop:
                    try:
                        future = asyncio.run_coroutine_threadsafe(
                            self_ref.bus.publish(
                                "yolo.train.progress",
                                {
                                    "task_id": tid,
                                    "pct": pct,
                                    "loss": loss,
                                    "epoch": trainer.epoch + 1,
                                    "total_epochs": trainer.epochs,
                                },
                            ),
                            self_ref._loop,
                        )
                        future.result(timeout=5)
                    except Exception as e:
                        logger.error(f"Failed to publish progress: {e}")

            def on_train_start(trainer: Any) -> None:
                trainer_ref[0] = trainer
                if self_ref.bus and self_ref._loop:
                    try:
                        future = asyncio.run_coroutine_threadsafe(
                            self_ref.bus.publish(
                                "yolo.train.progress",
                                {
                                    "task_id": tid,
                                    "pct": 0,
                                    "status": "started",
                                },
                            ),
                            self_ref._loop,
                        )
                        future.result(timeout=5)
                    except Exception as e:
                        logger.error(f"Failed to publish start event: {e}")

            def on_train_end(trainer: Any) -> None:
                if self_ref.bus and self_ref._loop:
                    try:
                        best_path = Path("data/yolo/runs") / tid / "weights" / "best.pt"
                        future = asyncio.run_coroutine_threadsafe(
                            self_ref.bus.publish(
                                "yolo.train.progress",
                                {
                                    "task_id": tid,
                                    "pct": 100,
                                    "status": "completed",
                                    "best_model": str(best_path) if best_path.exists() else None,
                                },
                            ),
                            self_ref._loop,
                        )
                        future.result(timeout=5)
                    except Exception as e:
                        logger.error(f"Failed to publish end event: {e}")

            model.add_callback("on_train_epoch_end", on_epoch_end)
            model.add_callback("on_train_start", on_train_start)
            model.add_callback("on_train_end", on_train_end)

            model.train(
                data=str(data_yaml),
                epochs=epochs,
                imgsz=imgsz,
                project="data/yolo/runs",
                name=tid,
                exist_ok=True,
                verbose=False,
            )

            best_path = Path("data/yolo/runs") / tid / "weights" / "best.pt"
            if best_path.exists():
                logger.info(f"Training completed: {best_path}")
                return str(best_path)
            return None

        except Exception as e:
            logger.error(f"Training failed: {e}")
            if self.bus and self._loop:
                try:
                    future = asyncio.run_coroutine_threadsafe(
                        self.bus.publish(
                            "yolo.train.progress",
                            {
                                "task_id": tid,
                                "pct": -1,
                                "status": "error",
                                "error": str(e),
                            },
                        ),
                        self._loop,
                    )
                    future.result(timeout=5)
                except Exception:
                    logger.warning("训练进度通知失败", exc_info=True)
            return None
        finally:
            self._current_task = None
            self._stop_flag.clear()

    def stop_train(self) -> bool:
        if not self.is_training:
            return False

        logger.info(f"Stopping training task {self._current_task}")
        self._stop_flag.set()
        return True

    def get_model_path(self, task_id: str) -> Optional[Path]:
        best_path = Path(f"data/yolo/runs/{task_id}/weights/best.pt")
        if best_path.exists():
            return best_path
        return None

    def list_runs(self) -> list:
        runs_dir = Path("data/yolo/runs")
        if not runs_dir.exists():
            return []

        runs = []
        for run_dir in runs_dir.iterdir():
            if run_dir.is_dir():
                best_path = run_dir / "weights" / "best.pt"
                runs.append({
                    "task_id": run_dir.name,
                    "has_model": best_path.exists(),
                    "model_path": str(best_path) if best_path.exists() else None,
                })
        return runs

    def delete_run(self, task_id: str) -> bool:
        run_dir = Path(f"data/yolo/runs/{task_id}")
        if not run_dir.exists():
            return False

        if task_id == self._current_task:
            return False

        shutil.rmtree(run_dir)
        return True


trainer = YOLOTrainer()


def get_trainer() -> YOLOTrainer:
    return trainer


def init_trainer(bus: Any) -> YOLOTrainer:
    t = get_trainer()
    t.set_bus(bus)
    try:
        t.set_loop(asyncio.get_running_loop())
    except RuntimeError:
        pass
    return t
