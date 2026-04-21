"""
性能监控模块
实现任务执行指标采集、分析和告警
"""
import time
import threading
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from collections import defaultdict, deque
from dataclasses import dataclass, field
import logging
import json

from .async_schemas import (
    AsyncTask, TaskStatus, PerformanceMetrics, ResourceMetrics
)

logger = logging.getLogger(__name__)


@dataclass
class MetricPoint:
    """指标数据点"""
    timestamp: datetime
    value: float
    tags: Dict[str, str] = field(default_factory=dict)


class MetricsCollector:
    """
    指标采集器
    采集和存储各类性能指标
    """
    
    def __init__(self, max_points: int = 10000):
        self.max_points = max_points
        
        self._counters: Dict[str, float] = defaultdict(float)
        self._gauges: Dict[str, float] = defaultdict(float)
        self._histograms: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self._timers: Dict[str, List[float]] = defaultdict(list)
        
        self._lock = threading.Lock()
        
        self._metrics_history: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=max_points)
        )
    
    def increment_counter(
        self,
        name: str,
        value: float = 1.0,
        tags: Optional[Dict[str, str]] = None
    ) -> None:
        """增加计数器"""
        with self._lock:
            self._counters[name] += value
            self._record_point(name, self._counters[name], "counter", tags)
    
    def set_gauge(
        self,
        name: str,
        value: float,
        tags: Optional[Dict[str, str]] = None
    ) -> None:
        """设置仪表值"""
        with self._lock:
            self._gauges[name] = value
            self._record_point(name, value, "gauge", tags)
    
    def record_histogram(
        self,
        name: str,
        value: float,
        tags: Optional[Dict[str, str]] = None
    ) -> None:
        """记录直方图值"""
        with self._lock:
            self._histograms[name].append(value)
            self._record_point(name, value, "histogram", tags)
    
    def start_timer(self, name: str) -> str:
        """开始计时"""
        timer_id = f"{name}_{time.time()}"
        self._timers[timer_id] = [time.time()]
        return timer_id
    
    def stop_timer(self, timer_id: str) -> float:
        """停止计时并返回耗时"""
        if timer_id in self._timers:
            elapsed = time.time() - self._timers[timer_id][0]
            del self._timers[timer_id]
            
            name = timer_id.rsplit('_', 1)[0]
            self.record_histogram(f"{name}.duration", elapsed)
            return elapsed
        return 0.0
    
    def _record_point(
        self,
        name: str,
        value: float,
        metric_type: str,
        tags: Optional[Dict[str, str]] = None
    ) -> None:
        """记录指标点"""
        point = MetricPoint(
            timestamp=datetime.utcnow(),
            value=value,
            tags=tags or {}
        )
        self._metrics_history[name].append({
            "timestamp": point.timestamp.isoformat(),
            "value": point.value,
            "type": metric_type,
            "tags": point.tags
        })
    
    def get_counter(self, name: str) -> float:
        """获取计数器值"""
        return self._counters.get(name, 0.0)
    
    def get_gauge(self, name: str) -> float:
        """获取仪表值"""
        return self._gauges.get(name, 0.0)
    
    def get_histogram_stats(self, name: str) -> Dict[str, float]:
        """获取直方图统计"""
        with self._lock:
            values = list(self._histograms.get(name, []))
            if not values:
                return {"min": 0, "max": 0, "avg": 0, "count": 0}
            
            return {
                "min": min(values),
                "max": max(values),
                "avg": sum(values) / len(values),
                "count": len(values),
                "p50": self._percentile(values, 50),
                "p90": self._percentile(values, 90),
                "p99": self._percentile(values, 99)
            }
    
    def _percentile(self, values: List[float], percentile: int) -> float:
        """计算百分位数"""
        if not values:
            return 0.0
        sorted_values = sorted(values)
        index = int(len(sorted_values) * percentile / 100)
        return sorted_values[min(index, len(sorted_values) - 1)]
    
    def get_metrics_history(
        self,
        name: str,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """获取指标历史"""
        with self._lock:
            return list(self._metrics_history.get(name, []))[-limit:]
    
    def get_all_counters(self) -> Dict[str, float]:
        """获取所有计数器"""
        return dict(self._counters)
    
    def get_all_gauges(self) -> Dict[str, float]:
        """获取所有仪表"""
        return dict(self._gauges)
    
    def reset(self) -> None:
        """重置所有指标"""
        with self._lock:
            self._counters.clear()
            self._gauges.clear()
            self._histograms.clear()
            self._metrics_history.clear()


class PerformanceMonitor:
    """
    性能监控器
    监控任务执行性能和系统资源
    """
    
    def __init__(
        self,
        collection_interval: float = 5.0,
        alert_thresholds: Optional[Dict[str, float]] = None
    ):
        self.collection_interval = collection_interval
        self.collector = MetricsCollector()
        
        self.alert_thresholds = alert_thresholds or {
            "task_failure_rate": 0.3,
            "avg_wait_time": 60.0,
            "avg_execution_time": 300.0,
            "queue_size": 500,
            "cpu_percent": 90.0,
            "memory_percent": 85.0
        }
        
        self._running = False
        self._monitor_thread: Optional[threading.Thread] = None
        
        self._task_metrics: Dict[str, Dict[str, Any]] = {}
        self._alerts: List[Dict[str, Any]] = []
        
        self._lock = threading.Lock()
        
        self._start_time = datetime.utcnow()
    
    def start(self) -> None:
        """启动监控"""
        self._running = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True
        )
        self._monitor_thread.start()
        logger.info("性能监控器已启动")
    
    def _monitor_loop(self) -> None:
        """监控循环"""
        while self._running:
            self._collect_system_metrics()
            self._check_alerts()
            time.sleep(self.collection_interval)
    
    def _collect_system_metrics(self) -> None:
        """采集系统指标"""
        try:
            import psutil
            
            cpu_percent = psutil.cpu_percent(interval=None)
            memory = psutil.virtual_memory()
            
            self.collector.set_gauge("system.cpu_percent", cpu_percent)
            self.collector.set_gauge("system.memory_percent", memory.percent)
            self.collector.set_gauge("system.memory_used_mb", memory.used / (1024 * 1024))
            
        except ImportError:
            logger.warning("psutil未安装，跳过系统指标采集")
    
    def record_task_submitted(self, task: AsyncTask) -> None:
        """记录任务提交"""
        with self._lock:
            self._task_metrics[str(task.task_id)] = {
                "task_id": str(task.task_id),
                "name": task.name,
                "priority": task.priority.name,
                "type": task.task_type.value,
                "submitted_at": datetime.utcnow().isoformat(),
                "status": "submitted"
            }
        
        self.collector.increment_counter("tasks.submitted")
        self.collector.increment_counter(f"tasks.submitted.{task.priority.name}")
    
    def record_task_started(self, task: AsyncTask) -> None:
        """记录任务开始"""
        wait_time = task.get_wait_time()
        
        with self._lock:
            if str(task.task_id) in self._task_metrics:
                self._task_metrics[str(task.task_id)]["started_at"] = datetime.utcnow().isoformat()
                self._task_metrics[str(task.task_id)]["wait_time"] = wait_time
                self._task_metrics[str(task.task_id)]["status"] = "running"
        
        self.collector.increment_counter("tasks.started")
        self.collector.record_histogram("tasks.wait_time", wait_time)
    
    def record_task_completed(self, task: AsyncTask) -> None:
        """记录任务完成"""
        execution_time = task.get_execution_time()
        
        with self._lock:
            if str(task.task_id) in self._task_metrics:
                self._task_metrics[str(task.task_id)]["completed_at"] = datetime.utcnow().isoformat()
                self._task_metrics[str(task.task_id)]["execution_time"] = execution_time
                self._task_metrics[str(task.task_id)]["status"] = "completed"
        
        self.collector.increment_counter("tasks.completed")
        self.collector.increment_counter(f"tasks.completed.{task.priority.name}")
        self.collector.record_histogram("tasks.execution_time", execution_time)
        self.collector.record_histogram(
            f"tasks.execution_time.{task.task_type.value}",
            execution_time
        )
    
    def record_task_failed(self, task: AsyncTask, error: str) -> None:
        """记录任务失败"""
        with self._lock:
            if str(task.task_id) in self._task_metrics:
                self._task_metrics[str(task.task_id)]["failed_at"] = datetime.utcnow().isoformat()
                self._task_metrics[str(task.task_id)]["error"] = error
                self._task_metrics[str(task.task_id)]["status"] = "failed"
        
        self.collector.increment_counter("tasks.failed")
        self.collector.increment_counter(f"tasks.failed.{task.priority.name}")
    
    def record_task_retried(self, task: AsyncTask) -> None:
        """记录任务重试"""
        with self._lock:
            if str(task.task_id) in self._task_metrics:
                self._task_metrics[str(task.task_id)]["retry_count"] = task.retry_count
                self._task_metrics[str(task.task_id)]["status"] = "retrying"
        
        self.collector.increment_counter("tasks.retried")
    
    def update_queue_metrics(self, queue_size: int, waiting_count: int) -> None:
        """更新队列指标"""
        self.collector.set_gauge("queue.size", queue_size)
        self.collector.set_gauge("queue.waiting_tasks", waiting_count)
    
    def update_concurrent_tasks(self, count: int) -> None:
        """更新并发任务数"""
        self.collector.set_gauge("concurrent_tasks", count)
    
    def _check_alerts(self) -> None:
        """检查告警条件"""
        alerts = []
        
        failure_rate = self.get_failure_rate()
        if failure_rate > self.alert_thresholds["task_failure_rate"]:
            alerts.append({
                "type": "high_failure_rate",
                "message": f"任务失败率过高: {failure_rate:.2%}",
                "value": failure_rate,
                "threshold": self.alert_thresholds["task_failure_rate"],
                "timestamp": datetime.utcnow().isoformat()
            })
        
        avg_wait = self.collector.get_histogram_stats("tasks.wait_time").get("avg", 0)
        if avg_wait > self.alert_thresholds["avg_wait_time"]:
            alerts.append({
                "type": "high_wait_time",
                "message": f"平均等待时间过长: {avg_wait:.2f}s",
                "value": avg_wait,
                "threshold": self.alert_thresholds["avg_wait_time"],
                "timestamp": datetime.utcnow().isoformat()
            })
        
        queue_size = self.collector.get_gauge("queue.size")
        if queue_size > self.alert_thresholds["queue_size"]:
            alerts.append({
                "type": "high_queue_size",
                "message": f"队列大小过高: {int(queue_size)}",
                "value": queue_size,
                "threshold": self.alert_thresholds["queue_size"],
                "timestamp": datetime.utcnow().isoformat()
            })
        
        if alerts:
            with self._lock:
                self._alerts.extend(alerts)
                self._alerts = self._alerts[-100:]
            
            for alert in alerts:
                logger.warning(f"性能告警: {alert['message']}")
    
    def get_failure_rate(self) -> float:
        """获取任务失败率"""
        completed = self.collector.get_counter("tasks.completed")
        failed = self.collector.get_counter("tasks.failed")
        total = completed + failed
        
        if total == 0:
            return 0.0
        return failed / total
    
    def get_throughput(self, window_seconds: int = 60) -> float:
        """获取吞吐量（任务/分钟）"""
        completed = self.collector.get_counter("tasks.completed")
        elapsed = (datetime.utcnow() - self._start_time).total_seconds()
        
        if elapsed == 0:
            return 0.0
        
        return (completed / elapsed) * 60
    
    def get_performance_metrics(self) -> PerformanceMetrics:
        """获取性能指标汇总"""
        wait_stats = self.collector.get_histogram_stats("tasks.wait_time")
        exec_stats = self.collector.get_histogram_stats("tasks.execution_time")
        
        return PerformanceMetrics(
            total_tasks_submitted=int(self.collector.get_counter("tasks.submitted")),
            total_tasks_completed=int(self.collector.get_counter("tasks.completed")),
            total_tasks_failed=int(self.collector.get_counter("tasks.failed")),
            total_tasks_cancelled=int(self.collector.get_counter("tasks.cancelled")),
            avg_wait_time=wait_stats.get("avg", 0.0),
            avg_execution_time=exec_stats.get("avg", 0.0),
            throughput_per_minute=self.get_throughput(),
            success_rate=1.0 - self.get_failure_rate(),
            current_concurrent_tasks=int(self.collector.get_gauge("concurrent_tasks")),
            timestamp=datetime.utcnow()
        )
    
    def get_alerts(self, limit: int = 50) -> List[Dict[str, Any]]:
        """获取告警列表"""
        with self._lock:
            return self._alerts[-limit:]
    
    def get_task_metrics(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务指标"""
        with self._lock:
            return self._task_metrics.get(task_id)
    
    def get_all_task_metrics(self) -> Dict[str, Dict[str, Any]]:
        """获取所有任务指标"""
        with self._lock:
            return dict(self._task_metrics)
    
    def get_summary(self) -> Dict[str, Any]:
        """获取监控摘要"""
        return {
            "uptime_seconds": (datetime.utcnow() - self._start_time).total_seconds(),
            "performance_metrics": self.get_performance_metrics().model_dump(),
            "histogram_stats": {
                "wait_time": self.collector.get_histogram_stats("tasks.wait_time"),
                "execution_time": self.collector.get_histogram_stats("tasks.execution_time")
            },
            "current_gauges": self.collector.get_all_gauges(),
            "total_counters": self.collector.get_all_counters(),
            "recent_alerts": self.get_alerts(10)
        }
    
    def stop(self) -> None:
        """停止监控"""
        self._running = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)
        logger.info("性能监控器已停止")
    
    def reset(self) -> None:
        """重置监控数据"""
        with self._lock:
            self._task_metrics.clear()
            self._alerts.clear()
        self.collector.reset()
        self._start_time = datetime.utcnow()


def get_performance_monitor() -> PerformanceMonitor:
    """获取性能监控器单例"""
    return PerformanceMonitor()
