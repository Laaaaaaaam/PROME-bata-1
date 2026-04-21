import threading
from typing import Dict, List, Optional
from ..skills.bandit_models import BanditStat
from ..foundation.schemas import ExecutionLog, Hypothesis


class ContextRAM:
    """In-memory context storage for short-term memory"""
    
    def __init__(self, capacity: int = 100):
        self.capacity = capacity
        self._execution_logs: List[ExecutionLog] = []
        self._hypotheses: List[Hypothesis] = []
        self._log_index: Dict[str, ExecutionLog] = {}
        self._hypothesis_index: Dict[str, Hypothesis] = {}
        self._lock = threading.Lock()
        self._bandit_stats: Dict[str, BanditStat] = {}

    @property
    def execution_logs(self) -> List[ExecutionLog]:
        """Expose execution logs list for stats/external access"""
        with self._lock:
            return list(self._execution_logs)

    @property
    def hypotheses(self) -> List[Hypothesis]:
        """Expose hypotheses list for stats/external access"""
        with self._lock:
            return list(self._hypotheses)
    
    def add_execution_log(self, log: ExecutionLog) -> str:
        """Add an execution log to context"""
        with self._lock:
            if len(self._execution_logs) >= self.capacity:
                removed = self._execution_logs.pop(0)
                self._log_index.pop(str(removed.log_id), None)
            self._execution_logs.append(log)
            self._log_index[str(log.log_id)] = log
        return str(log.log_id)
    
    def add_hypothesis(self, hypothesis: Hypothesis) -> str:
        """Add a hypothesis to context"""
        with self._lock:
            self._hypotheses.append(hypothesis)
            self._hypothesis_index[str(hypothesis.hypothesis_id)] = hypothesis
        return str(hypothesis.hypothesis_id)
    
    def get_recent_execution_logs(self, limit: int = 10) -> List[ExecutionLog]:
        """Get most recent execution logs"""
        with self._lock:
            return list(self._execution_logs[-limit:])
    
    def get_hypotheses_by_status(self, status: Optional[str] = None) -> List[Hypothesis]:
        """Get hypotheses by status"""
        with self._lock:
            if status:
                return [h for h in self._hypotheses if h.status == status]
            return list(self._hypotheses)
    
    def clear(self) -> None:
        """Clear all context memories"""
        with self._lock:
            self._execution_logs.clear()
            self._hypotheses.clear()
            self._log_index.clear()
            self._hypothesis_index.clear()
    
    def get_execution_log_by_id(self, log_id: str) -> Optional[ExecutionLog]:
        """Get execution log by ID"""
        with self._lock:
            return self._log_index.get(log_id)
    
    def get_hypothesis_by_id(self, hypothesis_id: str) -> Optional[Hypothesis]:
        """Get hypothesis by ID"""
        with self._lock:
            return self._hypothesis_index.get(hypothesis_id)

    def store_bandit_stat(self, stat: BanditStat) -> str:
        """Store or update a BanditStat"""
        key = f"{stat.skill_id}@{stat.skill_version}"
        with self._lock:
            self._bandit_stats[key] = stat
        return key

    def retrieve_bandit_stat(self, key: str) -> Optional[BanditStat]:
        """Retrieve a BanditStat by key, returns a clone"""
        with self._lock:
            stat = self._bandit_stats.get(key)
            return stat.clone() if stat else None

    def retrieve_all_bandit_stats(self) -> Dict[str, BanditStat]:
        """Retrieve all BanditStats as a dict of clones"""
        with self._lock:
            return {k: v.clone() for k, v in self._bandit_stats.items()}

    def clear_bandit_stats(self) -> None:
        """Clear all BanditStats"""
        with self._lock:
            self._bandit_stats.clear()
