"""
CLI主程序

提供交互式命令行界面
"""

import atexit
import json
import os
import readline
import shlex
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
import logging
import threading

from ..core.config import AgentConfig, get_agent_config
from ..core.types import (
    TaskDescription,
    TaskStatus,
    ControlCommand,
    ExecutionResult,
)
from ..core.workflow_engine import WorkflowEngine
from ..core.state_manager import StateManager
from ..input.parser import TaskParser
from ..input.validator import TaskValidator
from ..input.templates import TemplateManager, get_template_manager
from ..feedback.presenter import ResultPresenter
from ..feedback.visualizer import ResultVisualizer
from ..monitor.logger import ExecutionLogger

from .commands import CommandRegistry
from .completer import AutoCompleter

logger = logging.getLogger(__name__)


class CLIApplication:
    """CLI应用程序"""
    
    def __init__(self, config: Optional[AgentConfig] = None):
        self.config = config or get_agent_config()
        
        self.state_manager = StateManager(
            checkpoint_dir=self.config.error_handling.checkpoint_dir
        )
        self.workflow_engine = WorkflowEngine(
            config=self.config,
            state_manager=self.state_manager,
        )
        self.parser = TaskParser()
        self.validator = TaskValidator()
        self.template_manager = get_template_manager()
        self.presenter = ResultPresenter()
        self.logger = ExecutionLogger(self.config)
        
        self.command_registry = CommandRegistry()
        self.completer = AutoCompleter(self.command_registry, self.template_manager)
        
        self._history_file = Path(self.config.cli.history_file)
        self._running = False
        self._current_task_id = None
        
        self._setup_commands()
        self._setup_readline()
        self._setup_callbacks()
    
    def _setup_commands(self) -> None:
        self.command_registry.register("help", self._cmd_help, "显示帮助信息")
        self.command_registry.register("exit", self._cmd_exit, "退出程序")
        self.command_registry.register("quit", self._cmd_exit, "退出程序")
        self.command_registry.register("task", self._cmd_task, "提交任务")
        self.command_registry.register("run", self._cmd_run, "执行任务")
        self.command_registry.register("status", self._cmd_status, "查看状态")
        self.command_registry.register("pause", self._cmd_pause, "暂停任务")
        self.command_registry.register("resume", self._cmd_resume, "恢复任务")
        self.command_registry.register("stop", self._cmd_stop, "停止任务")
        self.command_registry.register("cancel", self._cmd_cancel, "取消任务")
        self.command_registry.register("templates", self._cmd_templates, "列出模板")
        self.command_registry.register("history", self._cmd_history, "查看历史")
        self.command_registry.register("checkpoints", self._cmd_checkpoints, "查看检查点")
        self.command_registry.register("resume-checkpoint", self._cmd_resume_checkpoint, "从检查点恢复")
        self.command_registry.register("config", self._cmd_config, "查看/修改配置")
        self.command_registry.register("clear", self._cmd_clear, "清屏")
    
    def _setup_readline(self) -> None:
        try:
            if self._history_file.exists():
                readline.read_history_file(str(self._history_file))
            
            readline.set_history_length(self.config.cli.history_max_size)
            
            readline.set_completer(self.completer.complete)
            readline.parse_and_bind("tab: complete")
            
            atexit.register(self._save_history)
            
        except Exception as e:
            logger.warning(f"设置readline失败: {e}")
    
    def _save_history(self) -> None:
        try:
            self._history_file.parent.mkdir(parents=True, exist_ok=True)
            readline.write_history_file(str(self._history_file))
        except Exception as e:
            logger.warning(f"保存历史失败: {e}")
    
    def _setup_callbacks(self) -> None:
        def on_progress(task_id, progress):
            bar = ResultVisualizer.progress_bar(progress)
            print(f"\r{bar}", end="", flush=True)
        
        def on_step_complete(task_id, step, result):
            print()
            print(self.presenter.present_step(step))
        
        def on_error(task_id, error):
            print()
            print(f"❌ 错误: {error}")
        
        def on_complete(task_id, result):
            print()
            print(self.presenter.present(result, "text"))
        
        self.workflow_engine.set_callbacks(
            on_progress=on_progress,
            on_step_complete=on_step_complete,
            on_error=on_error,
            on_complete=on_complete,
        )
    
    def run(self) -> None:
        self._running = True
        
        self._print_welcome()
        
        while self._running:
            try:
                line = input(self._get_prompt())
                
                if not line.strip():
                    continue
                
                self._process_input(line.strip())
                
            except KeyboardInterrupt:
                print("\n使用 'exit' 或 'quit' 退出")
            except EOFError:
                print("\n再见!")
                break
            except Exception as e:
                logger.error(f"处理输入失败: {e}")
                print(f"错误: {e}")
    
    def _get_prompt(self) -> str:
        if self.config.cli.show_timestamp:
            timestamp = datetime.now().strftime("%H:%M:%S")
            return f"[{timestamp}] {self.config.cli.prompt_style} "
        return f"{self.config.cli.prompt_style} "
    
    def _print_welcome(self) -> None:
        print("=" * 60)
        print("  PROME Agent Application - 智能代理应用程序")
        print("  输入 'help' 查看可用命令")
        print("=" * 60)
        print()
    
    def _process_input(self, line: str) -> None:
        try:
            parts = shlex.split(line)
        except ValueError as e:
            print(f"解析错误: {e}")
            return
        
        if not parts:
            return
        
        command = parts[0].lower()
        args = parts[1:]
        
        if self.command_registry.has(command):
            self.command_registry.execute(command, args)
        else:
            self._process_task_input(line)
    
    def _process_task_input(self, text: str) -> None:
        parse_result = self.parser.parse(text)
        
        if not parse_result.success:
            print("❌ 解析失败:")
            for error in parse_result.errors:
                print(f"  - {error}")
            return
        
        if parse_result.warnings:
            print("⚠️ 警告:")
            for warning in parse_result.warnings:
                print(f"  - {warning}")
        
        validation_result = self.validator.validate(parse_result.task)
        
        if not validation_result.valid:
            print("❌ 验证失败:")
            for error in validation_result.errors:
                print(f"  - {error}")
            return
        
        if validation_result.suggestions:
            print("💡 建议:")
            for suggestion in validation_result.suggestions:
                print(f"  - {suggestion}")
        
        print(f"\n📝 任务已解析:")
        print(f"  目标: {parse_result.task.goal}")
        print(f"  优先级: {parse_result.task.priority.name}")
        
        self._current_task_id = self.workflow_engine.submit_task(parse_result.task)
        print(f"  任务ID: {self._current_task_id}")
    
    def _cmd_help(self, args: List[str]) -> None:
        print("\n可用命令:")
        print("-" * 40)
        
        for name, (desc, _) in self.command_registry._commands.items():
            print(f"  {name:20s} - {desc}")
        
        print("\n直接输入任务描述即可提交任务")
        print("示例: 打开浏览器并搜索Python教程")
    
    def _cmd_exit(self, args: List[str]) -> None:
        self._running = False
        print("再见!")
    
    def _cmd_task(self, args: List[str]) -> None:
        if not args:
            print("用法: task <任务描述>")
            return
        
        text = " ".join(args)
        self._process_task_input(text)
    
    def _cmd_run(self, args: List[str]) -> None:
        if self._current_task_id is None:
            print("❌ 没有待执行的任务")
            return
        
        print(f"🚀 开始执行任务: {self._current_task_id}")
        
        try:
            result = self.workflow_engine.execute(self._current_task_id)
        except Exception as e:
            print(f"❌ 执行失败: {e}")
    
    def _cmd_status(self, args: List[str]) -> None:
        if self._current_task_id is None:
            print("当前没有活动任务")
            return
        
        state = self.state_manager.get_state(self._current_task_id)
        
        if state:
            print(f"\n任务状态: {state.status.value}")
            print(f"当前步骤: {state.current_step}/{state.total_steps}")
            print(f"进度: {state.progress_percent:.1f}%")
            if state.last_error:
                print(f"最后错误: {state.last_error}")
        else:
            print("任务状态未知")
    
    def _cmd_pause(self, args: List[str]) -> None:
        if self.workflow_engine.send_control(ControlCommand.PAUSE):
            print("⏸️ 任务已暂停")
        else:
            print("❌ 无法暂停任务")
    
    def _cmd_resume(self, args: List[str]) -> None:
        if self.workflow_engine.send_control(ControlCommand.RESUME):
            print("▶️ 任务已恢复")
        else:
            print("❌ 无法恢复任务")
    
    def _cmd_stop(self, args: List[str]) -> None:
        if self.workflow_engine.send_control(ControlCommand.STOP):
            print("⏹️ 任务已停止")
        else:
            print("❌ 无法停止任务")
    
    def _cmd_cancel(self, args: List[str]) -> None:
        if self.workflow_engine.send_control(ControlCommand.CANCEL):
            print("🚫 任务已取消")
        else:
            print("❌ 无法取消任务")
    
    def _cmd_templates(self, args: List[str]) -> None:
        category = args[0] if args else None
        templates = self.template_manager.list_templates(category)
        
        print("\n可用模板:")
        print("-" * 40)
        
        for template in templates:
            print(f"  @{template.template_id:20s} - {template.name}")
            print(f"    {template.description}")
    
    def _cmd_history(self, args: List[str]) -> None:
        limit = int(args[0]) if args else 10
        
        history = self.state_manager.list_checkpoints()
        
        if not history:
            print("没有历史记录")
            return
        
        print(f"\n历史记录 (最近 {min(limit, len(history))} 条):")
        print("-" * 40)
        
        for item in history[:limit]:
            print(f"  {item['task_id'][:8]}... | {item['status']} | {item['progress']:.1f}%")
    
    def _cmd_checkpoints(self, args: List[str]) -> None:
        checkpoints = self.state_manager.list_checkpoints()
        
        if not checkpoints:
            print("没有检查点")
            return
        
        print("\n检查点列表:")
        print("-" * 40)
        
        for cp in checkpoints:
            print(f"  {cp['task_id']}")
            print(f"    状态: {cp['status']}")
            print(f"    进度: {cp['progress']:.1f}%")
            print(f"    保存时间: {cp['saved_at']}")
    
    def _cmd_resume_checkpoint(self, args: List[str]) -> None:
        if not args:
            print("用法: resume-checkpoint <task_id>")
            return
        
        from uuid import UUID
        try:
            task_id = UUID(args[0])
            print(f"从检查点恢复: {task_id}")
            result = self.workflow_engine.resume_from_checkpoint(task_id)
        except ValueError:
            print("❌ 无效的任务ID")
        except Exception as e:
            print(f"❌ 恢复失败: {e}")
    
    def _cmd_config(self, args: List[str]) -> None:
        if not args:
            print("\n当前配置:")
            print("-" * 40)
            config_dict = self.config.to_dict()
            for key, value in config_dict.items():
                if isinstance(value, dict):
                    print(f"  {key}:")
                    for k, v in value.items():
                        print(f"    {k}: {v}")
                else:
                    print(f"  {key}: {value}")
        elif args[0] == "save":
            self.config.save()
            print("配置已保存")
        else:
            print("用法: config [save]")
    
    def _cmd_clear(self, args: List[str]) -> None:
        os.system('cls' if os.name == 'nt' else 'clear')


def run_cli(config: Optional[AgentConfig] = None) -> None:
    app = CLIApplication(config)
    app.run()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    run_cli()
