"""
统一日志存储适配层

连接 Archivist、学习系统和蒸馏系统的日志格式差异，
提供统一的日志存储和查询接口。
"""
from .log_store_adapter import UnifiedLogStore

__all__ = ["UnifiedLogStore"]
