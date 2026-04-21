"""
结果展示器

以清晰易懂的方式呈现执行结果
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
import json
import logging

from ..core.types import (
    ExecutionResult,
    OperationPlan,
    OperationStep,
    ScreenInfo,
    StepStatus,
    TaskStatus,
)

logger = logging.getLogger(__name__)


class ResultPresenter:
    """结果展示器"""
    
    def __init__(self):
        self._formatters = {
            "text": self._format_as_text,
            "markdown": self._format_as_markdown,
            "json": self._format_as_json,
            "html": self._format_as_html,
        }
    
    def present(
        self,
        result: ExecutionResult,
        format: str = "text",
    ) -> str:
        formatter = self._formatters.get(format, self._format_as_text)
        return formatter(result)
    
    def _format_as_text(self, result: ExecutionResult) -> str:
        lines = []
        
        lines.append("=" * 60)
        lines.append("任务执行报告")
        lines.append("=" * 60)
        lines.append(f"任务ID: {result.task_id}")
        lines.append(f"执行状态: {'成功' if result.success else '失败'}")
        lines.append(f"最终状态: {result.final_state.status.value}")
        lines.append("")
        
        if result.operation_plan:
            lines.append("-" * 40)
            lines.append("操作方案:")
            lines.append("-" * 40)
            lines.append(f"目标: {result.operation_plan.overall_goal}")
            lines.append(f"预计时长: {result.operation_plan.estimated_duration:.1f}秒")
            lines.append(f"风险评估: {result.operation_plan.risk_assessment}")
            lines.append("")
            
            lines.append("执行步骤:")
            for step in result.operation_plan.steps:
                status_icon = self._get_status_icon(step.status)
                lines.append(f"  {status_icon} 步骤{step.step_id}: {step.operation}")
                lines.append(f"      目标: {step.target}")
                lines.append(f"      预期: {step.expected_result}")
                if step.error_message:
                    lines.append(f"      错误: {step.error_message}")
        
        lines.append("")
        lines.append("-" * 40)
        lines.append("执行统计:")
        lines.append("-" * 40)
        metrics = result.metrics
        lines.append(f"迭代次数: {metrics.get('iterations', 0)}")
        lines.append(f"总步骤数: {metrics.get('total_steps', 0)}")
        lines.append(f"错误次数: {metrics.get('error_count', 0)}")
        lines.append(f"截图数量: {len(result.screen_snapshots)}")
        
        if result.summary:
            lines.append("")
            lines.append("-" * 40)
            lines.append("执行摘要:")
            lines.append("-" * 40)
            lines.append(result.summary)
        
        lines.append("")
        lines.append("=" * 60)
        
        return "\n".join(lines)
    
    def _format_as_markdown(self, result: ExecutionResult) -> str:
        lines = []
        
        status_emoji = "✅" if result.success else "❌"
        lines.append(f"# {status_emoji} 任务执行报告")
        lines.append("")
        lines.append(f"**任务ID**: `{result.task_id}`")
        lines.append(f"**执行状态**: {'成功' if result.success else '失败'}")
        lines.append(f"**最终状态**: {result.final_state.status.value}")
        lines.append("")
        
        if result.operation_plan:
            lines.append("## 操作方案")
            lines.append("")
            lines.append(f"- **目标**: {result.operation_plan.overall_goal}")
            lines.append(f"- **预计时长**: {result.operation_plan.estimated_duration:.1f}秒")
            lines.append(f"- **风险评估**: {result.operation_plan.risk_assessment}")
            lines.append("")
            
            lines.append("### 执行步骤")
            lines.append("")
            lines.append("| 步骤 | 操作 | 目标 | 状态 |")
            lines.append("|------|------|------|------|")
            
            for step in result.operation_plan.steps:
                status = self._get_status_text(step.status)
                lines.append(f"| {step.step_id} | {step.operation} | {step.target} | {status} |")
        
        lines.append("")
        lines.append("## 执行统计")
        lines.append("")
        metrics = result.metrics
        lines.append(f"- 迭代次数: {metrics.get('iterations', 0)}")
        lines.append(f"- 总步骤数: {metrics.get('total_steps', 0)}")
        lines.append(f"- 错误次数: {metrics.get('error_count', 0)}")
        
        if result.summary:
            lines.append("")
            lines.append("## 执行摘要")
            lines.append("")
            lines.append(result.summary)
        
        return "\n".join(lines)
    
    def _format_as_json(self, result: ExecutionResult) -> str:
        return json.dumps(result.to_dict(), indent=2, ensure_ascii=False)
    
    def _format_as_html(self, result: ExecutionResult) -> str:
        status_class = "success" if result.success else "failure"
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>任务执行报告</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background: #f5f5f5; padding: 15px; border-radius: 5px; }}
        .success {{ color: green; }}
        .failure {{ color: red; }}
        .section {{ margin: 20px 0; }}
        .step {{ margin: 10px 0; padding: 10px; background: #f9f9f9; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background: #f2f2f2; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>任务执行报告</h1>
        <p>任务ID: {result.task_id}</p>
        <p class="{status_class}">状态: {'成功' if result.success else '失败'}</p>
    </div>
"""
        
        if result.operation_plan:
            html += f"""
    <div class="section">
        <h2>操作方案</h2>
        <p><strong>目标:</strong> {result.operation_plan.overall_goal}</p>
        <p><strong>预计时长:</strong> {result.operation_plan.estimated_duration:.1f}秒</p>
        
        <h3>执行步骤</h3>
        <table>
            <tr><th>步骤</th><th>操作</th><th>目标</th><th>状态</th></tr>
"""
            
            for step in result.operation_plan.steps:
                status = self._get_status_text(step.status)
                html += f"            <tr><td>{step.step_id}</td><td>{step.operation}</td><td>{step.target}</td><td>{status}</td></tr>\n"
            
            html += "        </table>\n    </div>\n"
        
        html += """
    <div class="section">
        <h2>执行统计</h2>
        <ul>
"""
        
        metrics = result.metrics
        html += f"            <li>迭代次数: {metrics.get('iterations', 0)}</li>\n"
        html += f"            <li>总步骤数: {metrics.get('total_steps', 0)}</li>\n"
        html += f"            <li>错误次数: {metrics.get('error_count', 0)}</li>\n"
        
        html += """        </ul>
    </div>
</body>
</html>
"""
        
        return html
    
    def _get_status_icon(self, status: StepStatus) -> str:
        icons = {
            StepStatus.PENDING: "⏳",
            StepStatus.RUNNING: "🔄",
            StepStatus.SUCCESS: "✅",
            StepStatus.FAILED: "❌",
            StepStatus.SKIPPED: "⏭️",
        }
        return icons.get(status, "❓")
    
    def _get_status_text(self, status: StepStatus) -> str:
        texts = {
            StepStatus.PENDING: "待执行",
            StepStatus.RUNNING: "执行中",
            StepStatus.SUCCESS: "成功",
            StepStatus.FAILED: "失败",
            StepStatus.SKIPPED: "跳过",
        }
        return texts.get(status, "未知")
    
    def present_plan(self, plan: OperationPlan, format: str = "text") -> str:
        lines = []
        
        lines.append("操作方案预览:")
        lines.append(f"  目标: {plan.overall_goal}")
        lines.append(f"  步骤数: {len(plan.steps)}")
        lines.append(f"  预计时长: {plan.estimated_duration:.1f}秒")
        lines.append("")
        lines.append("步骤列表:")
        
        for step in plan.steps:
            lines.append(f"  {step.step_id}. [{step.action_type}] {step.operation}")
            lines.append(f"     目标: {step.target}")
            lines.append(f"     预期: {step.expected_result}")
        
        return "\n".join(lines)
    
    def present_step(self, step: OperationStep) -> str:
        status_icon = self._get_status_icon(step.status)
        
        lines = [
            f"{status_icon} 步骤 {step.step_id}: {step.operation}",
            f"   类型: {step.action_type}",
            f"   目标: {step.target}",
            f"   状态: {self._get_status_text(step.status)}",
        ]
        
        if step.error_message:
            lines.append(f"   错误: {step.error_message}")
        
        return "\n".join(lines)
