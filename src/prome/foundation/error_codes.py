"""
结构化错误码枚举

Phase 1 保留字符串匹配兜底，新技能应返回 error_code。
Phase 2 要求所有技能模板统一使用 error_code。
"""
from enum import Enum


class SkillErrorCode(str, Enum):
    """技能执行错误码"""

    # 技能自身缺陷
    NULL_REFERENCE = "NULL_REFERENCE"
    KEY_NOT_FOUND = "KEY_NOT_FOUND"
    TYPE_MISMATCH = "TYPE_MISMATCH"
    INVALID_ARGUMENT = "INVALID_ARGUMENT"
    INDEX_OUT_OF_RANGE = "INDEX_OUT_OF_RANGE"

    # 前置条件不满足
    PRECONDITION_UNMET = "PRECONDITION_UNMET"
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    STATE_INVALID = "STATE_INVALID"

    # 外部干扰
    TIMEOUT = "TIMEOUT"
    CONNECTION_ERROR = "CONNECTION_ERROR"
    IO_ERROR = "IO_ERROR"

    # 未知
    UNKNOWN = "UNKNOWN"


SKILL_BUG_CODES = frozenset({
    SkillErrorCode.NULL_REFERENCE,
    SkillErrorCode.KEY_NOT_FOUND,
    SkillErrorCode.TYPE_MISMATCH,
    SkillErrorCode.INVALID_ARGUMENT,
    SkillErrorCode.INDEX_OUT_OF_RANGE,
})

EXTERNAL_DISTURBANCE_CODES = frozenset({
    SkillErrorCode.TIMEOUT,
    SkillErrorCode.CONNECTION_ERROR,
    SkillErrorCode.IO_ERROR,
})

PRECONDITION_CODES = frozenset({
    SkillErrorCode.PRECONDITION_UNMET,
    SkillErrorCode.RESOURCE_NOT_FOUND,
    SkillErrorCode.STATE_INVALID,
})
