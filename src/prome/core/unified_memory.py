import json
import logging
from typing import Any, Dict, List, Optional

from ..foundation.schemas import ExecutionLog, State, Hypothesis
from ..skills.bandit_models import BanditStat
from .protocols import MemoryProtocol, StateManagerProtocol

logger = logging.getLogger(__name__)


class UnifiedMemorySystem:
    """
    统一记忆系统

    合并 MemoryManagerImpl (短期+向量+图谱) 和 StateManager (任务状态+检查点)，
    提供统一的记忆接口，打破数据孤岛。

    依赖抽象协议 (MemoryProtocol, StateManagerProtocol)，
    不直接依赖具体实现类，符合依赖倒置原则。

    三层记忆架构:
    - L1 短期记忆 (ContextRAM): 快速存取最近的执行日志和假设
    - L2 语义记忆 (VectorDB): 基于向量相似度的检索
    - L3 关系记忆 (GraphDB): 基于图结构的关系追踪

    事件驱动写入:
    - store_log/store_hypothesis 写入成功后通过 EventBus 发布事件
    - 订阅者（ChromaDB/Neo4j）异步消费事件完成持久化
    - 失败时事件保留在 outbox 表，由心跳检查重试
    """

    def __init__(
        self,
        core_memory: Optional[MemoryProtocol] = None,
        state_manager: Optional[StateManagerProtocol] = None,
        event_bus=None,
    ):
        self._core = core_memory
        self._state_manager = state_manager
        self._event_bus = event_bus

    def _ensure_core(self) -> MemoryProtocol:
        if self._core is None:
            from ..memory.manager import MemoryManagerImpl
            self._core = MemoryManagerImpl()
        return self._core

    def _publish_event(self, event_type: str, data: Dict[str, Any]) -> None:
        if self._event_bus is not None:
            try:
                self._event_bus.publish_nowait(event_type, data)
            except Exception as e:
                logger.warning(f"发布事件 {event_type} 失败: {e}")

    @property
    def core(self) -> MemoryProtocol:
        return self._ensure_core()

    @property
    def state_manager(self) -> Optional[StateManagerProtocol]:
        return self._state_manager

    @state_manager.setter
    def state_manager(self, value: StateManagerProtocol) -> None:
        self._state_manager = value

    def store_log(self, log: ExecutionLog) -> None:
        """存储执行日志到三层记忆，并通过EventBus发布事件"""
        self._ensure_core().store_log(log)
        self._publish_event("log.stored", {
            "log_id": str(log.log_id),
            "success": log.success,
            "skill_name": log.action.skill_name if hasattr(log, 'action') else "",
        })

    def retrieve_context(self, current_state: State, top_k: int = 5) -> Dict[str, Any]:
        """综合召回上下文"""
        return self._ensure_core().retrieve_context(current_state, top_k)

    def store_hypothesis(self, hypothesis: Hypothesis) -> str:
        """存储假设，并通过EventBus发布事件"""
        result = self._ensure_core().store_hypothesis(hypothesis)
        self._publish_event("hypothesis.stored", {
            "hypothesis_id": str(hypothesis.hypothesis_id),
            "status": hypothesis.status,
        })
        return result

    def store_error_case(self, log: ExecutionLog) -> str:
        """存储错误案例"""
        core = self._ensure_core()
        if hasattr(core, 'vector_db') and core.vector_db is not None:
            if hasattr(core.vector_db, 'store_error_case'):
                return core.vector_db.store_error_case(log)
        if hasattr(core, 'store_error_case'):
            return core.store_error_case(log)
        return ""

    def store_success_case(self, log: ExecutionLog) -> str:
        """存储成功案例"""
        core = self._ensure_core()
        if hasattr(core, 'vector_db') and core.vector_db is not None:
            if hasattr(core.vector_db, 'store_success_case'):
                return core.vector_db.store_success_case(log)
        if hasattr(core, 'store_success_case'):
            return core.store_success_case(log)
        return ""

    def retrieve_similar_errors(
        self,
        error_description: str,
        skill_name: Optional[str] = None,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """检索相似错误"""
        core = self._ensure_core()
        if hasattr(core, 'vector_db') and core.vector_db is not None:
            if hasattr(core.vector_db, 'retrieve_similar_errors'):
                return core.vector_db.retrieve_similar_errors(error_description, skill_name, limit)
        return []

    def retrieve_successful_solutions(
        self,
        skill_name: str,
        limit: int = 3,
    ) -> List[Dict[str, Any]]:
        """检索成功解决方案"""
        core = self._ensure_core()
        if hasattr(core, 'vector_db') and core.vector_db is not None:
            if hasattr(core.vector_db, 'retrieve_successful_solutions'):
                return core.vector_db.retrieve_successful_solutions(skill_name, limit)
        return []

    def get_error_statistics(self) -> Dict[str, Any]:
        """获取错误统计"""
        core = self._ensure_core()
        if hasattr(core, 'vector_db') and core.vector_db is not None:
            if hasattr(core.vector_db, 'get_error_statistics'):
                return core.vector_db.get_error_statistics()
        return {}

    def retrieve_hypotheses(self, status: Optional[str] = None) -> List[Hypothesis]:
        """检索假设"""
        return self._ensure_core().retrieve_hypotheses(status)

    def update_hypothesis_status(self, hypothesis_id: str, status: str) -> bool:
        """更新假设状态"""
        return self._ensure_core().update_hypothesis_status(hypothesis_id, status)

    def query_graph_attribution(self, error_pattern: str) -> Dict[str, Any]:
        """图谱归因查询"""
        return self._ensure_core().query_graph_attribution(error_pattern)

    def get_short_term_memory(self, limit: int = 10) -> List[ExecutionLog]:
        """获取短期记忆（最近的执行日志）"""
        core = self._ensure_core()
        if hasattr(core, 'context'):
            return core.context.get_recent_execution_logs(limit)
        if hasattr(core, 'get_recent_execution_logs'):
            return core.get_recent_execution_logs(limit)
        return []

    def get_long_term_memory(self, query: str, limit: int = 10) -> List[str]:
        """获取长期记忆（向量相似度检索）"""
        core = self._ensure_core()
        if hasattr(core, 'vector_db') and core.vector_db is not None:
            return core.vector_db.retrieve_similar(query, limit)
        if hasattr(core, 'retrieve_similar'):
            return core.retrieve_similar(query, limit)
        return []

    def store_execution_log(self, log: ExecutionLog) -> str:
        """存储执行日志（兼容接口）"""
        return self._ensure_core().store_execution_log(log)

    def retrieve_execution_logs(self, query: str, limit: int = 10) -> List[ExecutionLog]:
        """检索执行日志（兼容接口）"""
        return self._ensure_core().retrieve_execution_logs(query, limit)

    def store_state(self, task_id: str, state: Any) -> None:
        """存储任务执行状态"""
        if self._state_manager is not None:
            self._state_manager.update_state(task_id, **state if isinstance(state, dict) else {})

    def get_state(self, task_id: str) -> Optional[Any]:
        """获取任务执行状态"""
        if self._state_manager is not None:
            return self._state_manager.get_state(task_id)
        return None

    def save_checkpoint(self, task_id: str) -> bool:
        """保存检查点"""
        if self._state_manager is not None:
            try:
                self._state_manager.save_checkpoint(task_id)
                return True
            except Exception as e:
                logger.error(f"保存检查点失败: {e}")
        return False

    def load_checkpoint(self, task_id: str) -> Optional[Any]:
        """加载检查点"""
        if self._state_manager is not None:
            try:
                return self._state_manager.load_checkpoint(task_id)
            except Exception as e:
                logger.error(f"加载检查点失败: {e}")
        return None

    def get_memory_stats(self) -> Dict[str, Any]:
        """获取记忆系统统计信息"""
        core = self._ensure_core()
        stats: Dict[str, Any] = {}

        if hasattr(core, 'get_memory_stats'):
            stats = core.get_memory_stats()
        else:
            if hasattr(core, 'context'):
                ctx = core.context
                stats["short_term"] = {
                    "execution_logs": len(ctx.execution_logs) if hasattr(ctx, 'execution_logs') else 0,
                    "hypotheses": len(ctx.hypotheses) if hasattr(ctx, 'hypotheses') else 0,
                    "capacity": ctx.capacity if hasattr(ctx, 'capacity') else 0,
                }

            if hasattr(core, 'vector_db'):
                stats["vector_db"] = {
                    "enabled": core.vector_db.enabled if core.vector_db and hasattr(core.vector_db, 'enabled') else False,
                }

            if hasattr(core, 'graph_db'):
                stats["graph_db"] = {
                    "enabled": core.graph_db.enabled if core.graph_db and hasattr(core.graph_db, 'enabled') else False,
                }

        if self._state_manager is not None:
            if hasattr(self._state_manager, 'get_tracked_task_count'):
                stats["state_manager"] = {
                    "tracked_tasks": self._state_manager.get_tracked_task_count(),
                }
            elif hasattr(self._state_manager, '_states'):
                stats["state_manager"] = {
                    "tracked_tasks": len(self._state_manager._states),
                }

        return stats

    def store_bandit_stat(self, stat: BanditStat) -> str:
        """存储 Bandit 统计"""
        return self.core.store_bandit_stat(stat)

    def retrieve_bandit_stat(self, key: str) -> Optional[BanditStat]:
        """检索 Bandit 统计"""
        return self.core.retrieve_bandit_stat(key)

    def retrieve_skill_evaluation(self, skill_id: str, version: str) -> Optional[dict]:
        """检索 SkillEvaluator 评估结果（UCB prior 来源）"""
        return self.core.retrieve_skill_evaluation(skill_id, version)

    def clear_short_term_memory(self) -> None:
        """清空短期记忆"""
        core = self._ensure_core()
        if hasattr(core, 'context') and hasattr(core.context, 'clear'):
            core.context.clear()

    def query_count_by_type(self, log_type: str) -> int:
        """
        按类型查询日志数量
        
        Args:
            log_type: 日志类型，支持 "errors", "successes", "logs", "hypotheses"
        
        Returns:
            对应类型的日志数量
        """
        core = self._ensure_core()
        
        if log_type == "errors":
            if hasattr(core, 'vector_db') and core.vector_db is not None:
                if hasattr(core.vector_db, 'get_error_statistics'):
                    stats = core.vector_db.get_error_statistics()
                    return stats.get("total", 0)
            # 尝试通过检索判断
            return 0
        
        if log_type == "successes":
            if hasattr(core, 'vector_db') and core.vector_db is not None:
                if hasattr(core.vector_db, 'get_success_statistics'):
                    stats = core.vector_db.get_success_statistics()
                    return stats.get("total", 0)
            return 0
        
        if log_type == "hypotheses":
            if hasattr(core, 'context') and hasattr(core.context, 'hypotheses'):
                return len(core.context.hypotheses)
            if hasattr(core, 'retrieve_hypotheses'):
                return len(core.retrieve_hypotheses())
            return 0
        
        # 默认返回执行日志总数
        if hasattr(core, 'context') and hasattr(core.context, 'execution_logs'):
            return len(core.context.execution_logs)
        if hasattr(core, 'get_memory_stats'):
            stats = core.get_memory_stats()
            return stats.get("total_logs", 0)
        return 0
