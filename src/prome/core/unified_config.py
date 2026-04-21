import json
import logging
import os
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class UnifiedConfig:
    """
    统一配置系统

    合并 Settings (Pydantic BaseSettings) 和 AgentConfig (dataclass)，
    提供统一的配置访问接口，支持热更新和变更通知。
    """

    _instance: Optional["UnifiedConfig"] = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
        return cls._instance

    def __init__(
        self,
        settings: Optional[Any] = None,
        agent_config: Optional[Any] = None,
    ):
        if self._initialized:
            return
        self._settings = settings
        self._agent_config = agent_config
        self._watchers: Dict[str, List[Callable]] = {}
        self._config_cache: Dict[str, Any] = {}
        self._initialized = True

    @classmethod
    def reset(cls) -> None:
        with cls._lock:
            cls._instance = None

    @classmethod
    def from_settings(cls, settings: Any = None) -> "UnifiedConfig":
        if settings is None:
            try:
                from ..core.config import settings as default_settings
                settings = default_settings
            except ImportError:
                pass
        return cls(settings=settings)

    def get(self, key: str, default: Any = None) -> Any:
        """
        统一获取配置值

        查找顺序:
        1. 缓存
        2. Settings (Pydantic)
        3. AgentConfig (dataclass)
        4. 环境变量
        5. 默认值
        """
        if key in self._config_cache:
            return self._config_cache[key]

        value = self._get_from_settings(key)
        if value is not None:
            self._config_cache[key] = value
            return value

        value = self._get_from_agent_config(key)
        if value is not None:
            self._config_cache[key] = value
            return value

        env_value = os.environ.get(key.upper())
        if env_value is not None:
            self._config_cache[key] = env_value
            return env_value

        return default

    def set(self, key: str, value: Any) -> None:
        """设置配置值并通知观察者"""
        old_value = self._config_cache.get(key)
        self._config_cache[key] = value
        if old_value != value:
            self._notify_watchers(key, old_value, value)

    def watch(self, key: str, callback: Callable[[str, Any, Any], None]) -> None:
        """注册配置变更观察者"""
        self._watchers.setdefault(key, []).append(callback)

    def unwatch(self, key: str, callback: Callable) -> None:
        """取消注册配置变更观察者"""
        if key in self._watchers:
            self._watchers[key] = [cb for cb in self._watchers[key] if cb is not callback]

    def _notify_watchers(self, key: str, old_value: Any, new_value: Any) -> None:
        for callback in self._watchers.get(key, []):
            try:
                callback(key, old_value, new_value)
            except Exception as e:
                logger.error(f"配置变更回调失败 [{key}]: {e}")

    def _get_from_settings(self, key: str) -> Any:
        if self._settings is None:
            return None
        try:
            return getattr(self._settings, key, None)
        except Exception:
            logger.warning("配置读取失败", exc_info=True)
            return None

    def _get_from_agent_config(self, key: str) -> Any:
        if self._agent_config is None:
            return None
        try:
            parts = key.split(".")
            obj = self._agent_config
            for part in parts:
                obj = getattr(obj, part, None)
                if obj is None:
                    return None
            return obj
        except Exception:
            return None

    def to_dict(self) -> Dict[str, Any]:
        result = {}
        if self._settings is not None:
            try:
                result["settings"] = self._settings.model_dump() if hasattr(self._settings, 'model_dump') else {}
            except Exception:
                result["settings"] = {}
        if self._agent_config is not None:
            try:
                result["agent_config"] = self._agent_config.to_dict() if hasattr(self._agent_config, 'to_dict') else {}
            except Exception:
                result["agent_config"] = {}
        result["cache"] = dict(self._config_cache)
        return result

    def save(self, path: str) -> bool:
        try:
            data = self.to_dict()
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
            return True
        except Exception as e:
            logger.error(f"保存配置失败: {e}")
            return False

    def load(self, path: str) -> bool:
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for k, v in data.get("cache", {}).items():
                self._config_cache[k] = v
            return True
        except Exception as e:
            logger.error(f"加载配置失败: {e}")
            return False

    def clear_cache(self) -> None:
        self._config_cache.clear()


def get_unified_config() -> UnifiedConfig:
    return UnifiedConfig()


def reset_unified_config() -> None:
    UnifiedConfig.reset()


class CapabilityGuidanceConfig:
    """
    能力指导系统配置
    
    配置参数:
    - failure_threshold: 失败阈值（默认 3）
    - confidence_threshold: 置信度阈值（默认 0.6）
    - skill_match_weight: 技能匹配度权重（默认 0.4）
    - historical_success_weight: 历史成功率权重（默认 0.4）
    - knowledge_coverage_weight: 知识覆盖度权重（默认 0.2）
    - default_learning_strategy: 默认学习策略（默认 BROWSER_SEARCH）
    - enable_strategy_optimization: 启用策略优化（默认 True）
    - log_capability_assessments: 记录能力评估日志（默认 True）
    - log_learning_triggers: 记录学习触发日志（默认 True）
    - cooldown_period: 学习触发冷却时间（秒，默认 300）
    - enable_inquiry: 启用询问功能（默认 True）
    - inquiry_uncertainty_threshold: 询问触发不确定性阈值（默认 0.4）
    - inquiry_data_sufficiency_threshold: 询问数据充分性阈值（默认 0.3）
    - inquiry_max_retries: 最大重试次数（默认 3）
    - inquiry_cooldown_period: 询问冷却时间（秒，默认 300）
    """
    
    def __init__(
        self,
        failure_threshold: int = 3,
        confidence_threshold: float = 0.6,
        skill_match_weight: float = 0.4,
        historical_success_weight: float = 0.4,
        knowledge_coverage_weight: float = 0.2,
        default_learning_strategy: str = "BROWSER_SEARCH",
        enable_strategy_optimization: bool = True,
        log_capability_assessments: bool = True,
        log_learning_triggers: bool = True,
        cooldown_period: int = 300,
        enable_inquiry: bool = True,
        inquiry_uncertainty_threshold: float = 0.4,
        inquiry_data_sufficiency_threshold: float = 0.3,
        inquiry_max_retries: int = 3,
        inquiry_cooldown_period: int = 300
    ):
        self.failure_threshold = failure_threshold
        self.confidence_threshold = confidence_threshold
        self.skill_match_weight = skill_match_weight
        self.historical_success_weight = historical_success_weight
        self.knowledge_coverage_weight = knowledge_coverage_weight
        self.default_learning_strategy = default_learning_strategy
        self.enable_strategy_optimization = enable_strategy_optimization
        self.log_capability_assessments = log_capability_assessments
        self.log_learning_triggers = log_learning_triggers
        self.cooldown_period = cooldown_period
        self.enable_inquiry = enable_inquiry
        self.inquiry_uncertainty_threshold = inquiry_uncertainty_threshold
        self.inquiry_data_sufficiency_threshold = inquiry_data_sufficiency_threshold
        self.inquiry_max_retries = inquiry_max_retries
        self.inquiry_cooldown_period = inquiry_cooldown_period
        
        self._validate_inquiry_config()
        
        total_weight = (
            self.skill_match_weight + 
            self.historical_success_weight + 
            self.knowledge_coverage_weight
        )
        if abs(total_weight - 1.0) > 0.001:
            logger.warning(
                f"能力评估权重和不为 1: {total_weight:.2f}，"
                f"将自动调整为 1.0"
            )
    
    def _validate_inquiry_config(self):
        """验证询问配置参数范围"""
        if not 0.0 <= self.inquiry_uncertainty_threshold <= 1.0:
            raise ValueError(
                f"inquiry_uncertainty_threshold 必须在 [0.0, 1.0] 范围内，"
                f"当前值: {self.inquiry_uncertainty_threshold}"
            )
        if not 0.0 <= self.inquiry_data_sufficiency_threshold <= 1.0:
            raise ValueError(
                f"inquiry_data_sufficiency_threshold 必须在 [0.0, 1.0] 范围内，"
                f"当前值: {self.inquiry_data_sufficiency_threshold}"
            )
        if self.inquiry_max_retries < 0:
            raise ValueError(
                f"inquiry_max_retries 必须 >= 0，"
                f"当前值: {self.inquiry_max_retries}"
            )
        if self.inquiry_cooldown_period < 0:
            raise ValueError(
                f"inquiry_cooldown_period 必须 >= 0，"
                f"当前值: {self.inquiry_cooldown_period}"
            )
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "failure_threshold": self.failure_threshold,
            "confidence_threshold": self.confidence_threshold,
            "skill_match_weight": self.skill_match_weight,
            "historical_success_weight": self.historical_success_weight,
            "knowledge_coverage_weight": self.knowledge_coverage_weight,
            "default_learning_strategy": self.default_learning_strategy,
            "enable_strategy_optimization": self.enable_strategy_optimization,
            "log_capability_assessments": self.log_capability_assessments,
            "log_learning_triggers": self.log_learning_triggers,
            "cooldown_period": self.cooldown_period,
            "enable_inquiry": self.enable_inquiry,
            "inquiry_uncertainty_threshold": self.inquiry_uncertainty_threshold,
            "inquiry_data_sufficiency_threshold": self.inquiry_data_sufficiency_threshold,
            "inquiry_max_retries": self.inquiry_max_retries,
            "inquiry_cooldown_period": self.inquiry_cooldown_period
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CapabilityGuidanceConfig":
        """从字典创建"""
        return cls(**data)
    
    @classmethod
    def from_config(cls, unified_config: UnifiedConfig) -> "CapabilityGuidanceConfig":
        """
        从统一配置创建能力指导配置
        
        Args:
            unified_config: 统一配置实例
        
        Returns:
            CapabilityGuidanceConfig: 能力指导配置实例
        """
        config = cls()
        
        # 从统一配置中读取配置项
        config.failure_threshold = unified_config.get("failure_threshold", config.failure_threshold)
        config.confidence_threshold = unified_config.get("confidence_threshold", config.confidence_threshold)
        config.skill_match_weight = unified_config.get("skill_match_weight", config.skill_match_weight)
        config.historical_success_weight = unified_config.get("historical_success_weight", config.historical_success_weight)
        config.knowledge_coverage_weight = unified_config.get("knowledge_coverage_weight", config.knowledge_coverage_weight)
        config.default_learning_strategy = unified_config.get("default_learning_strategy", config.default_learning_strategy)
        config.enable_strategy_optimization = unified_config.get("enable_strategy_optimization", config.enable_strategy_optimization)
        config.log_capability_assessments = unified_config.get("log_capability_assessments", config.log_capability_assessments)
        config.log_learning_triggers = unified_config.get("log_learning_triggers", config.log_learning_triggers)
        config.cooldown_period = unified_config.get("cooldown_period", config.cooldown_period)
        config.enable_inquiry = unified_config.get("enable_inquiry", config.enable_inquiry)
        config.inquiry_uncertainty_threshold = unified_config.get("inquiry_uncertainty_threshold", config.inquiry_uncertainty_threshold)
        config.inquiry_data_sufficiency_threshold = unified_config.get("inquiry_data_sufficiency_threshold", config.inquiry_data_sufficiency_threshold)
        config.inquiry_max_retries = unified_config.get("inquiry_max_retries", config.inquiry_max_retries)
        config.inquiry_cooldown_period = unified_config.get("inquiry_cooldown_period", config.inquiry_cooldown_period)
        
        return config


def get_capability_guidance_config(
    unified_config: Optional[UnifiedConfig] = None
) -> CapabilityGuidanceConfig:
    """
    获取能力指导配置
    
    Args:
        unified_config: 统一配置实例（可选）
    
    Returns:
        CapabilityGuidanceConfig: 能力指导配置实例
    """
    if unified_config is None:
        unified_config = get_unified_config()
    
    return CapabilityGuidanceConfig.from_config(unified_config)


from dataclasses import dataclass as _dc


@_dc
class UCBSkillConfigData:
    enabled: bool = True
    mode: str = "opportunistic"
    exploration_c: float = 1.0
    min_visits_before_exploit: int = 3
    sandbox_prior_weight: float = 0.3
    epsilon_exploration: float = 0.05
    reward_alpha_success: float = 0.5
    reward_beta_speed: float = 0.2
    reward_gamma_progress: float = 0.3
    shadow_mode: bool = False
    shadow_log_rate: float = 1.0


def get_ucb_skill_config(
    unified_config: Optional[UnifiedConfig] = None
) -> UCBSkillConfigData:
    config = UCBSkillConfigData()
    if unified_config is None:
        unified_config = get_unified_config()

    config.enabled = unified_config.get("ucb_skill_enabled", config.enabled)
    config.mode = unified_config.get("ucb_skill_mode", config.mode)
    config.exploration_c = unified_config.get("ucb_exploration_c", config.exploration_c)
    config.min_visits_before_exploit = unified_config.get(
        "ucb_min_visits", config.min_visits_before_exploit
    )
    config.sandbox_prior_weight = unified_config.get(
        "ucb_sandbox_weight", config.sandbox_prior_weight
    )
    config.epsilon_exploration = unified_config.get(
        "ucb_epsilon", config.epsilon_exploration
    )
    config.shadow_mode = unified_config.get("ucb_shadow_mode", config.shadow_mode)
    return config
