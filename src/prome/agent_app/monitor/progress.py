"""
进度监控器

监控任务执行进度
"""

import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
from uuid import UUID
import logging
import threading

from ..core.types import ProgressInfo, TaskStatus

logger = logging.getLogger(__name__)


class ProgressMonitor:
    """进度监控器"""
    
    def __init__(self, update_interval: float = 0.5):
        self.update_interval = update_interval
        self._progress: Dict[str, ProgressInfo] = {}
        self._callbacks: List[Callable] = []
        self._lock = threading.RLock()
        self._running = False
        self._monitor_thread: Optional[threading.Thread] = None
    
    def register_callback(self, callback: Callable) -> None:
        with self._lock:
            self._callbacks.append(callback)
    
    def unregister_callback(self, callback: Callable) -> None:
        with self._lock:
            if callback in self._callbacks:
                self._callbacks.remove(callback)
    
    def _notify_callbacks(self, task_id: str, progress: ProgressInfo) -> None:
        with self._lock:
            callbacks = list(self._callbacks)
        for callback in callbacks:
            try:
                callback(task_id, progress)
            except Exception as e:
                logger.warning(f"进度回调失败: {e}")
    
    def update_progress(
        self,
        task_id: UUID,
        current: int,
        total: int,
        stage: str = "",
        message: str = "",
    ) -> ProgressInfo:
        progress = ProgressInfo(
            current=current,
            total=total,
            percent=(current / total * 100) if total > 0 else 0.0,
            stage=stage,
            message=message,
        )
        
        with self._lock:
            self._progress[str(task_id)] = progress
        
        self._notify_callbacks(str(task_id), progress)
        
        return progress
    
    def get_progress(self, task_id: UUID) -> Optional[ProgressInfo]:
        with self._lock:
            return self._progress.get(str(task_id))
    
    def get_all_progress(self) -> Dict[str, ProgressInfo]:
        with self._lock:
            return dict(self._progress)
    
    def start_monitoring(self) -> None:
        if self._running:
            return
        
        self._running = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
    
    def stop_monitoring(self) -> None:
        self._running = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=2.0)
            self._monitor_thread = None
    
    def _monitor_loop(self) -> None:
        while self._running:
            with self._lock:
                for task_id, progress in self._progress.items():
                    self._notify_callbacks(task_id, progress)
            
            time.sleep(self.update_interval)
    
    def calculate_eta(
        self,
        task_id: UUID,
        elapsed_time: float,
    ) -> Optional[float]:
        progress = self.get_progress(task_id)
        
        if progress is None or progress.percent <= 0:
            return None
        
        remaining_percent = 100.0 - progress.percent
        rate = progress.percent / elapsed_time
        
        if rate <= 0:
            return None
        
        eta = remaining_percent / rate
        progress.eta_seconds = eta
        
        return eta
    
    def format_progress(self, progress: ProgressInfo) -> str:
        bar_length = 20
        filled = int(bar_length * progress.percent / 100)
        bar = '█' * filled + '░' * (bar_length - filled)
        
        eta_str = ""
        if progress.eta_seconds > 0:
            eta_str = f" ETA: {progress.eta_seconds:.0f}s"
        
        return f"[{bar}] {progress.percent:.1f}% ({progress.current}/{progress.total}){eta_str}"
    
    def clear_progress(self, task_id: UUID) -> None:
        with self._lock:
            if str(task_id) in self._progress:
                del self._progress[str(task_id)]
    
    def clear_all(self) -> None:
        with self._lock:
            self._progress.clear()


class ProgressStage:
    """进度阶段定义"""
    
    def __init__(
        self,
        name: str,
        weight: float = 1.0,
        description: str = "",
    ):
        self.name = name
        self.weight = weight
        self.description = description


class StagedProgressMonitor(ProgressMonitor):
    """分阶段进度监控器"""
    
    def __init__(
        self,
        stages: List[ProgressStage],
        update_interval: float = 0.5,
    ):
        super().__init__(update_interval)
        self.stages = stages
        self._stage_progress: Dict[str, float] = {}
        self._current_stage_idx = 0
        
        total_weight = sum(s.weight for s in stages)
        self._stage_weights = [s.weight / total_weight for s in stages]
    
    def set_stage(self, stage_name: str) -> None:
        for i, stage in enumerate(self.stages):
            if stage.name == stage_name:
                self._current_stage_idx = i
                break
    
    def update_stage_progress(
        self,
        task_id: UUID,
        stage_progress: float,
        message: str = "",
    ) -> ProgressInfo:
        stage = self.stages[self._current_stage_idx]
        self._stage_progress[stage.name] = stage_progress
        
        base_percent = sum(
            self._stage_weights[i] * 100
            for i in range(self._current_stage_idx)
        )
        
        current_stage_percent = stage_progress * self._stage_weights[self._current_stage_idx] * 100
        
        total_percent = base_percent + current_stage_percent
        
        return self.update_progress(
            task_id,
            current=int(total_percent),
            total=100,
            stage=stage.name,
            message=message,
        )
    
    def complete_stage(self, task_id: UUID) -> ProgressInfo:
        stage = self.stages[self._current_stage_idx]
        self._stage_progress[stage.name] = 100.0
        
        if self._current_stage_idx < len(self.stages) - 1:
            self._current_stage_idx += 1
        
        return self.update_stage_progress(task_id, 100.0, f"完成阶段: {stage.name}")
