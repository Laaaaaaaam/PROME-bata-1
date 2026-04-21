import pytest
from prome.skills import SkillTrainer, SecurityScanResult


class TestSecurityScan:
    @pytest.mark.parametrize("code", [
        "import os",
        "exec('1')",
        "__import__('sys')",
        "eval('1')",
        "open('/etc/passwd')",
        "globals()['x']=1",
        "imp" + "ort os",
        "getattr(__builtins__,'eval')",
        "import subprocess",
        "import socket",
    ])
    def test_blocks_dangerous_code(self, code: str):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan(code)
        assert not result.passed, f"Expected code to be blocked: {code}"

    def test_allows_safe_code(self):
        trainer = SkillTrainer(None, None, None)
        safe_code = "import pyautogui\nimport time\npyautogui.click(100, 200)"
        result = trainer._security_scan(safe_code)
        assert result.passed, f"Expected safe code to pass: {result.violations}"

    def test_blocks_os_import(self):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan("import os\nos.system('ls')")
        assert not result.passed
        assert any("import" in v.lower() or "os" in v.lower() for v in result.violations)

    def test_blocks_sys_import(self):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan("import sys\nprint(sys.version)")
        assert not result.passed

    def test_blocks_eval(self):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan("eval('print(1)')")
        assert not result.passed
        assert any("eval" in v for v in result.violations)

    def test_blocks_exec(self):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan("exec('x = 1')")
        assert not result.passed
        assert any("exec" in v for v in result.violations)

    def test_blocks_globals(self):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan("globals()['x'] = 1")
        assert not result.passed
        assert any("globals" in v for v in result.violations)

    def test_blocks_builtins_access(self):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan("__builtins__")
        assert not result.passed

    def test_blocks_subprocess(self):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan("import subprocess")
        assert not result.passed

    def test_blocks_socket(self):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan("import socket")
        assert not result.passed

    def test_case_insensitive_detection(self):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan("IMPORT OS")
        assert not result.passed

    def test_suspicious_import_combination(self):
        trainer = SkillTrainer(None, None, None)
        result = trainer._security_scan("from os import path")
        assert not result.passed
