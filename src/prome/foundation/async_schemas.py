"""
异步任务调度系统核心数据模型
定义任务、优先级、状态和依赖关系等核心数据结构
"""
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional, Callable, Awaitable
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum
import asyncio


class TaskPriority(Enum):
    """任务优先级枚举"""
    CRITICAL = 0
    HIGH = 1
    MEDIUM = 2
    LOW = 3
    BACKGROUND = 4


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"
    WAITING_DEPENDENCIES = "waiting_dependencies"


class TaskType(Enum):
    """任务类型枚举"""
    COMPUTE = "compute"
    IO_BOUND = "io_bound"
    LLM_CALL = "llm_call"
    MEMORY_OPERATION = "memory_operation"
    SKILL_EXECUTION = "skill_execution"
    BATCH_PROCESSING = "batch_processing"


class RetryPolicy(BaseModel):
    """重试策略配置"""
    max_retries: int = Field(default=3, ge=0, le=10, description="最大重试次数")
    retry_delay: float = Field(default=1.0, ge=0.1, le=60.0, description="重试延迟（秒）")
    exponential_backoff: bool = Field(default=True, description="是否使用指数退避")
    max_delay: float = Field(default=60.0, ge=1.0, le=300.0, description="最大延迟时间")
    retry_exceptions: List[str] = Field(
        default_factory=lambda: ["TimeoutError", "ConnectionError"],
        description="触发重试的异常类型列表"
    )


class TaskDependency(BaseModel):
    """任务依赖关系"""
    dependency_id: UUID = Field(default_factory=uuid4)
    depends_on_task_id: UUID = Field(..., description="依赖的任务ID")
    dependency_type: str = Field(
        default="completion",
        description="依赖类型: completion(完成), success(成功), failure(失败)"
    )
    required: bool = Field(default=True, description="是否必须满足")


class AsyncTask(BaseModel):
    """异步任务数据模型"""
    task_id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., description="任务名称")
    description: Optional[str] = Field(None, description="任务描述")
    task_type: TaskType = Field(default=TaskType.COMPUTE, description="任务类型")
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM, description="任务优先级")
    status: TaskStatus = Field(default=TaskStatus.PENDING, description="任务状态")
    
    func_name: Optional[str] = Field(None, description="执行函数名称")
    args: List[Any] = Field(default_factory=list, description="位置参数")
    kwargs: Dict[str, Any] = Field(default_factory=dict, description="关键字参数")
    
    dependencies: List[TaskDependency] = Field(
        default_factory=list,
        description="任务依赖列表"
    )
    retry_policy: RetryPolicy = Field(
        default_factory=RetryPolicy,
        description="重试策略"
    )
    
    timeout: float = Field(default=300.0, ge=1.0, le=3600.0, description="任务超时时间（秒）")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = Field(None, description="开始执行时间")
    completed_at: Optional[datetime] = Field(None, description="完成时间")
    
    result: Optional[Any] = Field(None, description="执行结果")
    error: Optional[str] = Field(None, description="错误信息")
    retry_count: int = Field(default=0, ge=0, description="已重试次数")
    
    resource_requirements: Dict[str, Any] = Field(
        default_factory=dict,
        description="资源需求（CPU、内存等）"
    )
    tags: List[str] = Field(default_factory=list, description="任务标签")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据")
    
    def is_ready(self, completed_task_ids: set) -> bool:
        """检查任务是否准备好执行（所有依赖已满足）"""
        for dep in self.dependencies:
            if dep.required:
                if dep.depends_on_task_id not in completed_task_ids:
                    return False
        return True
    
    def get_wait_time(self) -> float:
        """获取等待时间（秒）"""
        if self.started_at:
            return (self.started_at - self.created_at).total_seconds()
        return (datetime.utcnow() - self.created_at).total_seconds()
    
    def get_execution_time(self) -> float:
        """获取执行时间（秒）"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        elif self.started_at:
            return (datetime.utcnow() - self.started_at).total_seconds()
        return 0.0
    
    def can_retry(self) -> bool:
        """检查是否可以重试"""
        return (
            self.status == TaskStatus.FAILED and
            self.retry_count < self.retry_policy.max_retries
        )
    
    def get_next_retry_delay(self) -> float:
        """计算下次重试延迟"""
        if self.retry_policy.exponential_backoff:
            delay = self.retry_policy.retry_delay * (2 ** self.retry_count)
            return min(delay, self.retry_policy.max_delay)
        return self.retry_policy.retry_delay


class TaskResult(BaseModel):
    """任务执行结果"""
    task_id: UUID
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None
    execution_time: float = 0.0
    retry_count: int = 0
    completed_at: datetime = Field(default_factory=datetime.utcnow)


class ResourceMetrics(BaseModel):
    """资源指标"""
    cpu_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    memory_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    memory_used_mb: float = Field(default=0.0, ge=0.0)
    active_threads: int = Field(default=0, ge=0)
    active_processes: int = Field(default=0, ge=0)
    queue_size: int = Field(default=0, ge=0)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PerformanceMetrics(BaseModel):
    """性能指标"""
    total_tasks_submitted: int = Field(default=0, ge=0)
    total_tasks_completed: int = Field(default=0, ge=0)
    total_tasks_failed: int = Field(default=0, ge=0)
    total_tasks_cancelled: int = Field(default=0, ge=0)
    
    avg_wait_time: float = Field(default=0.0, ge=0.0)
    avg_execution_time: float = Field(default=0.0, ge=0.0)
    avg_queue_time: float = Field(default=0.0, ge=0.0)
    
    throughput_per_minute: float = Field(default=0.0, ge=0.0)
    success_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    
    current_concurrent_tasks: int = Field(default=0, ge=0)
    max_concurrent_tasks: int = Field(default=0, ge=0)
    
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    def update_from_task(self, task: AsyncTask) -> None:
        """从任务更新指标"""
        if task.status == TaskStatus.COMPLETED:
            self.total_tasks_completed += 1
        elif task.status == TaskStatus.FAILED:
            self.total_tasks_failed += 1
        elif task.status == TaskStatus.CANCELLED:
            self.total_tasks_cancelled += 1


class PoolConfig(BaseModel):
    """资源池配置"""
    pool_name: str = Field(..., description="池名称")
    pool_type: str = Field(default="thread", description="池类型: thread, process")
    
    min_workers: int = Field(default=2, ge=1, le=100, description="最小工作线程/进程数")
    max_workers: int = Field(default=10, ge=1, le=100, description="最大工作线程/进程数")
    
    queue_size: int = Field(default=1000, ge=10, le=10000, description="任务队列大小")
    
    idle_timeout: int = Field(default=60, ge=10, le=3600, description="空闲超时（秒）")
    task_timeout: int = Field(default=300, ge=10, le=3600, description="任务超时（秒）")
    
    auto_scale: bool = Field(default=True, description="是否自动扩缩容")
    scale_up_threshold: float = Field(default=0.8, ge=0.5, le=1.0, description="扩容阈值")
    scale_down_threshold: float = Field(default=0.3, ge=0.1, le=0.5, description="缩容阈值")
    
    enable_monitoring: bool = Field(default=True, description="是否启用监控")


class SchedulerConfig(BaseModel):
    """调度器配置"""
    max_concurrent_tasks: int = Field(default=10, ge=1, le=100, description="最大并发任务数")
    default_timeout: float = Field(default=300.0, ge=10.0, le=3600.0, description="默认超时时间")
    
    enable_priority_queue: bool = Field(default=True, description="是否启用优先级队列")
    enable_dependency_resolution: bool = Field(default=True, description="是否启用依赖解析")
    enable_auto_retry: bool = Field(default=True, description="是否启用自动重试")
    
    scheduling_interval: float = Field(default=0.1, ge=0.01, le=1.0, description="调度间隔（秒）")
    metrics_collection_interval: float = Field(default=5.0, ge=1.0, le=60.0, description="指标采集间隔")
    
    thread_pool_config: PoolConfig = Field(
        default_factory=lambda: PoolConfig(pool_name="default_thread", pool_type="thread"),
        description="线程池配置"
    )
    process_pool_config: PoolConfig = Field(
        default_factory=lambda: PoolConfig(pool_name="default_process", pool_type="process"),
        description="进程池配置"
    )
    
    default_retry_policy: RetryPolicy = Field(
        default_factory=RetryPolicy,
        description="默认重试策略"
    )


class TaskSubmission(BaseModel):
    """任务提交请求"""
    name: str
    func: Callable
    args: List[Any] = Field(default_factory=list)
    kwargs: Dict[str, Any] = Field(default_factory=dict)
    priority: TaskPriority = TaskPriority.MEDIUM
    task_type: TaskType = TaskType.COMPUTE
    dependencies: List[UUID] = Field(default_factory=list)
    timeout: Optional[float] = None
    retry_policy: Optional[RetryPolicy] = None
    tags: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
