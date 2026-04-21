"""
统一日志存储适配器

职责：
1. 兼容 Archivist 的 save_log 接口（单参数 YAML 字符串）
2. 兼容蒸馏系统的 get_logs 接口（返回 List[Dict]）
3. 支持从 ExecutionLog 提取内容并存储
"""
import logging
from typing import Any, Dict, List, Optional

from ..foundation.schemas import ExecutionLog
from ..world_state.sqlite_store import SQLiteStore

logger = logging.getLogger(__name__)


class UnifiedLogStore:
    """
    统一日志存储适配器
    
    将 SQLiteStore 的接口适配为 Archivist 和蒸馏系统期望的格式。
    """
    
    def __init__(self, sqlite_store: SQLiteStore):
        self._store = sqlite_store
    
    async def save_log(self, log_id: str, log_content: str, log_type: str = "L0") -> None:
        """
        兼容 Archivist 的接口
        
        Args:
            log_id: 日志 ID
            log_content: 日志内容（YAML 字符串或纯文本）
            log_type: 日志类型（默认 "L0"）
        """
        await self._store.save_log(log_id, log_content, log_type)
    
    async def get_logs(self, state_id: str, log_type: str = "L0") -> List[Dict[str, Any]]:
        """
        兼容蒸馏系统的接口
        
        Args:
            state_id: 状态 ID（当前未使用，保留接口兼容性）
            log_type: 日志类型（默认 "L0"）
        
        Returns:
            日志列表，每个日志包含：
            - id: 日志 ID
            - log_type: 日志类型
            - content: 日志内容
            - created_at: 创建时间
            - success: 是否成功（默认 True）
        """
        return await self._store.get_logs(state_id, log_type)
    
    async def save_execution_log(self, log: ExecutionLog) -> None:
        """
        从 ExecutionLog 提取内容并存储
        
        Args:
            log: ExecutionLog 对象
        """
        content = self._extract_content(log)
        await self._store.save_log(
            log_id=str(log.log_id),
            log_content=content,
            log_type="L0"
        )
    
    def _extract_content(self, log: ExecutionLog) -> str:
        """
        从 ExecutionLog 提取可读内容
        
        Args:
            log: ExecutionLog 对象
        
        Returns:
            可读的日志内容字符串
        """
        parts = []
        
        if hasattr(log.action, 'skill_name'):
            parts.append(f"技能：{log.action.skill_name}")
        
        if hasattr(log, 'expected_outcome') and log.expected_outcome:
            parts.append(f"预期：{log.expected_outcome}")
        
        parts.append(f"成功：{log.success}")
        
        if hasattr(log, 'error_delta') and log.error_delta:
            parts.append(f"差异：{log.error_delta}")
        
        if hasattr(log, 'actual_feedback') and log.actual_feedback:
            feedback_str = str(log.actual_feedback)
            if len(feedback_str) > 500:
                feedback_str = feedback_str[:500] + "..."
            parts.append(f"实际：{feedback_str}")
        
        return "\n".join(parts)
    
    async def save_tutorial_log(self, game_name: str, tutorial_title: str, steps: List[Dict[str, Any]], log_id: str) -> None:
        """
        保存学习产生的教程日志
        
        Args:
            game_name: 游戏名称
            tutorial_title: 教程标题
            steps: 教程步骤列表
            log_id: 日志 ID
        """
        content = f"游戏：{game_name}\n教程：{tutorial_title}\n"
        for step in steps:
            step_number = step.get('step_number', 0)
            title = step.get('title', '')
            instruction = step.get('instruction', '')
            content += f"步骤{step_number}：{title}\n"
            content += f"  {instruction}\n"
        
        await self._store.save_log(
            log_id=log_id,
            log_content=content,
            log_type="L0"
        )
    
    async def save_archivist_log(self, log_id: str, yaml_content: str, log_type: str = "L0") -> None:
        """
        保存 Archivist 产生的 YAML 格式日志
        
        Args:
            log_id: 日志 ID
            yaml_content: YAML 格式的日志内容
            log_type: 日志类型
        """
        await self._store.save_log(log_id, yaml_content, log_type)
