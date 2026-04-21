"""
配置管理模块

管理应用程序的所有配置项
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from pathlib import Path
import json
import os
import logging

logger = logging.getLogger(__name__)


@dataclass
class LLMConfig:
    """LLM配置"""
    model: str = "glm-4-plus"
    vision_model: str = "glm-4v-plus"
    api_key: str = ""
    max_tokens: int = 4096
    temperature: float = 0.7
    timeout_seconds: float = 30.0
    enable_thinking: bool = True
    retry_count: int = 3
    retry_delay: float = 1.0


@dataclass
class VisionConfig:
    """视觉模块配置"""
    capture_method: str = "mss"
    capture_timeout_ms: int = 500
    analysis_model: str = "glm-4v-plus"
    cache_enabled: bool = True
    cache_ttl_seconds: int = 300
    cache_max_size: int = 100
    save_screenshots: bool = True
    screenshot_dir: str = "data/screenshots"


@dataclass
class WorkflowConfig:
    """工作流配置"""
    max_iterations: int = 20
    step_timeout_seconds: float = 60.0
    auto_retry: bool = True
    max_retries: int = 3
    checkpoint_interval: int = 5
    enable_parallel: bool = False
    max_parallel_steps: int = 4


@dataclass
class UIConfig:
    """UI配置"""
    theme: str = "dark"
    language: str = "zh-CN"
    refresh_interval_ms: int = 500
    show_notifications: bool = True
    animation_enabled: bool = True
    compact_mode: bool = False
    font_size: int = 12
    window_width: int = 1400
    window_height: int = 900


@dataclass
class CLIConfig:
    """CLI配置"""
    history_file: str = ".prome_history"
    history_max_size: int = 1000
    auto_complete: bool = True
    color_output: bool = True
    prompt_style: str = ">"
    show_timestamp: bool = True


@dataclass
class LoggingConfig:
    """日志配置"""
    level: str = "INFO"
    log_dir: str = "logs"
    max_file_size_mb: int = 10
    backup_count: int = 5
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    console_output: bool = True


@dataclass
class PerformanceConfig:
    """性能配置"""
    screenshot_max_delay_ms: int = 500
    llm_max_response_time_ms: int = 3000
    background_task_enabled: bool = True
    memory_limit_mb: int = 1024
    cpu_limit_percent: int = 80


@dataclass
class ErrorHandlingConfig:
    """错误处理配置"""
    auto_recovery: bool = True
    max_recovery_attempts: int = 3
    checkpoint_enabled: bool = True
    checkpoint_dir: str = "data/checkpoints"
    detailed_error_report: bool = True


@dataclass
class AgentConfig:
    """应用程序总配置"""
    llm: LLMConfig = field(default_factory=LLMConfig)
    vision: VisionConfig = field(default_factory=VisionConfig)
    workflow: WorkflowConfig = field(default_factory=WorkflowConfig)
    ui: UIConfig = field(default_factory=UIConfig)
    cli: CLIConfig = field(default_factory=CLIConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)
    error_handling: ErrorHandlingConfig = field(default_factory=ErrorHandlingConfig)
    
    config_file: str = "prome_agent_config.json"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "llm": {
                "model": self.llm.model,
                "vision_model": self.llm.vision_model,
                "api_key": "***",
                "max_tokens": self.llm.max_tokens,
                "temperature": self.llm.temperature,
                "timeout_seconds": self.llm.timeout_seconds,
                "enable_thinking": self.llm.enable_thinking,
                "retry_count": self.llm.retry_count,
                "retry_delay": self.llm.retry_delay,
            },
            "vision": {
                "capture_method": self.vision.capture_method,
                "capture_timeout_ms": self.vision.capture_timeout_ms,
                "analysis_model": self.vision.analysis_model,
                "cache_enabled": self.vision.cache_enabled,
                "cache_ttl_seconds": self.vision.cache_ttl_seconds,
                "cache_max_size": self.vision.cache_max_size,
                "save_screenshots": self.vision.save_screenshots,
                "screenshot_dir": self.vision.screenshot_dir,
            },
            "workflow": {
                "max_iterations": self.workflow.max_iterations,
                "step_timeout_seconds": self.workflow.step_timeout_seconds,
                "auto_retry": self.workflow.auto_retry,
                "max_retries": self.workflow.max_retries,
                "checkpoint_interval": self.workflow.checkpoint_interval,
                "enable_parallel": self.workflow.enable_parallel,
                "max_parallel_steps": self.workflow.max_parallel_steps,
            },
            "ui": {
                "theme": self.ui.theme,
                "language": self.ui.language,
                "refresh_interval_ms": self.ui.refresh_interval_ms,
                "show_notifications": self.ui.show_notifications,
                "animation_enabled": self.ui.animation_enabled,
                "compact_mode": self.ui.compact_mode,
                "font_size": self.ui.font_size,
                "window_width": self.ui.window_width,
                "window_height": self.ui.window_height,
            },
            "cli": {
                "history_file": self.cli.history_file,
                "history_max_size": self.cli.history_max_size,
                "auto_complete": self.cli.auto_complete,
                "color_output": self.cli.color_output,
                "prompt_style": self.cli.prompt_style,
                "show_timestamp": self.cli.show_timestamp,
            },
            "logging": {
                "level": self.logging.level,
                "log_dir": self.logging.log_dir,
                "max_file_size_mb": self.logging.max_file_size_mb,
                "backup_count": self.logging.backup_count,
                "format": self.logging.format,
                "console_output": self.logging.console_output,
            },
            "performance": {
                "screenshot_max_delay_ms": self.performance.screenshot_max_delay_ms,
                "llm_max_response_time_ms": self.performance.llm_max_response_time_ms,
                "background_task_enabled": self.performance.background_task_enabled,
                "memory_limit_mb": self.performance.memory_limit_mb,
                "cpu_limit_percent": self.performance.cpu_limit_percent,
            },
            "error_handling": {
                "auto_recovery": self.error_handling.auto_recovery,
                "max_recovery_attempts": self.error_handling.max_recovery_attempts,
                "checkpoint_enabled": self.error_handling.checkpoint_enabled,
                "checkpoint_dir": self.error_handling.checkpoint_dir,
                "detailed_error_report": self.error_handling.detailed_error_report,
            },
        }
    
    def save(self, path: Optional[str] = None) -> None:
        save_path = path or self.config_file
        config_dict = self.to_dict()
        config_dict["config_file"] = save_path
        
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(config_dict, f, indent=2, ensure_ascii=False)
        logger.info(f"配置已保存到: {save_path}")
    
    @classmethod
    def load(cls, path: str) -> "AgentConfig":
        if not os.path.exists(path):
            logger.warning(f"配置文件不存在: {path}, 使用默认配置")
            return cls(config_file=path)
        
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        config = cls(config_file=path)
        
        if "llm" in data:
            llm_data = data["llm"]
            config.llm = LLMConfig(
                model=llm_data.get("model", config.llm.model),
                vision_model=llm_data.get("vision_model", config.llm.vision_model),
                api_key=llm_data.get("api_key", os.environ.get("ZHIPUAI_API_KEY", "")),
                max_tokens=llm_data.get("max_tokens", config.llm.max_tokens),
                temperature=llm_data.get("temperature", config.llm.temperature),
                timeout_seconds=llm_data.get("timeout_seconds", config.llm.timeout_seconds),
                enable_thinking=llm_data.get("enable_thinking", config.llm.enable_thinking),
                retry_count=llm_data.get("retry_count", config.llm.retry_count),
                retry_delay=llm_data.get("retry_delay", config.llm.retry_delay),
            )
        
        if "vision" in data:
            vision_data = data["vision"]
            config.vision = VisionConfig(
                capture_method=vision_data.get("capture_method", config.vision.capture_method),
                capture_timeout_ms=vision_data.get("capture_timeout_ms", config.vision.capture_timeout_ms),
                analysis_model=vision_data.get("analysis_model", config.vision.analysis_model),
                cache_enabled=vision_data.get("cache_enabled", config.vision.cache_enabled),
                cache_ttl_seconds=vision_data.get("cache_ttl_seconds", config.vision.cache_ttl_seconds),
                cache_max_size=vision_data.get("cache_max_size", config.vision.cache_max_size),
                save_screenshots=vision_data.get("save_screenshots", config.vision.save_screenshots),
                screenshot_dir=vision_data.get("screenshot_dir", config.vision.screenshot_dir),
            )
        
        if "workflow" in data:
            wf_data = data["workflow"]
            config.workflow = WorkflowConfig(
                max_iterations=wf_data.get("max_iterations", config.workflow.max_iterations),
                step_timeout_seconds=wf_data.get("step_timeout_seconds", config.workflow.step_timeout_seconds),
                auto_retry=wf_data.get("auto_retry", config.workflow.auto_retry),
                max_retries=wf_data.get("max_retries", config.workflow.max_retries),
                checkpoint_interval=wf_data.get("checkpoint_interval", config.workflow.checkpoint_interval),
                enable_parallel=wf_data.get("enable_parallel", config.workflow.enable_parallel),
                max_parallel_steps=wf_data.get("max_parallel_steps", config.workflow.max_parallel_steps),
            )
        
        if "ui" in data:
            ui_data = data["ui"]
            config.ui = UIConfig(
                theme=ui_data.get("theme", config.ui.theme),
                language=ui_data.get("language", config.ui.language),
                refresh_interval_ms=ui_data.get("refresh_interval_ms", config.ui.refresh_interval_ms),
                show_notifications=ui_data.get("show_notifications", config.ui.show_notifications),
                animation_enabled=ui_data.get("animation_enabled", config.ui.animation_enabled),
                compact_mode=ui_data.get("compact_mode", config.ui.compact_mode),
                font_size=ui_data.get("font_size", config.ui.font_size),
                window_width=ui_data.get("window_width", config.ui.window_width),
                window_height=ui_data.get("window_height", config.ui.window_height),
            )
        
        if "cli" in data:
            cli_data = data["cli"]
            config.cli = CLIConfig(
                history_file=cli_data.get("history_file", config.cli.history_file),
                history_max_size=cli_data.get("history_max_size", config.cli.history_max_size),
                auto_complete=cli_data.get("auto_complete", config.cli.auto_complete),
                color_output=cli_data.get("color_output", config.cli.color_output),
                prompt_style=cli_data.get("prompt_style", config.cli.prompt_style),
                show_timestamp=cli_data.get("show_timestamp", config.cli.show_timestamp),
            )
        
        if "logging" in data:
            log_data = data["logging"]
            config.logging = LoggingConfig(
                level=log_data.get("level", config.logging.level),
                log_dir=log_data.get("log_dir", config.logging.log_dir),
                max_file_size_mb=log_data.get("max_file_size_mb", config.logging.max_file_size_mb),
                backup_count=log_data.get("backup_count", config.logging.backup_count),
                format=log_data.get("format", config.logging.format),
                console_output=log_data.get("console_output", config.logging.console_output),
            )
        
        if "performance" in data:
            perf_data = data["performance"]
            config.performance = PerformanceConfig(
                screenshot_max_delay_ms=perf_data.get("screenshot_max_delay_ms", config.performance.screenshot_max_delay_ms),
                llm_max_response_time_ms=perf_data.get("llm_max_response_time_ms", config.performance.llm_max_response_time_ms),
                background_task_enabled=perf_data.get("background_task_enabled", config.performance.background_task_enabled),
                memory_limit_mb=perf_data.get("memory_limit_mb", config.performance.memory_limit_mb),
                cpu_limit_percent=perf_data.get("cpu_limit_percent", config.performance.cpu_limit_percent),
            )
        
        if "error_handling" in data:
            err_data = data["error_handling"]
            config.error_handling = ErrorHandlingConfig(
                auto_recovery=err_data.get("auto_recovery", config.error_handling.auto_recovery),
                max_recovery_attempts=err_data.get("max_recovery_attempts", config.error_handling.max_recovery_attempts),
                checkpoint_enabled=err_data.get("checkpoint_enabled", config.error_handling.checkpoint_enabled),
                checkpoint_dir=err_data.get("checkpoint_dir", config.error_handling.checkpoint_dir),
                detailed_error_report=err_data.get("detailed_error_report", config.error_handling.detailed_error_report),
            )
        
        logger.info(f"配置已加载: {path}")
        return config


_agent_config: Optional[AgentConfig] = None


def get_agent_config(config_path: Optional[str] = None) -> AgentConfig:
    global _agent_config
    
    if _agent_config is None:
        if config_path is None:
            config_path = os.environ.get(
                "PROME_AGENT_CONFIG",
                "prome_agent_config.json"
            )
        
        if os.path.exists(config_path):
            _agent_config = AgentConfig.load(config_path)
        else:
            _agent_config = AgentConfig(config_file=config_path)
            api_key = os.environ.get("ZHIPUAI_API_KEY", "")
            if api_key:
                _agent_config.llm.api_key = api_key
    
    return _agent_config


def reset_config() -> None:
    global _agent_config
    _agent_config = None
