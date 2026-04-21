import pytest

from prome_claw.parser.safety_checker import SafetyChecker, SafetyCheckResult


@pytest.fixture
def checker():
    return SafetyChecker(max_code_length=5000)


class TestSafetyCheckBasicPass:
    def test_safe_code_passes(self, checker):
        code = '''
def skill_func(**kwargs):
    x = 1 + 2
    return {"success": True, "result": x}
'''
        result = checker.check(code)
        assert result.passed is True
        assert len(result.issues) == 0

    def test_allowed_module_math(self, checker):
        code = '''
import math
def skill_func(**kwargs):
    return {"success": True, "result": math.sqrt(4)}
'''
        result = checker.check(code)
        assert result.passed is True

    def test_allowed_module_random(self, checker):
        code = '''
import random
def skill_func(**kwargs):
    return {"success": True, "result": random.randint(1, 10)}
'''
        result = checker.check(code)
        assert result.passed is True

    def test_allowed_module_time(self, checker):
        code = '''
import time
def skill_func(**kwargs):
    return {"success": True, "result": time.time()}
'''
        result = checker.check(code)
        assert result.passed is True

    def test_allowed_module_datetime(self, checker):
        code = '''
import datetime
def skill_func(**kwargs):
    return {"success": True, "result": str(datetime.datetime.now())}
'''
        result = checker.check(code)
        assert result.passed is True

    def test_allowed_module_json(self, checker):
        code = '''
import json
def skill_func(**kwargs):
    return {"success": True, "result": json.loads("{}")}
'''
        result = checker.check(code)
        assert result.passed is True

    def test_allowed_module_re(self, checker):
        code = '''
import re
def skill_func(**kwargs):
    return {"success": True, "result": re.findall(r"\\d+", "123")}
'''
        result = checker.check(code)
        assert result.passed is True

    def test_allowed_module_collections(self, checker):
        code = '''
from collections import Counter
def skill_func(**kwargs):
    return {"success": True, "result": dict(Counter([1,2,2]))}
'''
        result = checker.check(code)
        assert result.passed is True


class TestSafetyForbiddenImport:
    def test_forbidden_import_os(self, checker):
        code = '''
import os
def skill_func(**kwargs):
    return {"success": True, "result": os.listdir(".")}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("os" in issue for issue in result.issues)

    def test_forbidden_import_sys(self, checker):
        code = '''
import sys
def skill_func(**kwargs):
    return {"success": True, "result": sys.version}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("sys" in issue for issue in result.issues)

    def test_forbidden_import_subprocess(self, checker):
        code = '''
import subprocess
def skill_func(**kwargs):
    return {"success": True, "result": "ok"}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("subprocess" in issue for issue in result.issues)

    def test_forbidden_from_import_os(self, checker):
        code = '''
from os import path
def skill_func(**kwargs):
    return {"success": True, "result": path.exists("/")}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("os" in issue for issue in result.issues)

    def test_forbidden_import_socket(self, checker):
        code = '''
import socket
def skill_func(**kwargs):
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False

    def test_forbidden_import_pickle(self, checker):
        code = '''
import pickle
def skill_func(**kwargs):
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False

    def test_forbidden_import_ctypes(self, checker):
        code = '''
import ctypes
def skill_func(**kwargs):
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False


class TestSafetyForbiddenPatterns:
    def test_forbidden_eval(self, checker):
        code = '''
def skill_func(**kwargs):
    x = eval("1+1")
    return {"success": True, "result": x}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("eval" in issue for issue in result.issues)

    def test_forbidden_exec(self, checker):
        code = '''
def skill_func(**kwargs):
    exec("x = 1")
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("exec" in issue for issue in result.issues)

    def test_forbidden_compile(self, checker):
        code = '''
def skill_func(**kwargs):
    c = compile("1+1", "<string>", "eval")
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("compile" in issue for issue in result.issues)

    def test_forbidden_open(self, checker):
        code = '''
def skill_func(**kwargs):
    f = open("/etc/passwd")
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("open" in issue for issue in result.issues)

    def test_forbidden_import_builtin(self, checker):
        code = '''
def skill_func(**kwargs):
    m = __import__("os")
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("__import__" in issue for issue in result.issues)

    def test_forbidden_os_dot(self, checker):
        code = '''
def skill_func(**kwargs):
    x = os.listdir
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("os" in issue for issue in result.issues)

    def test_forbidden_sys_dot(self, checker):
        code = '''
def skill_func(**kwargs):
    x = sys.exit
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("sys" in issue for issue in result.issues)

    def test_forbidden_subprocess_dot(self, checker):
        code = '''
def skill_func(**kwargs):
    x = subprocess.run
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("subprocess" in issue for issue in result.issues)


class TestSafetyDangerousAttrs:
    def test_forbidden_globals_attr(self, checker):
        code = '''
def skill_func(**kwargs):
    x = func.__globals__
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("__globals__" in issue for issue in result.issues)

    def test_forbidden_class_attr(self, checker):
        code = '''
def skill_func(**kwargs):
    x = "".__class__
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("__class__" in issue for issue in result.issues)

    def test_forbidden_builtins_attr(self, checker):
        code = '''
def skill_func(**kwargs):
    x = __builtins__
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False
        assert any("__builtins__" in issue for issue in result.issues)


class TestSafetyCodeLength:
    def test_code_too_long(self):
        checker = SafetyChecker(max_code_length=100)
        code = "x = 1\n" * 200
        result = checker.check(code)
        assert result.passed is False
        assert any("长度超限" in issue for issue in result.issues)

    def test_code_within_length(self, checker):
        code = 'def skill_func(**kwargs):\n    return {"success": True}\n'
        result = checker.check(code)
        assert result.passed is True


class TestSafetySyntaxError:
    def test_syntax_error_fails(self, checker):
        code = "def broken(:\n    pass"
        result = checker.check(code)
        assert result.passed is False
        assert any("语法错误" in issue for issue in result.issues)


class TestSafetyCheckResult:
    def test_result_has_duration(self, checker):
        code = 'def skill_func(**kwargs):\n    return {"success": True}\n'
        result = checker.check(code)
        assert result.check_duration_ms >= 0

    def test_result_risk_level_none_when_pass(self, checker):
        code = 'def skill_func(**kwargs):\n    return {"success": True}\n'
        result = checker.check(code)
        assert result.passed is True
        assert result.risk_level == "none"

    def test_result_risk_level_high_on_issues(self, checker):
        code = '''
import os
def skill_func(**kwargs):
    return {"success": True}
'''
        result = checker.check(code)
        assert result.risk_level in ("high", "critical")

    def test_sla_under_100ms(self, checker):
        code = '''
def skill_func(**kwargs):
    import math
    import json
    import re
    return {"success": True, "result": math.sqrt(json.dumps({"x": re.findall(r"\\d", "1")}))}
'''
        result = checker.check(code)
        assert result.check_duration_ms < 100


class TestSafetyCustomConfig:
    def test_custom_allowed_modules(self):
        checker = SafetyChecker(allowed_modules={"math", "json"})
        code = '''
import random
def skill_func(**kwargs):
    return {"success": True}
'''
        result = checker.check(code)
        assert result.passed is False

    def test_custom_max_code_length(self):
        checker = SafetyChecker(max_code_length=50)
        code = 'def skill_func(**kwargs):\n    return {"success": True}\n' * 3
        result = checker.check(code)
        assert result.passed is False
