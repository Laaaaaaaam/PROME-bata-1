class BrainError(Exception):
    pass


class InferenceLeakError(BrainError):
    def __init__(self, keyword: str):
        self.keyword = keyword
        super().__init__(f"Inference leak detected: keyword '{keyword}' found in facts")


class NoPlanError(BrainError):
    def __init__(self, message: str = "No valid plan found"):
        self.message = message
        super().__init__(message)


class ActionValidationError(BrainError):
    def __init__(self, action_type: str, reason: str):
        self.action_type = action_type
        self.reason = reason
        super().__init__(f"Action validation failed for '{action_type}': {reason}")


class ExecutionTimeoutError(BrainError):
    def __init__(self, timeout_seconds: float):
        self.timeout_seconds = timeout_seconds
        super().__init__(f"Execution timed out after {timeout_seconds} seconds")


class LLMTimeoutError(BrainError):
    def __init__(self, timeout_seconds: float):
        self.timeout_seconds = timeout_seconds
        super().__init__(f"LLM call timed out after {timeout_seconds} seconds")
