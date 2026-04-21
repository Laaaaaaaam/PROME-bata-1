import pytest
import asyncio
import tempfile
import os
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from prome.skills import (
    SkillTrainer,
    Skill,
    SafeExecutor,
    ExecutionResult,
    VersionManager,
    LowConfidenceError,
    CompileError,
    SecurityViolationError,
)


class MockEntity:
    def __init__(self, confidence: float = 0.9, description: str = "test skill", entity_id: str = None):
        self.confidence = confidence
        self.description = description
        self.entity_id = entity_id or uuid4().hex
        self.properties = {"confidence": confidence}


class MockLLM:
    def __init__(self, response: str = "import pyautogui\npyautogui.click()"):
        self.response = response

    async def chat(self, prompt: str, temperature: float = 0.0) -> str:
        return self.response


class MockRegistry:
    def __init__(self):
        self.skills = {}

    async def register(self, skill: Skill):
        self.skills[skill.skill_id] = skill


class TestSkillTrainer:
    @pytest.fixture
    def trainer(self):
        llm = MockLLM()
        registry = MockRegistry()
        return SkillTrainer(llm, None, registry)

    @pytest.mark.asyncio
    async def test_compile_l3_success(self, trainer):
        entity = MockEntity(confidence=0.9, description="click button")
        result = await trainer.compile_l3(entity, dry_run=True)
        assert result.success
        assert result.skill is not None
        assert result.security_scan.passed

    @pytest.mark.asyncio
    async def test_compile_l3_low_confidence(self, trainer):
        entity = MockEntity(confidence=0.5)
        with pytest.raises(LowConfidenceError):
            await trainer.compile_l3(entity)

    @pytest.mark.asyncio
    async def test_compile_l3_syntax_error(self, trainer):
        trainer.llm = MockLLM(response="this is not valid python code !!!")
        entity = MockEntity(confidence=0.9)
        with pytest.raises(CompileError):
            await trainer.compile_l3(entity)

    @pytest.mark.asyncio
    async def test_compile_l3_security_violation(self, trainer):
        trainer.llm = MockLLM(response="import os\nos.system('rm -rf /')")
        entity = MockEntity(confidence=0.9)
        with pytest.raises(SecurityViolationError):
            await trainer.compile_l3(entity)

    @pytest.mark.asyncio
    async def test_compile_l3_registers_skill(self, trainer):
        entity = MockEntity(confidence=0.9)
        result = await trainer.compile_l3(entity, dry_run=False)
        assert result.success
        assert result.skill.skill_id in trainer.r.skills

    @pytest.mark.asyncio
    async def test_compile_l3_dry_run_no_register(self, trainer):
        entity = MockEntity(confidence=0.9)
        result = await trainer.compile_l3(entity, dry_run=True)
        assert result.success
        assert result.skill.skill_id not in trainer.r.skills

    def test_security_scan_safe_code(self, trainer):
        code = "import pyautogui\nimport time\npyautogui.click()"
        result = trainer._security_scan(code)
        assert result.passed

    def test_security_scan_dangerous_code(self, trainer):
        code = "import os\nos.system('ls')"
        result = trainer._security_scan(code)
        assert not result.passed
        assert len(result.violations) > 0


class TestSafeExecutor:
    @pytest.fixture
    def executor(self):
        return SafeExecutor(timeout=2)

    @pytest.fixture
    def safe_skill(self):
        return Skill(
            skill_id=uuid4().hex,
            name="test_skill",
            type="common",
            source_level="L3",
            source_id=uuid4().hex,
            code="print('hello world')",
            code_hash="test_hash",
            version=1,
            created_at=datetime.utcnow()
        )

    @pytest.fixture
    def timeout_skill(self):
        return Skill(
            skill_id=uuid4().hex,
            name="timeout_skill",
            type="common",
            source_level="L3",
            source_id=uuid4().hex,
            code="import time\ntime.sleep(10)",
            code_hash="timeout_hash",
            version=1,
            created_at=datetime.utcnow()
        )

    def test_execute_success(self, executor, safe_skill):
        result = executor.execute(safe_skill)
        assert result.success
        assert "hello world" in result.stdout

    def test_execute_timeout(self, executor, timeout_skill):
        result = executor.execute(timeout_skill)
        assert not result.success
        assert result.was_timeout
        assert result.stderr == "timeout"

    def test_execute_syntax_error(self, executor):
        skill = Skill(
            skill_id=uuid4().hex,
            name="bad_skill",
            type="common",
            source_level="L3",
            source_id=uuid4().hex,
            code="this is not valid python",
            code_hash="bad_hash",
            version=1,
            created_at=datetime.utcnow()
        )
        result = executor.execute(skill)
        assert not result.success
        assert len(result.stderr) > 0


class TestVersionManager:
    @pytest.fixture
    def temp_db(self):
        fd, path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        yield path
        try:
            os.unlink(path)
        except:
            pass

    @pytest.fixture
    def version_manager(self, temp_db):
        return VersionManager(temp_db)

    @pytest.fixture
    def skill(self):
        return Skill(
            skill_id=uuid4().hex,
            name="test_skill",
            type="common",
            source_level="L3",
            source_id=uuid4().hex,
            code="print('test')",
            code_hash="unique_hash_123",
            version=1,
            created_at=datetime.utcnow()
        )

    @pytest.mark.asyncio
    async def test_save_skill(self, version_manager, skill):
        await version_manager.init_db()
        result = await version_manager.save(skill)
        assert result is True

    @pytest.mark.asyncio
    async def test_duplicate_hash_raises_error(self, version_manager, skill):
        await version_manager.init_db()
        await version_manager.save(skill)
        with pytest.raises(ValueError, match="code_hash重复"):
            await version_manager.save(skill)

    @pytest.mark.asyncio
    async def test_get_by_hash(self, version_manager, skill):
        await version_manager.init_db()
        await version_manager.save(skill)
        row = await version_manager.get_by_hash(skill.code_hash)
        assert row is not None
        assert row[0] == skill.skill_id
