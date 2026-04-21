"""
结果可视化器

提供执行结果的可视化展示
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
import logging

from ..core.types import (
    ExecutionResult,
    ExecutionState,
    OperationPlan,
    OperationStep,
    ProgressInfo,
    StepStatus,
    TaskStatus,
)

logger = logging.getLogger(__name__)


class ResultVisualizer:
    """结果可视化器"""
    
    @staticmethod
    def progress_bar(
        progress: ProgressInfo,
        width: int = 40,
        show_percent: bool = True,
    ) -> str:
        if progress.total == 0:
            filled = 0
        else:
            filled = int(width * progress.current / progress.total)
        
        bar = '█' * filled + '░' * (width - filled)
        
        result = f"[{bar}]"
        
        if show_percent:
            result += f" {progress.percent:.1f}%"
        
        result += f" ({progress.current}/{progress.total})"
        
        if progress.eta_seconds > 0:
            result += f" ETA: {progress.eta_seconds:.0f}s"
        
        return result
    
    @staticmethod
    def status_indicator(status: TaskStatus) -> str:
        indicators = {
            TaskStatus.PENDING: "⏳ 等待中",
            TaskStatus.RUNNING: "🔄 执行中",
            TaskStatus.PAUSED: "⏸️ 已暂停",
            TaskStatus.COMPLETED: "✅ 已完成",
            TaskStatus.FAILED: "❌ 已失败",
            TaskStatus.CANCELLED: "🚫 已取消",
        }
        return indicators.get(status, "❓ 未知")
    
    @staticmethod
    def step_timeline(steps: List[OperationStep]) -> str:
        lines = []
        lines.append("执行时间线:")
        lines.append("")
        
        for step in steps:
            if step.status == StepStatus.SUCCESS:
                icon = "✅"
            elif step.status == StepStatus.FAILED:
                icon = "❌"
            elif step.status == StepStatus.RUNNING:
                icon = "🔄"
            elif step.status == StepStatus.SKIPPED:
                icon = "⏭️"
            else:
                icon = "⏳"
            
            line = f"  {icon} [{step.step_id}] {step.operation}"
            
            if step.started_at:
                time_str = step.started_at.strftime("%H:%M:%S")
                line += f" ({time_str})"
            
            lines.append(line)
            
            if step.error_message:
                lines.append(f"      ⚠️ {step.error_message}")
        
        return "\n".join(lines)
    
    @staticmethod
    def execution_flow(
        plan: OperationPlan,
        current_step: int = 0,
    ) -> str:
        lines = []
        lines.append("执行流程图:")
        lines.append("")
        
        for i, step in enumerate(plan.steps):
            if i < current_step:
                if step.status == StepStatus.SUCCESS:
                    prefix = "  ✅ ──"
                else:
                    prefix = "  ❌ ──"
            elif i == current_step:
                prefix = "  🔄 ──"
            else:
                prefix = "  ⏳ ──"
            
            lines.append(f"{prefix} {step.operation}")
            
            if i < len(plan.steps) - 1:
                if i < current_step:
                    lines.append("  │")
                else:
                    lines.append("  │")
        
        return "\n".join(lines)
    
    @staticmethod
    def metrics_chart(metrics: Dict[str, Any]) -> str:
        lines = []
        lines.append("执行指标:")
        lines.append("")
        
        for key, value in metrics.items():
            if isinstance(value, (int, float)):
                if key.endswith('_percent') or key.endswith('_rate'):
                    bar_width = int(value / 2)
                    bar = '▓' * bar_width + '░' * (50 - bar_width)
                    lines.append(f"  {key}:")
                    lines.append(f"  [{bar}] {value:.1f}%")
                else:
                    lines.append(f"  {key}: {value}")
            elif isinstance(value, dict):
                lines.append(f"  {key}:")
                for k, v in value.items():
                    lines.append(f"    - {k}: {v}")
            else:
                lines.append(f"  {key}: {value}")
        
        return "\n".join(lines)
    
    @staticmethod
    def error_summary(
        errors: List[Dict[str, Any]],
        max_display: int = 5,
    ) -> str:
        if not errors:
            return "无错误"
        
        lines = []
        lines.append(f"错误摘要 (共 {len(errors)} 个):")
        lines.append("")
        
        for i, error in enumerate(errors[:max_display]):
            lines.append(f"  {i+1}. {error.get('message', '未知错误')}")
            if 'details' in error:
                for key, value in error['details'].items():
                    lines.append(f"     - {key}: {value}")
        
        if len(errors) > max_display:
            lines.append(f"  ... 还有 {len(errors) - max_display} 个错误")
        
        return "\n".join(lines)
    
    @staticmethod
    def comparison_table(
        data: List[Dict[str, Any]],
        columns: List[str],
    ) -> str:
        if not data:
            return "无数据"
        
        col_widths = {}
        for col in columns:
            max_width = len(col)
            for row in data:
                value = str(row.get(col, ""))
                max_width = max(max_width, len(value))
            col_widths[col] = min(max_width, 30)
        
        header = " | ".join(col.ljust(col_widths[col]) for col in columns)
        separator = "-+-".join("-" * col_widths[col] for col in columns)
        
        lines = [header, separator]
        
        for row in data:
            line = " | ".join(
                str(row.get(col, "")).ljust(col_widths[col])[:col_widths[col]]
                for col in columns
            )
            lines.append(line)
        
        return "\n".join(lines)
    
    @staticmethod
    def ascii_chart(
        data: List[float],
        width: int = 50,
        height: int = 10,
        title: str = "",
    ) -> str:
        if not data:
            return "无数据"
        
        lines = []
        
        if title:
            lines.append(title)
            lines.append("")
        
        min_val = min(data)
        max_val = max(data)
        
        if max_val == min_val:
            max_val = min_val + 1
        
        normalized = [(v - min_val) / (max_val - min_val) for v in data]
        
        step = max(1, len(data) // width)
        sampled = normalized[::step][:width]
        
        for row in range(height, 0, -1):
            threshold = row / height
            line = ""
            for val in sampled:
                if val >= threshold:
                    line += "█"
                elif val >= threshold - 0.1:
                    line += "▄"
                else:
                    line += " "
            lines.append(f"{min_val + (max_val - min_val) * row / height:6.1f} |{line}")
        
        lines.append("       " + "─" * len(sampled))
        
        return "\n".join(lines)
    
    @staticmethod
    def summary_box(
        title: str,
        content: Dict[str, Any],
        width: int = 50,
    ) -> str:
        lines = []
        
        lines.append("┌" + "─" * (width - 2) + "┐")
        
        title_line = f"│ {title}"
        title_line += " " * (width - len(title_line) - 1) + "│"
        lines.append(title_line)
        
        lines.append("├" + "─" * (width - 2) + "┤")
        
        for key, value in content.items():
            line = f"│ {key}: {value}"
            line += " " * (width - len(line) - 1) + "│"
            lines.append(line)
        
        lines.append("└" + "─" * (width - 2) + "┘")
        
        return "\n".join(lines)
