import ast
import re
import hashlib
from uuid import uuid4
from datetime import datetime
from dataclasses import dataclass, field
from typing import Any, List, Optional

from .exceptions import LowConfidenceError, CompileError, SecurityViolationError


@dataclass
class Skill:
    skill_id: str
    name: str
    type: str
    source_level: str
    source_id: str
    code: str
    code_hash: str
    version: int
    created_at: datetime


@dataclass
class SecurityScanResult:
    passed: bool
    violations: List[str] = field(default_factory=list)


@dataclass
class CompileResult:
    success: bool
    skill: Optional[Skill] = None
    security_scan: Optional[SecurityScanResult] = None


class SkillTrainer:
    MIN_CONFIDENCE = 0.8

    def __init__(self, llm: Any, chroma: Any, registry: Any):
        self.llm = llm
        self.c = chroma
        self.r = registry

    async def compile_l3(self, entity: Any, dry_run: bool = False) -> CompileResult:
        confidence = getattr(entity, 'confidence', None)
        if confidence is None:
            confidence = entity.properties.get('confidence', 0) if hasattr(entity, 'properties') else 0
        if confidence < self.MIN_CONFIDENCE:
            raise LowConfidenceError(f"Confidence {confidence} below threshold {self.MIN_CONFIDENCE}")

        description = getattr(entity, 'description', '') or ''
        entity_id = str(getattr(entity, 'entity_id', uuid4().hex))

        prompt = f"生成pyautogui技能:\n{description}\n只允许import pyautogui,time"
        code = await self.llm.chat(prompt, temperature=0.0)

        try:
            ast.parse(code)
        except SyntaxError as e:
            raise CompileError(f"语法错误: {e}")

        skill = Skill(
            skill_id=uuid4().hex,
            name=entity_id[:20],
            type="common",
            source_level="L3",
            source_id=entity_id,
            code=code,
            code_hash=hashlib.sha256(code.encode()).hexdigest(),
            version=1,
            created_at=datetime.utcnow()
        )

        scan = self._security_scan(code)
        if not scan.passed:
            raise SecurityViolationError(scan.violations)

        if not dry_run:
            await self.r.register(skill)

        return CompileResult(success=True, skill=skill, security_scan=scan)

    def _security_scan(self, code: str) -> SecurityScanResult:
        patterns = [
            r"\bimport\s+os\b",
            r"\bimport\s+sys\b",
            r"eval\s*\(",
            r"exec\s*\(",
            r"__import__",
            r"globals\s*\(",
            r"locals\s*\(",
            r"open\s*\(",
            r"socket",
            r"subprocess",
            r"__builtins__"
        ]
        violations = []
        for p in patterns:
            if re.search(p, code, re.IGNORECASE):
                violations.append(p)

        if "import" in code.lower() and any(bad in code.lower() for bad in ["os", "sys", "subprocess"]):
            violations.append("suspicious import")

        return SecurityScanResult(passed=len(violations) == 0, violations=violations)
