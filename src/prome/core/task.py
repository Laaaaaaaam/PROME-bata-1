"""
Task data model for goal-driven agent mode
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from enum import Enum


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass
class Task:
    goal: str
    task_id: str = field(default_factory=lambda: f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    max_steps: int = 50
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    steps_executed: int = 0
    execution_log: List[Dict[str, Any]] = field(default_factory=list)
    reflection: Optional[str] = None

    def start(self) -> None:
        self.status = TaskStatus.RUNNING
        self.started_at = datetime.now()

    def finish(self, status: TaskStatus) -> None:
        self.status = status
        self.finished_at = datetime.now()

    def add_step_log(self, log: Dict[str, Any]) -> None:
        self.steps_executed += 1
        self.execution_log.append(log)

    def elapsed_seconds(self) -> float:
        if self.started_at:
            end = self.finished_at or datetime.now()
            return (end - self.started_at).total_seconds()
        return 0.0

    def summary(self) -> str:
        lines = [
            f"Task: {self.task_id}",
            f"Goal: {self.goal}",
            f"Status: {self.status.value}",
            f"Steps: {self.steps_executed}",
            f"Duration: {self.elapsed_seconds():.1f}s",
        ]
        if self.reflection:
            lines.append(f"Reflection: {self.reflection}")
        return "\n".join(lines)
