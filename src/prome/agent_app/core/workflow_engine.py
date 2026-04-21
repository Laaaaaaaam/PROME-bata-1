"""
闭环工作流引擎

实现推理-执行-反馈的闭环工作流程
"""

import asyncio
import json
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
from uuid import UUID
import logging
import threading
from concurrent.futures import ThreadPoolExecutor

from .types import (
    TaskDescription,
    OperationPlan,
    OperationStep,
    ScreenInfo,
    ExecutionState,
    ExecutionResult,
    TaskStatus,
    StepStatus,
    ControlCommand,
    LogEntry,
    ProgressInfo,
)
from .config import AgentConfig, get_agent_config
from .state_manager import StateManager
from ...core.unified_executor import UnifiedSkillExecutor
from ...core.unified_perception import UnifiedPerceptionSystem, PerceptionMode
from ...core.event_bus import UnifiedEventBus, EventType, get_event_bus

logger = logging.getLogger(__name__)


class WorkflowEngine:
    """闭环工作流引擎"""
    
    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        state_manager: Optional[StateManager] = None,
        executor: Optional[UnifiedSkillExecutor] = None,
        perception: Optional[UnifiedPerceptionSystem] = None,
    ):
        self.config = config or get_agent_config()
        self.state_manager = state_manager or StateManager(
            checkpoint_dir=self.config.error_handling.checkpoint_dir
        )
        self._executor = executor or UnifiedSkillExecutor()
        self._perception = perception or UnifiedPerceptionSystem(
            mode=PerceptionMode.YOLO_OCR,
            llm_provider=None,
        )
        
        self._running = False
        self._paused = False
        self._current_task_id: Optional[UUID] = None
        self._executor_pool = ThreadPoolExecutor(max_workers=4)
        
        self._control_event = threading.Event()
        self._pause_event = threading.Event()
        
        self._reasoning_client = None
        
        self._on_progress: Optional[Callable] = None
        self._on_step_complete: Optional[Callable] = None
        self._on_error: Optional[Callable] = None
        self._on_complete: Optional[Callable] = None
        
        self._event_bus: Optional[UnifiedEventBus] = None
        
        self._init_clients()
        self._init_event_bus()
    
    def close(self) -> None:
        if self._executor_pool:
            self._executor_pool.shutdown(wait=False)
            self._executor_pool = None
    
    def __del__(self):
        try:
            self.close()
        except Exception:
            pass
    
    def _init_clients(self) -> None:
        try:
            from ..reasoning.model_client import ReasoningClient
            self._reasoning_client = ReasoningClient(self.config)
            self._perception._llm_provider = self._reasoning_client
            logger.info("推理客户端已初始化")
        except Exception as e:
            logger.warning(f"推理客户端初始化失败: {e}")
        
        try:
            from ...brains.actor import Actor
            from ...brains.mouse_adapter import PyAutoGUIMouseAdapter
            self._executor.actor = Actor(mouse=PyAutoGUIMouseAdapter())
            logger.info("自动化客户端已初始化，已注入UnifiedSkillExecutor")
        except Exception as e:
            logger.warning(f"自动化客户端初始化失败: {e}")
    
    def _init_event_bus(self) -> None:
        """初始化事件总线，将回调注册为事件订阅者"""
        try:
            self._event_bus = get_event_bus()
            if self._on_progress:
                self._event_bus.subscribe_sync(
                    EventType.PROGRESS_UPDATED.value,
                    lambda data: self._on_progress(data.get("task_id"), data.get("progress")) if self._on_progress else None,
                )
            if self._on_step_complete:
                self._event_bus.subscribe_sync(
                    EventType.STEP_COMPLETED.value,
                    lambda data: self._on_step_complete(data.get("task_id"), data.get("step"), data.get("result")) if self._on_step_complete else None,
                )
            if self._on_error:
                self._event_bus.subscribe_sync(
                    EventType.TASK_FAILED.value,
                    lambda data: self._on_error(data.get("task_id"), data.get("error")) if self._on_error else None,
                )
            if self._on_complete:
                self._event_bus.subscribe_sync(
                    EventType.TASK_COMPLETED.value,
                    lambda data: self._on_complete(data.get("task_id"), data.get("result")) if self._on_complete else None,
                )
            logger.info("EventBus 已初始化，回调已注册为事件订阅者")
        except Exception as e:
            logger.warning(f"EventBus 初始化失败: {e}")
    
    def _emit(self, event_type: str, data: Dict[str, Any]) -> None:
        """发布事件到EventBus"""
        if self._event_bus is not None:
            try:
                self._event_bus.publish_nowait(event_type, data)
            except Exception as e:
                logger.warning(f"事件发布失败 [{event_type}]: {e}")
    
    def set_callbacks(
        self,
        on_progress: Optional[Callable] = None,
        on_step_complete: Optional[Callable] = None,
        on_error: Optional[Callable] = None,
        on_complete: Optional[Callable] = None,
    ) -> None:
        self._on_progress = on_progress
        self._on_step_complete = on_step_complete
        self._on_error = on_error
        self._on_complete = on_complete
    
    def _log(self, task_id: UUID, level: str, message: str, details: Dict = None) -> None:
        entry = LogEntry(
            level=level,
            source="WorkflowEngine",
            message=message,
            details=details or {},
        )
        self.state_manager.add_log(task_id, entry)
        
        log_method = getattr(logger, level.lower(), logger.info)
        log_method(f"[{task_id}] {message}")
    
    def _update_progress(self, task_id: UUID, state: ExecutionState) -> None:
        progress = ProgressInfo(
            current=state.current_step,
            total=state.total_steps,
            percent=state.progress_percent,
            stage=state.status.value,
            message="",
        )
        
        self._emit(EventType.PROGRESS_UPDATED.value, {
            "task_id": str(task_id),
            "progress": progress,
        })
        
        if self._on_progress:
            try:
                self._on_progress(task_id, progress)
            except Exception as e:
                logger.warning(f"进度回调失败: {e}")
    
    def submit_task(self, task: TaskDescription) -> UUID:
        state = self.state_manager.create_state(task)
        
        self._log(
            task.task_id,
            "INFO",
            f"任务已提交: {task.goal}",
            {"priority": task.priority.name}
        )
        
        return task.task_id
    
    def execute(self, task_id: UUID) -> ExecutionResult:
        self._current_task_id = task_id
        self._running = True
        self._paused = False
        self._control_event.clear()
        self._pause_event.set()
        
        task = self.state_manager.get_task(task_id)
        if task is None:
            raise ValueError(f"任务不存在: {task_id}")
        
        state = self.state_manager.get_state(task_id)
        if state is None:
            raise ValueError(f"任务状态不存在: {task_id}")
        
        self.state_manager.update_state(
            task_id,
            status=TaskStatus.RUNNING,
        )
        state = self.state_manager.get_state(task_id)
        state.started_at = datetime.utcnow()
        
        self._log(task_id, "INFO", "开始执行任务")
        self._emit(EventType.TASK_STARTED.value, {"task_id": str(task_id), "goal": task.goal})
        
        try:
            result = self._execute_workflow(task, state)
            return result
        except Exception as e:
            self._log(task_id, "ERROR", f"任务执行异常: {str(e)}")
            self.state_manager.update_state(
                task_id,
                status=TaskStatus.FAILED,
                error=str(e),
            )
            self._emit(EventType.TASK_FAILED.value, {"task_id": str(task_id), "error": str(e)})
            
            if self._on_error:
                self._on_error(task_id, str(e))
            
            raise
        finally:
            self._running = False
            self._current_task_id = None
    
    def _execute_workflow(
        self,
        task: TaskDescription,
        initial_state: ExecutionState,
    ) -> ExecutionResult:
        task_id = task.task_id
        state = initial_state
        plan = None
        snapshots = []
        iteration = 0
        max_iterations = self.config.workflow.max_iterations
        
        while iteration < max_iterations and self._running:
            if self._check_control_command(task_id):
                break
            
            while self._paused:
                self._pause_event.wait(timeout=0.5)
                if not self._running:
                    break
            
            if not self._running:
                break
            
            iteration += 1
            self._log(task_id, "INFO", f"开始第 {iteration} 次迭代")
            self._emit(EventType.ITERATION_STARTED.value, {"task_id": str(task_id), "iteration": iteration})
            
            plan = self._generate_plan(task, state, snapshots)
            if plan is None:
                self._log(task_id, "ERROR", "无法生成操作方案")
                break
            
            self.state_manager.set_plan(task_id, plan)
            state = self.state_manager.get_state(task_id)
            
            self._log(
                task_id,
                "INFO",
                f"生成操作方案: {len(plan.steps)} 个步骤",
                {"plan_id": str(plan.plan_id)}
            )
            
            step_result = self._execute_plan(task_id, plan, state)
            
            if step_result.get("completed"):
                self._log(task_id, "INFO", "任务完成")
                self.state_manager.update_state(
                    task_id,
                    status=TaskStatus.COMPLETED,
                )
                self._emit(EventType.TASK_COMPLETED.value, {"task_id": str(task_id), "status": "completed"})
                break
            
            snapshot = self._capture_screen(task_id)
            if snapshot:
                snapshots.append(snapshot)
                self.state_manager.add_snapshot(task_id, snapshot)
            
            if self.config.error_handling.checkpoint_enabled:
                if iteration % self.config.workflow.checkpoint_interval == 0:
                    self.state_manager.save_checkpoint(task_id)
        
        if iteration >= max_iterations:
            self._log(task_id, "WARNING", f"达到最大迭代次数: {max_iterations}")
            self.state_manager.update_state(
                task_id,
                status=TaskStatus.FAILED,
                error="达到最大迭代次数",
            )
        
        final_state = self.state_manager.get_state(task_id)
        
        result = ExecutionResult(
            task_id=task_id,
            success=final_state.status == TaskStatus.COMPLETED,
            final_state=final_state,
            operation_plan=plan,
            screen_snapshots=snapshots,
            execution_log=[e.to_dict() for e in self.state_manager.get_logs(task_id)],
            metrics={
                "iterations": iteration,
                "total_steps": final_state.current_step,
                "error_count": final_state.error_count,
            },
        )
        
        if self._on_complete:
            self._on_complete(task_id, result)
        
        return result
    
    def _generate_plan(
        self,
        task: TaskDescription,
        state: ExecutionState,
        snapshots: List[ScreenInfo],
    ) -> Optional[OperationPlan]:
        if self._reasoning_client is None:
            logger.warning("推理客户端未初始化，使用默认方案")
            return self._generate_default_plan(task)
        
        try:
            context = {
                "task": task.to_dict(),
                "current_state": state.to_dict(),
                "previous_snapshots": [s.to_dict() for s in snapshots[-3:]],
                "iteration": state.current_step,
            }
            
            plan = self._reasoning_client.generate_plan(context)
            return plan
        except Exception as e:
            logger.error(f"生成操作方案失败: {e}")
            return self._generate_default_plan(task)
    
    def _generate_default_plan(self, task: TaskDescription) -> OperationPlan:
        steps = [
            OperationStep(
                step_id=1,
                action_type="capture",
                target="screen",
                operation="screenshot",
                expected_result="获取当前屏幕截图",
            ),
            OperationStep(
                step_id=2,
                action_type="analyze",
                target="screenshot",
                operation="analyze_screen",
                expected_result="分析屏幕内容",
            ),
            OperationStep(
                step_id=3,
                action_type="report",
                target="user",
                operation="report_status",
                expected_result="报告当前状态",
            ),
        ]
        
        return OperationPlan(
            task_id=task.task_id,
            steps=steps,
            overall_goal=task.goal,
        )
    
    def _execute_plan(
        self,
        task_id: UUID,
        plan: OperationPlan,
        state: ExecutionState,
    ) -> Dict[str, Any]:
        completed_steps = 0
        failed_steps = 0
        
        for i, step in enumerate(plan.steps):
            if not self._running:
                break
            
            while self._paused:
                self._pause_event.wait(timeout=0.5)
                if not self._running:
                    break
            
            if not self._running:
                break
            
            self._log(
                task_id,
                "INFO",
                f"执行步骤 {step.step_id}: {step.operation}",
                {"target": step.target}
            )
            
            step.status = StepStatus.RUNNING
            step.started_at = datetime.utcnow()
            
            self.state_manager.update_state(
                task_id,
                current_step=i + 1,
            )
            state = self.state_manager.get_state(task_id)
            self._update_progress(task_id, state)
            
            try:
                result = self._execute_step(step, state)
                step.status = StepStatus.SUCCESS
                step.completed_at = datetime.utcnow()
                completed_steps += 1
                
                self._emit(EventType.STEP_COMPLETED.value, {
                    "task_id": str(task_id),
                    "step_id": step.step_id,
                    "step": step,
                    "result": result,
                })
                
                if self._on_step_complete:
                    self._on_step_complete(task_id, step, result)
                
            except Exception as e:
                step.status = StepStatus.FAILED
                step.error_message = str(e)
                step.completed_at = datetime.utcnow()
                failed_steps += 1
                
                self._emit(EventType.STEP_FAILED.value, {
                    "task_id": str(task_id),
                    "step_id": step.step_id,
                    "error": str(e),
                })
                
                self._log(
                    task_id,
                    "ERROR",
                    f"步骤执行失败: {step.step_id}",
                    {"error": str(e)}
                )
                
                self.state_manager.update_state(
                    task_id,
                    error=str(e),
                )
                
                if self.config.workflow.auto_retry:
                    retry_count = 0
                    max_retries = self.config.workflow.max_retries
                    
                    while retry_count < max_retries:
                        retry_count += 1
                        self._log(
                            task_id,
                            "WARNING",
                            f"重试步骤 {step.step_id} ({retry_count}/{max_retries})"
                        )
                        self._emit(EventType.STEP_RETRY.value, {
                            "task_id": str(task_id),
                            "step_id": step.step_id,
                            "retry_count": retry_count,
                            "max_retries": max_retries,
                        })
                        
                        try:
                            result = self._execute_step(step, state)
                            step.status = StepStatus.SUCCESS
                            step.completed_at = datetime.utcnow()
                            completed_steps += 1
                            failed_steps -= 1
                            break
                        except Exception as retry_error:
                            step.error_message = str(retry_error)
                            time.sleep(self.config.llm.retry_delay)
        
        return {
            "completed": completed_steps == len(plan.steps),
            "completed_steps": completed_steps,
            "failed_steps": failed_steps,
        }
    
    def _execute_step(
        self,
        step: OperationStep,
        state: ExecutionState,
    ) -> Dict[str, Any]:
        action_type = step.action_type

        if action_type == "capture":
            return self._action_capture(step)
        elif action_type == "analyze":
            return self._action_analyze(step)
        elif action_type == "report":
            return self._action_report(step)
        else:
            return self._executor.execute_step(action_type, step.params)

    def _action_capture(self, step: OperationStep) -> Dict[str, Any]:
        try:
            image = self._perception.capture()
            if image is not None:
                return {"success": True, "data": image}
            return {"success": False, "error": "屏幕捕获失败"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _action_analyze(self, step: OperationStep) -> Dict[str, Any]:
        if self._reasoning_client is None:
            return {"success": False, "error": "推理客户端未初始化"}

        try:
            result = self._reasoning_client.analyze(step.params)
            return {"success": True, "data": result}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _action_report(self, step: OperationStep) -> Dict[str, Any]:
        return {"success": True, "message": "状态已报告"}
    
    def _capture_screen(self, task_id: UUID) -> Optional[ScreenInfo]:
        try:
            start_time = time.time()
            
            image = self._perception.capture()
            
            processing_time = (time.time() - start_time) * 1000
            
            if processing_time > self.config.performance.screenshot_max_delay_ms:
                self._log(
                    task_id,
                    "WARNING",
                    f"截图延迟超过阈值: {processing_time:.0f}ms"
                )
            
            if image is None:
                return None
            
            snapshot = ScreenInfo(
                processing_time_ms=processing_time,
                summary="屏幕截图已捕获",
            )
            
            return snapshot
        except Exception as e:
            self._log(task_id, "ERROR", f"截图失败: {str(e)}")
            return None
    
    def _check_control_command(self, task_id: UUID) -> bool:
        if self._control_event.is_set():
            state = self.state_manager.get_state(task_id)
            if state and state.status == TaskStatus.CANCELLED:
                self._log(task_id, "INFO", "任务已取消")
                return True
        return False
    
    def send_control(self, command: ControlCommand) -> bool:
        if self._current_task_id is None:
            return False
        
        task_id = self._current_task_id
        
        if command == ControlCommand.PAUSE:
            self._paused = True
            self._pause_event.clear()
            self.state_manager.update_state(task_id, status=TaskStatus.PAUSED)
            self._log(task_id, "INFO", "任务已暂停")
            self._emit(EventType.TASK_PAUSED.value, {"task_id": str(task_id)})
            return True
        
        elif command == ControlCommand.RESUME:
            self._paused = False
            self._pause_event.set()
            self.state_manager.update_state(task_id, status=TaskStatus.RUNNING)
            self._log(task_id, "INFO", "任务已恢复")
            self._emit(EventType.TASK_RESUMED.value, {"task_id": str(task_id)})
            return True
        
        elif command == ControlCommand.STOP or command == ControlCommand.CANCEL:
            self._running = False
            self._paused = False
            self._pause_event.set()
            self._control_event.set()
            self.state_manager.update_state(task_id, status=TaskStatus.CANCELLED)
            self._log(task_id, "INFO", "任务已停止")
            self._emit(EventType.TASK_CANCELLED.value, {"task_id": str(task_id)})
            return True
        
        return False
    
    def is_running(self) -> bool:
        return self._running
    
    def is_paused(self) -> bool:
        return self._paused
    
    def get_current_task_id(self) -> Optional[UUID]:
        return self._current_task_id
    
    def execute_async(
        self,
        task_id: UUID,
        callback: Optional[Callable[[ExecutionResult], None]] = None,
    ) -> None:
        def _run():
            try:
                result = self.execute(task_id)
                if callback:
                    callback(result)
            except Exception as e:
                logger.error(f"异步执行失败: {e}")
                if callback:
                    callback(None)
        
        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
    
    def resume_from_checkpoint(self, task_id: UUID) -> ExecutionResult:
        if not self.state_manager.load_checkpoint(task_id):
            raise ValueError(f"无法加载检查点: {task_id}")
        
        return self.execute(task_id)
