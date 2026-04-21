class PromeException(Exception):
    """Base exception class for Prome system"""
    pass

class MemoryException(PromeException):
    """Exception related to memory operations"""
    pass

class SkillException(PromeException):
    """Exception related to skill operations"""
    pass

class SandboxException(PromeException):
    """Exception related to sandbox operations"""
    pass

class LLMException(PromeException):
    """Exception related to LLM operations"""
    pass

class AsyncTaskException(PromeException):
    """Exception related to async task operations"""
    pass

class TaskTimeoutException(AsyncTaskException):
    """Exception when task execution times out"""
    pass

class TaskDependencyException(AsyncTaskException):
    """Exception when task dependency resolution fails"""
    pass

class ResourcePoolException(AsyncTaskException):
    """Exception related to resource pool operations"""
    pass

class TaskQueueFullException(AsyncTaskException):
    """Exception when task queue is full"""
    pass

class TaskCancelledException(AsyncTaskException):
    """Exception when task is cancelled"""
    pass