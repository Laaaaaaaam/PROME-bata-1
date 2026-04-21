import logging
from typing import Optional

from ..foundation.schemas import ExecutionLog, FailureMode
from ..core.protocols import MemoryProtocol

logger = logging.getLogger(__name__)


class FailureClassifier:
    SKILL_BUG_EXCEPTIONS = frozenset({
        "AttributeError", "KeyError", "TypeError",
        "ValueError", "IndexError", "NameError",
    })

    EXTERNAL_EXCEPTIONS = frozenset({
        "TimeoutError", "ConnectionError", "OSError",
        "ConnectionRefusedError", "ConnectionResetError",
    })

    MIN_CONFIDENCE: float = 0.7

    def __init__(self, memory: Optional[MemoryProtocol] = None):
        self.memory = memory

    def classify(self, log: ExecutionLog) -> tuple:
        error = log.error_delta or ""
        actual_feedback = log.actual_feedback or {}
        exception_type = actual_feedback.get("exception_type", "")

        if self._is_precondition_failure(error, actual_feedback):
            return FailureMode.PRECONDITION_UNMET, 0.9

        if exception_type or self._has_exception_info(error):
            exc = exception_type or self._extract_exception_type(error)
            if exc in self.SKILL_BUG_EXCEPTIONS:
                return FailureMode.SKILL_BUG, 0.85
            if exc in self.EXTERNAL_EXCEPTIONS:
                return FailureMode.EXTERNAL_DISTURBANCE, 0.8

        if not actual_feedback.get("success", True):
            if self.memory and log.skill_id and log.skill_version:
                hist_success = self._query_historical_success(
                    log.skill_id, log.skill_version
                )
                if hist_success > 0.6:
                    return FailureMode.ENV_VARIANCE, 0.75
            return FailureMode.SKILL_BUG, 0.6

        return FailureMode.UNKNOWN, 0.3

    def _is_precondition_failure(self, error: str, feedback: dict) -> bool:
        indicators = [
            "not found", "不存在", "missing", "未找到",
            "prerequisite", "前置", "precondition",
            "not available", "不可用",
        ]
        error_lower = error.lower()
        return any(ind in error_lower for ind in indicators)

    def _has_exception_info(self, error: str) -> bool:
        return any(
            exc in error
            for exc in list(self.SKILL_BUG_EXCEPTIONS) + list(self.EXTERNAL_EXCEPTIONS)
        )

    def _extract_exception_type(self, error: str) -> Optional[str]:
        for exc in list(self.SKILL_BUG_EXCEPTIONS) + list(self.EXTERNAL_EXCEPTIONS):
            if exc in error:
                return exc
        return None

    def _query_historical_success(self, skill_id: str, version: str) -> float:
        if self.memory is None:
            return 0.0
        try:
            stat = self.memory.retrieve_bandit_stat(
                f"{skill_id}@{version}"
            )
            if stat and stat.visit_count >= 5:
                return stat.mean_reward
        except Exception:
            pass
        return 0.0
