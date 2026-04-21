"""
PROME Agent Application 主入口

提供统一的CLI和GUI启动入口
"""

import argparse
import logging
import os
import sys
from typing import Optional

from .core.config import AgentConfig, get_agent_config
from .core.types import (
    TaskDescription,
    OperationPlan,
    ExecutionResult,
    TaskStatus,
    ControlCommand,
)
from .core.workflow_engine import WorkflowEngine
from .core.state_manager import StateManager

__version__ = "1.0.0"


def setup_logging(level: str = "INFO", log_file: Optional[str] = None) -> None:
    handlers = [logging.StreamHandler()]
    
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding='utf-8'))
    
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )


def run_cli(config: Optional[AgentConfig] = None) -> None:
    from .cli import run_cli as _run_cli
    _run_cli(config)


def run_gui(config: Optional[AgentConfig] = None) -> None:
    from .gui import run_gui as _run_gui
    _run_gui(config)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="PROME Agent Application - 智能代理应用程序",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  prome-agent                    启动GUI界面
  prome-agent --cli              启动CLI界面
  prome-agent --task "打开浏览器" 直接执行任务
  prome-agent --config config.json  使用指定配置文件
        """,
    )
    
    parser.add_argument(
        "--version", "-v",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    
    parser.add_argument(
        "--cli",
        action="store_true",
        help="启动CLI界面",
    )
    
    parser.add_argument(
        "--gui",
        action="store_true",
        default=True,
        help="启动GUI界面 (默认)",
    )
    
    parser.add_argument(
        "--config", "-c",
        type=str,
        default=None,
        help="配置文件路径",
    )
    
    parser.add_argument(
        "--task", "-t",
        type=str,
        default=None,
        help="直接执行任务",
    )
    
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="日志级别",
    )
    
    parser.add_argument(
        "--log-file",
        type=str,
        default=None,
        help="日志文件路径",
    )
    
    args = parser.parse_args()
    
    setup_logging(args.log_level, args.log_file)
    
    config = get_agent_config(args.config)
    
    if args.task:
        from .input.parser import TaskParser
        from .input.validator import TaskValidator
        
        parser_obj = TaskParser()
        validator = TaskValidator()
        
        parse_result = parser_obj.parse(args.task)
        
        if not parse_result.success:
            print("任务解析失败:")
            for error in parse_result.errors:
                print(f"  - {error}")
            sys.exit(1)
        
        validation_result = validator.validate(parse_result.task)
        
        if not validation_result.valid:
            print("任务验证失败:")
            for error in validation_result.errors:
                print(f"  - {error}")
            sys.exit(1)
        
        state_manager = StateManager(
            checkpoint_dir=config.error_handling.checkpoint_dir
        )
        engine = WorkflowEngine(config=config, state_manager=state_manager)
        
        task_id = engine.submit_task(parse_result.task)
        print(f"任务已提交: {task_id}")
        
        result = engine.execute(task_id)
        
        if result.success:
            print("任务执行成功")
        else:
            print("任务执行失败")
            sys.exit(1)
    
    elif args.cli:
        run_cli(config)
    
    else:
        try:
            run_gui(config)
        except RuntimeError as e:
            if "tkinter" in str(e):
                print("GUI不可用，启动CLI界面...")
                run_cli(config)
            else:
                raise


if __name__ == "__main__":
    main()
