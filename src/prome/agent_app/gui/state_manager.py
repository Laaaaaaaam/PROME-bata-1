"""
统一状态管理器

解决状态管理混乱问题，提供统一的状态枚举、状态转换验证、
状态历史记录和线程安全的状态更新
"""

from enum import Enum
from typing import Dict, Any, Optional, Callable, List
from datetime import datetime
import json
import threading
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class AppState(Enum):
    """应用状态枚举"""
    IDLE = "idle"
    TASK_SUBMITTED = "task_submitted"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    STOPPED = "stopped"


class StateChangeEvent:
    """状态变更事件"""
    
    def __init__(
        self,
        old_state: AppState,
        new_state: AppState,
        timestamp: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        self.old_state = old_state
        self.new_state = new_state
        self.timestamp = timestamp or datetime.now()
        self.metadata = metadata or {}
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'old_state': self.old_state.value,
            'new_state': self.new_state.value,
            'timestamp': self.timestamp.isoformat(),
            'metadata': self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'StateChangeEvent':
        return cls(
            old_state=AppState(data['old_state']),
            new_state=AppState(data['new_state']),
            timestamp=datetime.fromisoformat(data['timestamp']),
            metadata=data.get('metadata', {})
        )


class UnifiedStateManager:
    """
    统一状态管理器
    
    功能：
    - 统一状态枚举定义
    - 状态转换验证（防止非法转换）
    - 状态历史记录
    - 线程安全的状态更新
    - 状态持久化支持
    - 观察者模式实现
    """
    
    # 合法的状态转换映射
    VALID_TRANSITIONS: Dict[AppState, set] = {
        AppState.IDLE: {AppState.TASK_SUBMITTED},
        AppState.TASK_SUBMITTED: {AppState.RUNNING, AppState.IDLE},
        AppState.RUNNING: {
            AppState.PAUSED,
            AppState.COMPLETED,
            AppState.FAILED,
            AppState.STOPPED
        },
        AppState.PAUSED: {AppState.RUNNING, AppState.STOPPED},
        AppState.COMPLETED: {AppState.IDLE},
        AppState.FAILED: {AppState.IDLE},
        AppState.STOPPED: {AppState.IDLE},
    }
    
    def __init__(self):
        self._state = AppState.IDLE
        self._listeners: List[Callable] = []
        self._history: List[StateChangeEvent] = []
        self._lock = threading.Lock()
        self._metadata: Dict[str, Any] = {}
    
    @property
    def current_state(self) -> AppState:
        """获取当前状态"""
        return self._state
    
    @property
    def metadata(self) -> Dict[str, Any]:
        """获取元数据"""
        return self._metadata.copy()
    
    def set_state(
        self,
        new_state: AppState,
        metadata: Optional[Dict[str, Any]] = None,
        force: bool = False
    ) -> bool:
        """
        设置新状态
        
        Args:
            new_state: 新状态
            metadata: 附加元数据
            force: 是否强制转换（跳过验证）
            
        Returns:
            bool: 是否成功转换
        """
        with self._lock:
            old_state = self._state
            
            # 状态未变化
            if old_state == new_state:
                return True
            
            # 验证状态转换
            if not force and not self._can_transition(old_state, new_state):
                logger.warning(
                    f"非法状态转换: {old_state.value} -> {new_state.value}"
                )
                return False
            
            # 更新状态
            self._state = new_state
            if metadata:
                self._metadata.update(metadata)
            
            # 创建事件
            event = StateChangeEvent(
                old_state=old_state,
                new_state=new_state,
                metadata=metadata
            )
            self._history.append(event)
            
            # 限制历史记录长度
            if len(self._history) > 1000:
                self._history = self._history[-500:]
            
            logger.info(f"状态变更: {old_state.value} -> {new_state.value}")
            
            # 通知监听器
            self._notify_listeners(event)
            
            return True
    
    def _can_transition(self, from_state: AppState, to_state: AppState) -> bool:
        """检查是否允许状态转换"""
        valid_targets = self.VALID_TRANSITIONS.get(from_state, set())
        return to_state in valid_targets
    
    def can_transition_to(self, target_state: AppState) -> bool:
        """
        公开接口：检查是否允许转换到目标状态
        
        Args:
            target_state: 目标状态
            
        Returns:
            bool: 是否允许转换
        """
        return self._can_transition(self._state, target_state)
    
    def add_listener(self, callback: Callable[[StateChangeEvent], None]):
        """
        添加状态变更监听器
        
        Args:
            callback: 回调函数，接收StateChangeEvent参数
        """
        with self._lock:
            self._listeners.append(callback)
    
    def remove_listener(self, callback: Callable):
        """移除状态变更监听器"""
        with self._lock:
            if callback in self._listeners:
                self._listeners.remove(callback)
    
    def _notify_listeners(self, event: StateChangeEvent):
        """通知所有监听器"""
        for listener in self._listeners:
            try:
                listener(event)
            except Exception as e:
                logger.error(f"状态监听器执行失败: {e}", exc_info=True)
    
    def get_state_history(self, limit: int = 50) -> List[StateChangeEvent]:
        """
        获取状态历史
        
        Args:
            limit: 返回的最大记录数
            
        Returns:
            List[StateChangeEvent]: 状态历史列表
        """
        return self._history[-limit:]
    
    def get_state_duration(self) -> float:
        """
        获取当前状态持续时间（秒）
        
        Returns:
            float: 持续时间（秒）
        """
        if not self._history:
            return 0.0
        
        last_event = self._history[-1]
        return (datetime.now() - last_event.timestamp).total_seconds()
    
    def save_state(self, filepath: str):
        """
        保存当前状态到文件（用于崩溃恢复）
        
        Args:
            filepath: 保存路径
        """
        try:
            state_data = {
                'state': self._state.value,
                'metadata': self._metadata,
                'history': [e.to_dict() for e in self._history[-100:]]
            }
            
            path = Path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(state_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"状态已保存: {filepath}")
        except Exception as e:
            logger.error(f"保存状态失败: {e}", exc_info=True)
    
    def load_state(self, filepath: str) -> bool:
        """
        从文件恢复状态
        
        Args:
            filepath: 文件路径
            
        Returns:
            bool: 是否成功加载
        """
        try:
            path = Path(filepath)
            if not path.exists():
                logger.warning(f"状态文件不存在: {filepath}")
                return False
            
            with open(path, 'r', encoding='utf-8') as f:
                state_data = json.load(f)
            
            with self._lock:
                self._state = AppState(state_data['state'])
                self._metadata = state_data.get('metadata', {})
                self._history = [
                    StateChangeEvent.from_dict(e)
                    for e in state_data.get('history', [])
                ]
            
            logger.info(f"状态已恢复: {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"加载状态失败: {e}", exc_info=True)
            return False
    
    def reset(self):
        """重置状态管理器"""
        with self._lock:
            old_state = self._state
            self._state = AppState.IDLE
            self._metadata.clear()
            self._history.clear()
            
            event = StateChangeEvent(
                old_state=old_state,
                new_state=AppState.IDLE
            )
            logger.info("状态管理器已重置")
            self._notify_listeners(event)
    
    @property
    def stats(self) -> Dict[str, Any]:
        """获取状态统计信息"""
        return {
            'current_state': self._state.value,
            'history_length': len(self._history),
            'listeners': len(self._listeners),
            'state_duration': self.get_state_duration(),
            'metadata_keys': list(self._metadata.keys())
        }
