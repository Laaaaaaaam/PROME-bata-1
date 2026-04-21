from typing import List
from ..core.exceptions import SkillException


class LowConfidenceError(SkillException):
    """Raised when entity confidence is below threshold"""
    pass


class CompileError(SkillException):
    """Raised when skill compilation fails"""
    pass


class SecurityViolationError(SkillException):
    """Raised when security scan detects violations"""
    
    def __init__(self, violations: List[str]):
        self.violations = violations
        super().__init__(f"Security violations: {violations}")


class ExecutionError(SkillException):
    """Raised when skill execution fails"""
    pass


class TimeoutError(SkillException):
    """Raised when skill execution times out"""
    pass
