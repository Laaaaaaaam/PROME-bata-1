"""
核心类型定义

定义应用程序中使用的所有核心数据类型
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
from uuid import UUID, uuid4
import json


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepStatus(Enum):
    """步骤状态"""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


class ControlCommand(Enum):
    """控制命令"""
    START = "start"
    PAUSE = "pause"
    RESUME = "resume"
    STOP = "stop"
    CANCEL = "cancel"


class TaskPriority(Enum):
    """任务优先级"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class TaskDescription:
    """任务描述"""
    task_id: UUID = field(default_factory=uuid4)
    goal: str = ""
    description: str = ""
    context: Dict[str, Any] = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.MEDIUM
    template_id: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": str(self.task_id),
            "goal": self.goal,
            "description": self.description,
            "context": self.context,
            "priority": self.priority.name,
            "template_id": self.template_id,
            "parameters": self.parameters,
            "created_at": self.created_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaskDescription":
        return cls(
            task_id=UUID(data["task_id"]) if "task_id" in data else uuid4(),
            goal=data.get("goal", ""),
            description=data.get("description", ""),
            context=data.get("context", {}),
            priority=TaskPriority[data.get("priority", "MEDIUM")],
            template_id=data.get("template_id"),
            parameters=data.get("parameters", {}),
            created_at=datetime.fromisoformat(data["created_at"]) if "created_at" in data else datetime.utcnow(),
        )


@dataclass
class OperationStep:
    """操作步骤"""
    step_id: int
    action_type: str
    target: str
    operation: str
    params: Dict[str, Any] = field(default_factory=dict)
    expected_result: str = ""
    error_handling: str = ""
    status: StepStatus = StepStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    screenshot_path: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "action_type": self.action_type,
            "target": self.target,
            "operation": self.operation,
            "params": self.params,
            "expected_result": self.expected_result,
            "error_handling": self.error_handling,
            "status": self.status.value,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error_message": self.error_message,
            "screenshot_path": self.screenshot_path,
        }


@dataclass
class OperationPlan:
    """操作方案"""
    plan_id: UUID = field(default_factory=uuid4)
    task_id: UUID = field(default_factory=uuid4)
    steps: List[OperationStep] = field(default_factory=list)
    overall_goal: str = ""
    estimated_duration: float = 0.0
    risk_assessment: str = ""
    fallback_strategy: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": str(self.plan_id),
            "task_id": str(self.task_id),
            "steps": [step.to_dict() for step in self.steps],
            "overall_goal": self.overall_goal,
            "estimated_duration": self.estimated_duration,
            "risk_assessment": self.risk_assessment,
            "fallback_strategy": self.fallback_strategy,
            "created_at": self.created_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OperationPlan":
        steps = []
        for step_data in data.get("steps", []):
            step = OperationStep(
                step_id=step_data["step_id"],
                action_type=step_data["action_type"],
                target=step_data["target"],
                operation=step_data["operation"],
                params=step_data.get("params", {}),
                expected_result=step_data.get("expected_result", ""),
                error_handling=step_data.get("error_handling", ""),
                status=StepStatus(step_data.get("status", "pending")),
            )
            steps.append(step)
        
        return cls(
            plan_id=UUID(data["plan_id"]) if "plan_id" in data else uuid4(),
            task_id=UUID(data["task_id"]) if "task_id" in data else uuid4(),
            steps=steps,
            overall_goal=data.get("overall_goal", ""),
            estimated_duration=data.get("estimated_duration", 0.0),
            risk_assessment=data.get("risk_assessment", ""),
            fallback_strategy=data.get("fallback_strategy", ""),
            created_at=datetime.fromisoformat(data["created_at"]) if "created_at" in data else datetime.utcnow(),
        )


@dataclass
class UIElement:
    """UI元素信息"""
    element_type: str
    text: str
    bounds: Dict[str, int]
    attributes: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "element_type": self.element_type,
            "text": self.text,
            "bounds": self.bounds,
            "attributes": self.attributes,
            "confidence": self.confidence,
        }


@dataclass
class ScreenInfo:
    """屏幕信息报告"""
    screen_id: UUID = field(default_factory=uuid4)
    capture_time: datetime = field(default_factory=datetime.utcnow)
    image_path: Optional[str] = None
    image_base64: Optional[str] = None
    resolution: tuple = (1920, 1080)
    active_window: str = ""
    ui_elements: List[UIElement] = field(default_factory=list)
    text_content: List[str] = field(default_factory=list)
    detected_objects: List[Dict[str, Any]] = field(default_factory=list)
    summary: str = ""
    processing_time_ms: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "screen_id": str(self.screen_id),
            "capture_time": self.capture_time.isoformat(),
            "image_path": self.image_path,
            "resolution": list(self.resolution),
            "active_window": self.active_window,
            "ui_elements": [elem.to_dict() for elem in self.ui_elements],
            "text_content": self.text_content,
            "detected_objects": self.detected_objects,
            "summary": self.summary,
            "processing_time_ms": self.processing_time_ms,
        }


@dataclass
class ExecutionState:
    """执行状态"""
    task_id: UUID
    status: TaskStatus = TaskStatus.PENDING
    current_step: int = 0
    total_steps: int = 0
    progress_percent: float = 0.0
    started_at: Optional[datetime] = None
    updated_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    error_count: int = 0
    last_error: Optional[str] = None
    checkpoint_data: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": str(self.task_id),
            "status": self.status.value,
            "current_step": self.current_step,
            "total_steps": self.total_steps,
            "progress_percent": self.progress_percent,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "updated_at": self.updated_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error_count": self.error_count,
            "last_error": self.last_error,
            "checkpoint_data": self.checkpoint_data,
        }


@dataclass
class ExecutionResult:
    """执行结果"""
    task_id: UUID
    success: bool
    final_state: ExecutionState
    operation_plan: Optional[OperationPlan] = None
    screen_snapshots: List[ScreenInfo] = field(default_factory=list)
    execution_log: List[Dict[str, Any]] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)
    summary: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": str(self.task_id),
            "success": self.success,
            "final_state": self.final_state.to_dict(),
            "operation_plan": self.operation_plan.to_dict() if self.operation_plan else None,
            "screen_snapshots": [snap.to_dict() for snap in self.screen_snapshots],
            "execution_log": self.execution_log,
            "metrics": self.metrics,
            "summary": self.summary,
        }


@dataclass
class TaskTemplate:
    """任务模板"""
    template_id: str
    name: str
    description: str
    category: str
    goal_template: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    default_context: Dict[str, Any] = field(default_factory=dict)
    example_usage: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "template_id": self.template_id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "goal_template": self.goal_template,
            "parameters": self.parameters,
            "default_context": self.default_context,
            "example_usage": self.example_usage,
        }
    
    def create_task(self, **kwargs) -> TaskDescription:
        goal = self.goal_template
        for key, value in kwargs.items():
            goal = goal.replace(f"{{{key}}}", str(value))
        
        context = self.default_context.copy()
        context.update(kwargs)
        
        return TaskDescription(
            goal=goal,
            description=self.description,
            context=context,
            template_id=self.template_id,
            parameters=kwargs,
        )


@dataclass
class LogEntry:
    """日志条目"""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    level: str = "INFO"
    source: str = ""
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level,
            "source": self.source,
            "message": self.message,
            "details": self.details,
        }


@dataclass
class ProgressInfo:
    """进度信息"""
    current: int = 0
    total: int = 0
    percent: float = 0.0
    stage: str = ""
    message: str = ""
    eta_seconds: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "current": self.current,
            "total": self.total,
            "percent": self.percent,
            "stage": self.stage,
            "message": self.message,
            "eta_seconds": self.eta_seconds,
        }
