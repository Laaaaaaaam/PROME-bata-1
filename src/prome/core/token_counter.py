"""
Token 计量层——用于统计和追踪LLM调用的Token使用情况
"""

import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


@dataclass
class TokenUsage:
    """单次Token使用记录"""
    
    prompt_tokens: int = 0
    """输入/提示词 Token 数量"""
    
    completion_tokens: int = 0
    """输出/生成 Token 数量"""
    
    total_tokens: int = 0
    """总 Token 数量"""
    
    model: str = ""
    """使用的模型名称"""
    
    timestamp: float = 0.0
    """调用时间戳"""
    
    cost: float = 0.0
    """本次调用成本（元）"""
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()
    
    @property
    def is_vision(self) -> bool:
        return "vision" in self.model.lower()


@dataclass
class TokenBudget:
    """Token预算配置"""
    
    max_tokens_per_call: int = 10000
    """单次调用最大Token数"""
    
    max_tokens_per_task: int = 100000
    """单任务最大Token总数"""
    
    max_cost_per_call: float = 1.0
    """单次调用最大成本（元）"""
    
    max_cost_per_task: float = 10.0
    """单任务最大总成本（元）"""
    
    def is_call_within_budget(self, usage: TokenUsage) -> bool:
        """检查单次调用是否在预算内"""
        return (usage.total_tokens <= self.max_tokens_per_call and
                usage.cost <= self.max_cost_per_call)
    
    def is_task_within_budget(self, stats: 'TokenStats') -> bool:
        """检查任务总体是否在预算内"""
        return (stats.total_tokens <= self.max_tokens_per_task and
                stats.total_cost <= self.max_cost_per_task)


@dataclass
class TokenStats:
    """Token统计信息"""
    
    total_calls: int = 0
    """总调用次数"""
    
    total_prompt_tokens: int = 0
    """总输入Token数"""
    
    total_completion_tokens: int = 0
    """总输出Token数"""
    
    total_tokens: int = 0
    """总Token数"""
    
    total_cost: float = 0.0
    """总成本（元）"""
    
    call_history: List[TokenUsage] = field(default_factory=list)
    """调用历史记录"""
    
    model_usage: Dict[str, int] = field(default_factory=dict)
    """各模型使用次数"""
    
    def record_usage(self, usage: TokenUsage):
        """记录一次Token使用"""
        self.total_calls += 1
        self.total_prompt_tokens += usage.prompt_tokens
        self.total_completion_tokens += usage.completion_tokens
        self.total_tokens += usage.total_tokens
        self.total_cost += usage.cost
        self.call_history.append(usage)
        self.model_usage[usage.model] = self.model_usage.get(usage.model, 0) + 1
    
    def get_average_tokens_per_call(self) -> float:
        """获取平均每次调用的Token数"""
        if self.total_calls == 0:
            return 0.0
        return self.total_tokens / self.total_calls
    
    def get_summary(self) -> Dict[str, Any]:
        """获取统计摘要"""
        return {
            "total_calls": self.total_calls,
            "total_prompt_tokens": self.total_prompt_tokens,
            "total_completion_tokens": self.total_completion_tokens,
            "total_tokens": self.total_tokens,
            "total_cost": self.total_cost,
            "avg_tokens_per_call": self.get_average_tokens_per_call(),
            "model_usage": self.model_usage.copy(),
        }
    
    def reset(self):
        """重置统计信息"""
        self.__init__()


class TokenCounter:
    """
    Token计数器——全局单例
    
    用于统计和追踪所有LLM调用的Token使用情况，
    支持预算控制和成本核算。
    """
    
    _instance = None
    _lock = threading.Lock()
    _stats: TokenStats
    _budget: TokenBudget
    
    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._stats = TokenStats()
                cls._instance._budget = TokenBudget()
                cls._instance._data_lock = threading.Lock()
        return cls._instance
    
    @classmethod
    def reset_instance(cls):
        """重置单例（用于测试）"""
        with cls._lock:
            cls._instance = None
    
    def record_usage(self, usage: TokenUsage):
        """记录Token使用"""
        with self._data_lock:
            self._stats.record_usage(usage)
        logger.info(
            f"Token usage recorded: model={usage.model}, "
            f"prompt={usage.prompt_tokens}, completion={usage.completion_tokens}, "
            f"total={usage.total_tokens}, cost={usage.cost:.4f}"
        )
    
    def check_budget(self, usage: TokenUsage) -> tuple[bool, str]:
        """
        检查预算是否超限
        
        Returns:
            (within_budget, reason)
        """
        if not self._budget.is_call_within_budget(usage):
            if usage.total_tokens > self._budget.max_tokens_per_call:
                return False, f"单次调用Token数({usage.total_tokens})超过预算({self._budget.max_tokens_per_call})"
            if usage.cost > self._budget.max_cost_per_call:
                return False, f"单次调用成本({usage.cost:.4f}元)超过预算({self._budget.max_cost_per_call}元)"
        
        if not self._budget.is_task_within_budget(self._stats):
            return False, f"任务总Token或成本超过预算"
        
        return True, ""
    
    def get_stats(self) -> TokenStats:
        """获取当前统计信息"""
        return self._stats
    
    def get_budget(self) -> TokenBudget:
        """获取预算配置"""
        return self._budget
    
    def set_budget(self, budget: TokenBudget):
        """设置预算配置"""
        self._budget = budget
    
    def reset_stats(self):
        """重置统计信息"""
        self._stats.reset()
    
    def format_report(self) -> str:
        """生成Token使用报告"""
        stats = self._stats.get_summary()
        return (
            f"Token 使用报告:\n"
            f"  总调用次数: {stats['total_calls']}\n"
            f"  总输入Token: {stats['total_prompt_tokens']}\n"
            f"  总输出Token: {stats['total_completion_tokens']}\n"
            f"  总Token数: {stats['total_tokens']}\n"
            f"  总成本: {stats['total_cost']:.4f} 元\n"
            f"  平均每次调用Token: {stats['avg_tokens_per_call']:.1f}\n"
            f"  模型使用分布: {stats['model_usage']}"
        )


def extract_usage_from_response(response) -> Optional[TokenUsage]:
    """
    从LLM响应中提取Token使用信息
    
    支持智谱API格式的响应对象
    """
    try:
        if hasattr(response, 'usage') and response.usage is not None:
            usage = response.usage
            model = getattr(response, 'model', 'unknown')
            
            return TokenUsage(
                prompt_tokens=getattr(usage, 'prompt_tokens', 0),
                completion_tokens=getattr(usage, 'completion_tokens', 0),
                total_tokens=getattr(usage, 'total_tokens', 0),
                model=model,
            )
    except Exception as e:
        logger.warning(f"Failed to extract token usage: {e}")
    
    return None


def estimate_cost(usage: TokenUsage) -> float:
    """
    估算Token成本（智谱API参考价格）
    
    价格单位：元/千Token
    """
    pricing = {
        "glm-4": {"prompt": 0.05, "completion": 0.05},
        "glm-4-plus": {"prompt": 0.05, "completion": 0.05},
        "glm-4-flash": {"prompt": 0.001, "completion": 0.001},
        "glm-4v-plus": {"prompt": 0.05, "completion": 0.05},
        "embedding-3": {"prompt": 0.0005, "completion": 0},
    }
    
    model_key = usage.model.lower()
    for key, price in pricing.items():
        if key in model_key:
            prompt_cost = (usage.prompt_tokens / 1000) * price["prompt"]
            completion_cost = (usage.completion_tokens / 1000) * price["completion"]
            return prompt_cost + completion_cost
    
    # 默认价格（按GLM-4-Flash计算）
    return (usage.prompt_tokens / 1000) * 0.001 + (usage.completion_tokens / 1000) * 0.001
