"""
检查点管理器

管理任务执行的断点续接
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID
import logging

from ..core.types import ExecutionState, TaskDescription, OperationPlan
from ..core.config import AgentConfig

logger = logging.getLogger(__name__)


class CheckpointManager:
    """检查点管理器"""
    
    def __init__(self, config: Optional[AgentConfig] = None):
        self.config = config or AgentConfig()
        
        self.checkpoint_dir = Path(self.config.error_handling.checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        
        self._auto_save_enabled = self.config.error_handling.checkpoint_enabled
        self._checkpoint_interval = self.config.workflow.checkpoint_interval
    
    def save(
        self,
        task_id: UUID,
        task: TaskDescription,
        state: ExecutionState,
        plan: Optional[OperationPlan] = None,
        extra_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        checkpoint = {
            "version": "1.0",
            "task_id": str(task_id),
            "saved_at": datetime.utcnow().isoformat(),
            "task": task.to_dict(),
            "state": state.to_dict(),
            "plan": plan.to_dict() if plan else None,
            "extra": extra_data or {},
        }
        
        checkpoint_file = self.checkpoint_dir / f"{task_id}.json"
        
        with open(checkpoint_file, 'w', encoding='utf-8') as f:
            json.dump(checkpoint, f, indent=2, ensure_ascii=False)
        
        logger.info(f"检查点已保存: {checkpoint_file}")
        return str(checkpoint_file)
    
    def load(self, task_id: UUID) -> Optional[Dict[str, Any]]:
        checkpoint_file = self.checkpoint_dir / f"{task_id}.json"
        
        if not checkpoint_file.exists():
            logger.warning(f"检查点不存在: {task_id}")
            return None
        
        try:
            with open(checkpoint_file, 'r', encoding='utf-8') as f:
                checkpoint = json.load(f)
            
            logger.info(f"检查点已加载: {task_id}")
            return checkpoint
            
        except Exception as e:
            logger.error(f"加载检查点失败: {e}")
            return None
    
    def delete(self, task_id: UUID) -> bool:
        checkpoint_file = self.checkpoint_dir / f"{task_id}.json"
        
        if checkpoint_file.exists():
            checkpoint_file.unlink()
            logger.info(f"检查点已删除: {task_id}")
            return True
        
        return False
    
    def list_all(self) -> List[Dict[str, Any]]:
        checkpoints = []
        
        for checkpoint_file in self.checkpoint_dir.glob("*.json"):
            try:
                with open(checkpoint_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                checkpoints.append({
                    "task_id": checkpoint_file.stem,
                    "saved_at": data.get("saved_at"),
                    "status": data.get("state", {}).get("status"),
                    "progress": data.get("state", {}).get("progress_percent", 0),
                    "current_step": data.get("state", {}).get("current_step", 0),
                    "total_steps": data.get("state", {}).get("total_steps", 0),
                })
            except Exception as e:
                logger.warning(f"读取检查点失败: {checkpoint_file}: {e}")
        
        checkpoints.sort(key=lambda x: x.get("saved_at", ""), reverse=True)
        return checkpoints
    
    def get_latest(self) -> Optional[Dict[str, Any]]:
        checkpoints = self.list_all()
        return checkpoints[0] if checkpoints else None
    
    def cleanup_old(self, max_age_days: int = 7) -> int:
        from datetime import timedelta
        
        cutoff = datetime.utcnow() - timedelta(days=max_age_days)
        removed = 0
        
        for checkpoint_file in self.checkpoint_dir.glob("*.json"):
            try:
                with open(checkpoint_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                saved_at = datetime.fromisoformat(data.get("saved_at", ""))
                
                if saved_at < cutoff:
                    checkpoint_file.unlink()
                    removed += 1
                    
            except Exception as e:
                logger.warning(f"清理检查点失败: {checkpoint_file}: {e}")
        
        if removed > 0:
            logger.info(f"清理了 {removed} 个过期检查点")
        
        return removed
    
    def restore_task(self, task_id: UUID) -> Optional[Dict[str, Any]]:
        checkpoint = self.load(task_id)
        
        if checkpoint is None:
            return None
        
        task = TaskDescription.from_dict(checkpoint["task"])
        state_dict = checkpoint["state"]
        
        state = ExecutionState(
            task_id=UUID(state_dict["task_id"]),
            status=state_dict["status"],
            current_step=state_dict["current_step"],
            total_steps=state_dict["total_steps"],
            progress_percent=state_dict["progress_percent"],
            error_count=state_dict.get("error_count", 0),
            last_error=state_dict.get("last_error"),
            checkpoint_data=state_dict.get("checkpoint_data", {}),
        )
        
        plan = None
        if checkpoint.get("plan"):
            plan = OperationPlan.from_dict(checkpoint["plan"])
        
        return {
            "task": task,
            "state": state,
            "plan": plan,
            "extra": checkpoint.get("extra", {}),
        }
