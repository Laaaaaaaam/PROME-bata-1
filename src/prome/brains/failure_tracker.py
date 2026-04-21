"""
失败追踪器模块
追踪任务失败次数，记录失败原因，提供失败统计分析
"""
import logging
import threading
from typing import Any, Dict, List, Optional
from datetime import datetime
from collections import defaultdict

logger = logging.getLogger(__name__)


class FailureTracker:
    """
    失败追踪器
    
    追踪每个任务的失败次数，记录失败原因，提供失败统计分析
    实现"事不过三"原则：失败 3 次自动触发学习
    """

    def __init__(self, memory: Optional[Any] = None):
        self.memory = memory
        self._failure_counts: Dict[str, int] = defaultdict(int)
        self._failure_reasons: Dict[str, List[str]] = defaultdict(list)
        self._failure_timestamps: Dict[str, List[datetime]] = defaultdict(list)
        self._success_tasks: set = set()
        self._lock = threading.Lock()
        logger.info("失败追踪器初始化完成")

    def record_failure(self, task_id: str, reason: str,
                       metadata: Optional[Dict[str, Any]] = None) -> int:
        with self._lock:
            self._failure_counts[task_id] += 1
            failure_count = self._failure_counts[task_id]
            self._failure_reasons[task_id].append(reason)
            self._failure_timestamps[task_id].append(datetime.now())
        if self.memory and hasattr(self.memory, 'store_failure'):
            try:
                self.memory.store_failure({
                    'task_id': task_id, 'reason': reason,
                    'failure_count': failure_count,
                    'timestamp': datetime.now().isoformat(),
                    'metadata': metadata or {}
                })
            except Exception as e:
                logger.warning(f"存储失败记录到记忆系统时出错：{e}")
        logger.info(f"任务 {task_id} 失败记录：次数={failure_count}, 原因={reason}")
        return failure_count

    def record_success(self, task_id: str) -> None:
        with self._lock:
            self._failure_counts.pop(task_id, None)
            self._failure_reasons.pop(task_id, None)
            self._failure_timestamps.pop(task_id, None)
            self._success_tasks.add(task_id)
        logger.info(f"任务 {task_id} 成功记录，失败计数已重置")

    def get_count(self, task_id: str) -> int:
        with self._lock:
            return self._failure_counts.get(task_id, 0)

    def get_reasons(self, task_id: str) -> List[str]:
        with self._lock:
            return list(self._failure_reasons.get(task_id, []))

    def get_timestamps(self, task_id: str) -> List[datetime]:
        with self._lock:
            return list(self._failure_timestamps.get(task_id, []))

    def has_failed(self, task_id: str) -> bool:
        with self._lock:
            return task_id in self._failure_counts and self._failure_counts[task_id] > 0

    def should_trigger_learning(self, task_id: str, threshold: int = 3) -> bool:
        failure_count = self.get_count(task_id)
        should_trigger = failure_count >= threshold
        if should_trigger:
            logger.info(f"任务 {task_id} 失败{failure_count}次，达到阈值{threshold}，触发学习")
        return should_trigger

    def get_failure_patterns(self, task_id: str) -> Dict[str, Any]:
        reasons = self.get_reasons(task_id)
        timestamps = self.get_timestamps(task_id)
        if not reasons:
            return {'task_id': task_id, 'has_failures': False, 'failure_count': 0,
                    'common_reasons': [], 'failure_frequency': None, 'time_span_minutes': None}
        reason_counts = defaultdict(int)
        for reason in reasons:
            reason_counts[reason] += 1
        common_reasons = sorted(reason_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        time_span_minutes = None
        if len(timestamps) >= 2:
            time_span_minutes = (timestamps[-1] - timestamps[0]).total_seconds() / 60
        return {'task_id': task_id, 'has_failures': True, 'failure_count': len(reasons),
                'common_reasons': [{'reason': r, 'count': c} for r, c in common_reasons],
                'failure_frequency': len(reasons), 'time_span_minutes': time_span_minutes}

    def get_statistics(self) -> Dict[str, Any]:
        with self._lock:
            total_failures = sum(self._failure_counts.values())
            total_tasks = len(self._failure_counts)
            total_successes = len(self._success_tasks)
            all_reasons = []
            for reasons in self._failure_reasons.values():
                all_reasons.extend(reasons)
        avg_failures = total_failures / total_tasks if total_tasks > 0 else 0
        reason_distribution = defaultdict(int)
        for reason in all_reasons:
            reason_distribution[reason] += 1
        top_reasons = sorted(reason_distribution.items(), key=lambda x: x[1], reverse=True)[:5]
        return {
            'total_failures': total_failures, 'total_failed_tasks': total_tasks,
            'total_successes': total_successes, 'average_failures_per_task': avg_failures,
            'top_failure_reasons': [{'reason': r, 'count': c} for r, c in top_reasons]
        }

    def get_failure_trend(self, task_id: str) -> Dict[str, Any]:
        timestamps = self.get_timestamps(task_id)
        if len(timestamps) < 3:
            return {"task_id": task_id, "has_trend": False, "trend_direction": "unknown", "acceleration": 0.0}
        intervals = [(timestamps[i] - timestamps[i-1]).total_seconds() for i in range(1, len(timestamps))]
        if len(intervals) < 2:
            return {"task_id": task_id, "has_trend": False, "trend_direction": "unknown", "acceleration": 0.0}
        mid = len(intervals) // 2
        avg_first_half = sum(intervals[:mid]) / mid
        avg_second_half = sum(intervals[mid:]) / (len(intervals) - mid)
        if avg_first_half == 0:
            acceleration = 0.0
        else:
            acceleration = (avg_first_half - avg_second_half) / avg_first_half
        if acceleration > 0.3:
            direction = "accelerating"
        elif acceleration < -0.3:
            direction = "decelerating"
        else:
            direction = "stable"
        return {
            "task_id": task_id, "has_trend": True, "trend_direction": direction,
            "acceleration": acceleration, "avg_interval_seconds": sum(intervals) / len(intervals)
        }

    def get_capability_boundary_hints(self) -> List[Dict[str, Any]]:
        boundaries = []
        with self._lock:
            for task_id, count in self._failure_counts.items():
                if count >= 3:
                    reasons = list(self._failure_reasons.get(task_id, []))[:3]
                    boundaries.append({
                        "task_id": task_id, "failure_count": count,
                        "common_reasons": reasons, "is_likely_boundary": count >= 5
                    })
        for b in boundaries:
            b["trend"] = self.get_failure_trend(b["task_id"]).get("trend_direction", "unknown")
            b["is_likely_boundary"] = b["is_likely_boundary"] or b["trend"] == "accelerating"
        boundaries.sort(key=lambda x: x["failure_count"], reverse=True)
        return boundaries

    def reset(self) -> None:
        with self._lock:
            self._failure_counts.clear()
            self._failure_reasons.clear()
            self._failure_timestamps.clear()
            self._success_tasks.clear()
        logger.info("失败追踪器已重置")
