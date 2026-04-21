"""
技能自我写入模块
实现AI自动生成Python代码、安全检查、动态注册的完整流程
"""
import ast
import re
import logging
import hashlib
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from uuid import uuid4

from ..foundation.schemas import Hypothesis
from ..core.exceptions import SkillException
from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class CodeSafetyChecker:
    """
    代码安全检查器
    在exec()执行前对生成的代码进行静态分析，阻止危险操作
    """

    DANGEROUS_MODULES = {
        "os", "subprocess", "shutil", "sys", "ctypes",
        "socket", "http", "urllib", "requests",
        "pickle", "shelve", "marshal",
        "importlib", "pkg_resources",
        "signal", "multiprocessing", "threading",
    }

    DANGEROUS_BUILTINS = {
        "eval", "exec", "compile", "__import__",
        "open", "input", "breakpoint",
        "globals", "locals", "vars",
        "getattr", "setattr", "delattr",
        "__build_class__",
    }

    DANGEROUS_ATTRS = {
        "__class__", "__bases__", "__subclasses__",
        "__globals__", "__code__", "__closure__",
    }

    def check(self, code: str) -> Tuple[bool, List[str]]:
        issues = []
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return False, [f"语法错误: {e}"]

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root_module = alias.name.split(".")[0]
                    if root_module in self.DANGEROUS_MODULES:
                        issues.append(f"禁止导入危险模块: {alias.name}")

            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root_module = node.module.split(".")[0]
                    if root_module in self.DANGEROUS_MODULES:
                        issues.append(f"禁止从危险模块导入: {node.module}")

            elif isinstance(node, ast.Call):
                func_name = self._get_call_name(node)
                if func_name in self.DANGEROUS_BUILTINS:
                    issues.append(f"禁止调用危险函数: {func_name}")

            elif isinstance(node, ast.Attribute):
                if node.attr in self.DANGEROUS_ATTRS:
                    issues.append(f"禁止访问危险属性: {node.attr}")

        is_safe = len(issues) == 0
        return is_safe, issues

    def _get_call_name(self, node: ast.Call) -> str:
        if isinstance(node.func, ast.Name):
            return node.func.id
        elif isinstance(node.func, ast.Attribute):
            return node.func.attr
        return ""


class SkillTemplate:
    """技能代码模板"""

    @staticmethod
    def get_template(problem_type: str, solution_description: str) -> str:
        templates = {
            "timeout": SkillTemplate._timeout_template,
            "parameter_error": SkillTemplate._parameter_template,
            "not_found": SkillTemplate._not_found_template,
            "state_error": SkillTemplate._state_template,
            "execution_error": SkillTemplate._execution_template,
            "generic": SkillTemplate._generic_template,
        }
        template_func = templates.get(problem_type, templates["generic"])
        return template_func(solution_description)

    @staticmethod
    def _timeout_template(solution: str) -> str:
        return f'''def skill_func(**kwargs):
    import time
    max_retries = kwargs.get("max_retries", 3)
    timeout = kwargs.get("timeout", 30)
    for attempt in range(max_retries):
        try:
            start = time.time()
            result = _inner_logic(**kwargs)
            elapsed = time.time() - start
            if elapsed > timeout:
                if attempt < max_retries - 1:
                    continue
                return {{"success": False, "error": "timeout after retries"}}
            return {{"success": True, "result": result, "attempts": attempt + 1}}
        except Exception as e:
            if attempt == max_retries - 1:
                return {{"success": False, "error": str(e)}}
            time.sleep(1)
    return {{"success": False, "error": "max retries exceeded"}}

def _inner_logic(**kwargs):
    # Solution: {solution}
    target = kwargs.get("target", "unknown")
    return {{"processed": target}}
'''

    @staticmethod
    def _parameter_template(solution: str) -> str:
        return f'''def skill_func(**kwargs):
    required_params = kwargs.get("_required", [])
    for param in required_params:
        if param not in kwargs:
            return {{"success": False, "error": f"Missing parameter: {{param}}"}}
    try:
        validated = {{k: v for k, v in kwargs.items() if not k.startswith("_")}}
        result = _process(validated)
        return {{"success": True, "result": result}}
    except Exception as e:
        return {{"success": False, "error": str(e)}}

def _process(params):
    # Solution: {solution}
    return {{"validated": True, "params": params}}
'''

    @staticmethod
    def _not_found_template(solution: str) -> str:
        return f'''def skill_func(**kwargs):
    target = kwargs.get("target", "")
    alternatives = kwargs.get("alternatives", [])
    if not target:
        return {{"success": False, "error": "No target specified"}}
    found = _search_target(target, alternatives)
    if found:
        return {{"success": True, "result": found}}
    return {{"success": False, "error": f"Target not found: {{target}}"}}

def _search_target(target, alternatives):
    # Solution: {solution}
    for alt in alternatives:
        if alt:
            return {{"target": alt, "original": target}}
    return None
'''

    @staticmethod
    def _state_template(solution: str) -> str:
        return f'''def skill_func(**kwargs):
    current_state = kwargs.get("state", {{}})
    required_state = kwargs.get("required_state", {{}})
    missing = {{k: v for k, v in required_state.items() if k not in current_state}}
    if missing:
        current_state.update(missing)
    try:
        result = _execute_with_state(current_state, kwargs)
        return {{"success": True, "result": result, "state": current_state}}
    except Exception as e:
        return {{"success": False, "error": str(e)}}

def _execute_with_state(state, params):
    # Solution: {solution}
    return {{"executed": True, "state": state}}
'''

    @staticmethod
    def _execution_template(solution: str) -> str:
        return f'''def skill_func(**kwargs):
    try:
        result = _safe_execute(**kwargs)
        return {{"success": True, "result": result}}
    except Exception as e:
        return {{"success": False, "error": str(e), "type": type(e).__name__}}

def _safe_execute(**kwargs):
    # Solution: {solution}
    action = kwargs.get("action", "default")
    return {{"action": action, "status": "completed"}}
'''

    @staticmethod
    def _generic_template(solution: str) -> str:
        return f'''def skill_func(**kwargs):
    try:
        result = _implement_solution(**kwargs)
        return {{"success": True, "result": result}}
    except Exception as e:
        return {{"success": False, "error": str(e)}}

def _implement_solution(**kwargs):
    # Solution: {solution}
    return {{"processed": True, "params": dict(kwargs)}}
'''


class SkillSelfWriter:
    """
    技能自我写入器
    根据假设自动生成Python技能代码，经过安全检查后注册到技能库
    """

    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        self.llm_provider = llm_provider
        self.safety_checker = CodeSafetyChecker()
        self.skill_registry: Dict[str, Dict[str, Any]] = {}
        self.generation_history: List[Dict[str, Any]] = []
        logger.info("技能自我写入器初始化完成")

    def generate_skill(
        self,
        hypothesis: Hypothesis,
        use_llm: bool = True
    ) -> Tuple[Optional[str], Optional[str], Dict[str, Any]]:
        """
        根据假设生成技能代码

        Args:
            hypothesis: 改进假设
            use_llm: 是否使用LLM生成代码（否则使用模板）

        Returns:
            (技能名称, 技能代码, 生成元信息)
        """
        logger.info(f"开始为假设生成技能: {hypothesis.hypothesis_id}")

        skill_name = self._generate_skill_name(hypothesis)
        meta = {
            "skill_name": skill_name,
            "hypothesis_id": str(hypothesis.hypothesis_id),
            "generation_method": "template",
            "safety_passed": False,
            "safety_issues": [],
            "timestamp": datetime.utcnow().isoformat()
        }

        if use_llm and self.llm_provider:
            code = self._generate_with_llm(hypothesis, skill_name)
            meta["generation_method"] = "llm"
        else:
            code = self._generate_with_template(hypothesis)

        if not code:
            logger.error("技能代码生成失败")
            return None, None, meta

        is_safe, issues = self.safety_checker.check(code)
        meta["safety_issues"] = issues

        if not is_safe:
            logger.warning(f"生成的代码未通过安全检查: {issues}")
            code = self._generate_with_template(hypothesis)
            meta["generation_method"] = "template_fallback"
            is_safe, issues = self.safety_checker.check(code)
            meta["safety_issues"] = issues
            if not is_safe:
                logger.error("模板代码也未通过安全检查，放弃注册")
                return None, None, meta

        meta["safety_passed"] = True

        self.generation_history.append({
            "skill_name": skill_name,
            "code": code,
            "meta": meta
        })

        logger.info(f"技能代码生成成功: {skill_name} (方法: {meta['generation_method']})")
        return skill_name, code, meta

    def register_skill(
        self,
        skill_name: str,
        code: str,
        schema_doc: str = "",
        skill_registry_target=None
    ) -> bool:
        """
        注册技能到技能库

        Args:
            skill_name: 技能名称
            code: 技能代码
            schema_doc: 技能文档
            skill_registry_target: 目标技能注册表（SkillRegistryImpl实例）

        Returns:
            是否注册成功
        """
        is_safe, issues = self.safety_checker.check(code)
        if not is_safe:
            logger.error(f"注册前安全检查失败: {issues}")
            return False

        try:
            restricted_globals = {
                "__builtins__": {
                    "print": print, "len": len, "range": range,
                    "str": str, "int": int, "float": float, "bool": bool,
                    "list": list, "dict": dict, "tuple": tuple, "set": set,
                    "min": min, "max": max, "abs": abs, "sum": sum,
                    "True": True, "False": False, "None": None,
                    "ValueError": ValueError, "TypeError": TypeError,
                    "KeyError": KeyError, "AttributeError": AttributeError,
                    "Exception": Exception, "RuntimeError": RuntimeError,
                }
            }

            local_vars = {}
            exec(code, restricted_globals, local_vars)
            skill_func = local_vars.get("skill_func")

            if not skill_func:
                logger.error("生成的代码中未找到 skill_func 函数")
                return False

            test_result = skill_func(_test=True)
            if not isinstance(test_result, dict):
                logger.warning("技能函数返回值不是字典类型")

            self.skill_registry[skill_name] = {
                "func": skill_func,
                "code": code,
                "schema": schema_doc,
                "registered_at": datetime.utcnow().isoformat()
            }

            if skill_registry_target is not None:
                success = skill_registry_target.register_new_skill(
                    skill_name, code, schema_doc
                )
                if not success:
                    logger.warning(f"注册到外部技能库失败: {skill_name}")

            logger.info(f"技能注册成功: {skill_name}")
            return True

        except Exception as e:
            logger.error(f"技能注册失败: {e}")
            return False

    def _generate_skill_name(self, hypothesis: Hypothesis) -> str:
        problem = hypothesis.problem_statement.lower()
        problem = re.sub(r'[^a-z0-9\u4e00-\u9fff]', '_', problem)
        problem = re.sub(r'_+', '_', problem).strip('_')[:30]
        hash_suffix = hashlib.md5(
            str(hypothesis.hypothesis_id).encode()
        ).hexdigest()[:6]
        return f"auto_{problem}_{hash_suffix}"

    def _generate_with_llm(self, hypothesis: Hypothesis, skill_name: str) -> Optional[str]:
        if not self.llm_provider:
            return None

        prompt = f"""你是一个Python代码生成专家。请根据以下假设生成一个安全的Python技能函数。

假设信息:
- 问题: {hypothesis.problem_statement}
- 解决方案: {hypothesis.proposed_solution}
- 预期改进: {hypothesis.expected_improvement}

要求:
1. 函数名必须是 skill_func
2. 函数签名: def skill_func(**kwargs) -> dict
3. 返回值必须是字典，包含 success 字段
4. 禁止使用 os, subprocess, sys, socket 等危险模块
5. 禁止使用 eval, exec, __import__ 等危险函数
6. 必须包含异常处理
7. 只输出纯Python代码，不要markdown标记

请直接输出Python代码:"""

        try:
            code = self.llm_provider.generate(prompt)
            code = re.sub(r'^```python\s*', '', code)
            code = re.sub(r'\s*```$', '', code)
            code = code.strip()
            return code
        except Exception as e:
            logger.error(f"LLM生成代码失败: {e}")
            return None

    def _generate_with_template(self, hypothesis: Hypothesis) -> str:
        problem = hypothesis.problem_statement.lower()
        if "timeout" in problem or "超时" in problem:
            problem_type = "timeout"
        elif "parameter" in problem or "参数" in problem:
            problem_type = "parameter_error"
        elif "not found" in problem or "未找到" in problem or "不存在" in problem:
            problem_type = "not_found"
        elif "state" in problem or "状态" in problem:
            problem_type = "state_error"
        elif "execution" in problem or "执行" in problem:
            problem_type = "execution_error"
        else:
            problem_type = "generic"

        return SkillTemplate.get_template(problem_type, hypothesis.proposed_solution)

    def get_registered_skills(self) -> Dict[str, Dict[str, Any]]:
        return self.skill_registry.copy()

    def get_generation_history(self) -> List[Dict[str, Any]]:
        return self.generation_history.copy()
