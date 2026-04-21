from abc import ABC, abstractmethod
from typing import Dict, Any
from ..foundation.schemas import Hypothesis

class SimulationSandbox(ABC):
    """
    数字孪生沙盒接口。
    用于无损高频试错，验证 Middle Loop 提出的假设。
    """
    
    @abstractmethod
    def setup_environment(self, initial_state_features: Dict[str, Any]) -> None:
        """
        基于历史失败日志的上下文，在沙盒中重构当时的孪生环境状态。
        """
        pass

    @abstractmethod
    def run_hypothesis(self, hypothesis: Hypothesis) -> Dict[str, Any]:
        """
        在沙盒环境内运行假设中提出的解决方案，执行高频试错。
        """
        pass

    @abstractmethod
    def evaluate_results(self, run_results: Dict[str, Any]) -> bool:
        """
        评估沙盒试错结果。如果通过阈值，则触发 Skill Distillation。
        """
        pass