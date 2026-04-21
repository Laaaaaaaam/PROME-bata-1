"""
执行日志器

记录任务执行过程中的详细日志
"""

import json
import os
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID
import logging
import threading

from ..core.types import LogEntry
from ..core.config import AgentConfig

logger = logging.getLogger(__name__)


class ExecutionLogger:
    """执行日志器"""
    
    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        max_memory_entries: int = 1000,
    ):
        self.config = config or AgentConfig()
        self.max_memory_entries = max_memory_entries
        
        self._logs: Dict[str, deque] = {}
        self._all_logs: deque = deque(maxlen=max_memory_entries)
        
        self._log_dir: Optional[Path] = None
        self._file_handles: Dict[str, Any] = {}
        self._lock = threading.RLock()
        
        self._init_log_dir()
    
    def _init_log_dir(self) -> None:
        log_dir = self.config.logging.log_dir
        
        if log_dir:
            self._log_dir = Path(log_dir)
            self._log_dir.mkdir(parents=True, exist_ok=True)
    
    def log(
        self,
        task_id: UUID,
        level: str,
        source: str,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> LogEntry:
        entry = LogEntry(
            level=level.upper(),
            source=source,
            message=message,
            details=details or {},
        )
        
        task_id_str = str(task_id)
        
        with self._lock:
            if task_id_str not in self._logs:
                self._logs[task_id_str] = deque(maxlen=self.max_memory_entries)
            
            self._logs[task_id_str].append(entry)
            self._all_logs.append((task_id_str, entry))
        
        self._write_to_file(task_id_str, entry)
        
        log_method = getattr(logger, level.lower(), logger.info)
        log_method(f"[{task_id_str[:8]}] [{source}] {message}")
        
        return entry
    
    def info(self, task_id: UUID, source: str, message: str, **kwargs) -> LogEntry:
        return self.log(task_id, "INFO", source, message, kwargs)
    
    def warning(self, task_id: UUID, source: str, message: str, **kwargs) -> LogEntry:
        return self.log(task_id, "WARNING", source, message, kwargs)
    
    def error(self, task_id: UUID, source: str, message: str, **kwargs) -> LogEntry:
        return self.log(task_id, "ERROR", source, message, kwargs)
    
    def debug(self, task_id: UUID, source: str, message: str, **kwargs) -> LogEntry:
        return self.log(task_id, "DEBUG", source, message, kwargs)
    
    def _write_to_file(self, task_id: str, entry: LogEntry) -> None:
        if self._log_dir is None:
            return
        
        try:
            log_file = self._log_dir / f"{task_id}.jsonl"
            
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry.to_dict(), ensure_ascii=False) + '\n')
                
        except Exception as e:
            logger.warning(f"写入日志文件失败: {e}")
    
    def get_logs(
        self,
        task_id: UUID,
        level: Optional[str] = None,
        limit: int = 100,
    ) -> List[LogEntry]:
        task_id_str = str(task_id)
        
        with self._lock:
            logs = self._logs.get(task_id_str, deque())
            
            if level:
                logs = [e for e in logs if e.level == level.upper()]
            
            return list(logs)[-limit:]
    
    def get_all_logs(
        self,
        level: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            logs = list(self._all_logs)
            
            if level:
                logs = [(tid, e) for tid, e in logs if e.level == level.upper()]
            
            return [
                {"task_id": tid, **e.to_dict()}
                for tid, e in logs[-limit:]
            ]
    
    def search_logs(
        self,
        query: str,
        task_id: Optional[UUID] = None,
    ) -> List[Dict[str, Any]]:
        results = []
        query_lower = query.lower()
        
        with self._lock:
            if task_id:
                logs = [(str(task_id), e) for e in self._logs.get(str(task_id), deque())]
            else:
                logs = list(self._all_logs)
            
            for tid, entry in logs:
                if (query_lower in entry.message.lower() or
                    query_lower in entry.source.lower() or
                    any(query_lower in str(v).lower() for v in entry.details.values())):
                    results.append({"task_id": tid, **entry.to_dict()})
        
        return results
    
    def export_logs(
        self,
        task_id: UUID,
        filepath: str,
        format: str = "json",
    ) -> bool:
        logs = self.get_logs(task_id, limit=10000)
        
        if not logs:
            return False
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                if format == "json":
                    json.dump([e.to_dict() for e in logs], f, indent=2, ensure_ascii=False)
                elif format == "jsonl":
                    for entry in logs:
                        f.write(json.dumps(entry.to_dict(), ensure_ascii=False) + '\n')
                else:
                    for entry in logs:
                        f.write(f"[{entry.timestamp}] [{entry.level}] [{entry.source}] {entry.message}\n")
            
            return True
            
        except Exception as e:
            logger.error(f"导出日志失败: {e}")
            return False
    
    def clear_logs(self, task_id: UUID) -> None:
        task_id_str = str(task_id)
        
        with self._lock:
            if task_id_str in self._logs:
                del self._logs[task_id_str]
            
            self._all_logs = deque(
                (tid, e) for tid, e in self._all_logs
                if tid != task_id_str
            )
    
    def clear_all(self) -> None:
        with self._lock:
            self._logs.clear()
            self._all_logs.clear()
    
    def get_statistics(self, task_id: Optional[UUID] = None) -> Dict[str, Any]:
        stats = {
            "total_entries": 0,
            "by_level": {},
            "by_source": {},
        }
        
        with self._lock:
            if task_id:
                logs = [e for e in self._logs.get(str(task_id), deque())]
            else:
                logs = [e for _, e in self._all_logs]
            
            stats["total_entries"] = len(logs)
            
            for entry in logs:
                stats["by_level"][entry.level] = stats["by_level"].get(entry.level, 0) + 1
                stats["by_source"][entry.source] = stats["by_source"].get(entry.source, 0) + 1
        
        return stats
