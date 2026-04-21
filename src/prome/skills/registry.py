from typing import Dict, Any, Optional, List, Tuple
from ..interfaces.skill_abc import SkillRegistry
from ..foundation.schemas import Action
import ast
import hashlib
import logging

logger = logging.getLogger(__name__)


class SkillRegistryImpl(SkillRegistry):
    """Skill registry implementation"""
    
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
    }

    DANGEROUS_ATTRS = {
        "__class__", "__bases__", "__subclasses__",
        "__globals__", "__code__", "__closure__",
    }

    SIMILARITY_THRESHOLD = 0.85

    def __init__(self):
        self.skills: Dict[str, callable] = {}
        self.skill_schemas: Dict[str, str] = {}
        self._code_hashes: Dict[str, str] = {}
        self._ast_signatures: Dict[str, str] = {}
        self._skill_variants: Dict[str, List[Dict[str, Any]]] = {}
    
    @staticmethod
    def _compute_code_hash(code: str) -> str:
        normalized = "\n".join(line.strip() for line in code.splitlines() if line.strip())
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]

    @staticmethod
    def _compute_ast_signature(code: str) -> str:
        try:
            tree = ast.parse(code)
            parts = []
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    parts.append(f"F:{node.name}({len(node.args.args)})")
                elif isinstance(node, ast.Call):
                    name = ""
                    if isinstance(node.func, ast.Name):
                        name = node.func.id
                    elif isinstance(node.func, ast.Attribute):
                        name = node.func.attr
                    if name:
                        parts.append(f"C:{name}")
            return "|".join(sorted(set(parts)))
        except SyntaxError:
            return ""

    def _check_duplicate(self, skill_name: str, code: str) -> Tuple[bool, Optional[str]]:
        code_hash = self._compute_code_hash(code)
        ast_sig = self._compute_ast_signature(code)

        for existing_name, existing_hash in self._code_hashes.items():
            if existing_hash == code_hash:
                return True, existing_name

        if ast_sig:
            for existing_name, existing_sig in self._ast_signatures.items():
                if existing_sig and existing_sig == ast_sig:
                    return True, existing_name

        return False, None
    
    def _check_code_safety(self, code: str) -> tuple:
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

        return len(issues) == 0, issues

    @staticmethod
    def _get_call_name(node: ast.Call) -> str:
        if isinstance(node.func, ast.Name):
            return node.func.id
        elif isinstance(node.func, ast.Attribute):
            return node.func.attr
        return ""
    
    def execute_skill(self, action: Action) -> Dict[str, Any]:
        """
        执行具体的动作基元，返回包含成功与否及环境反馈的字典。
        """
        skill = self.skills.get(action.skill_name)
        if not skill:
            return {
                "success": False,
                "error": f"Skill {action.skill_name} not found"
            }
        
        try:
            result = skill(**action.parameters)
            return {
                "success": True,
                "result": result
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_available_skills(self) -> List[Dict[str, Any]]:
        """
        获取当前智能体可用的所有技能及其 Schema 描述，用于提供给 LLM 组装 prompt。
        """
        skills_list = []
        for skill_name in self.skills:
            skills_list.append({
                "name": skill_name,
                "schema": self.skill_schemas.get(skill_name, "No schema available")
            })
        return skills_list
    
    def register_new_skill(self, skill_name: str, code_impl: str, schema_doc: str) -> bool:
        """
        Outer Loop 成功验证后 (Skill Distillation)，动态编译并注册新技能到库中。
        """
        try:
            is_duplicate, duplicate_of = self._check_duplicate(skill_name, code_impl)
            if is_duplicate:
                logger.warning(
                    f"技能 {skill_name} 与已有技能 {duplicate_of} 重复，跳过注册"
                )
                return False

            is_safe, issues = self._check_code_safety(code_impl)
            if not is_safe:
                logger.error(f"技能 {skill_name} 代码安全检查未通过: {issues}")
                return False

            restricted_globals = {
                "__builtins__": {
                    "print": print, "len": len, "range": range,
                    "str": str, "int": int, "float": float, "bool": bool,
                    "list": list, "dict": dict, "tuple": tuple, "set": set,
                    "min": min, "max": max, "abs": abs, "sum": sum,
                    "True": True, "False": False, "None": None,
                    "ValueError": ValueError, "TypeError": TypeError,
                    "KeyError": KeyError, "Exception": Exception,
                }
            }
            local_vars = {}
            exec(code_impl, restricted_globals, local_vars)
            skill_func = local_vars.get("skill_func")
            
            if skill_func:
                self.skills[skill_name] = skill_func
                self.skill_schemas[skill_name] = schema_doc
                self._code_hashes[skill_name] = self._compute_code_hash(code_impl)
                self._ast_signatures[skill_name] = self._compute_ast_signature(code_impl)
                return True
            return False
        except Exception as e:
            logger.error(f"注册新技能失败: {e}")
            return False
    
    # Additional methods for backward compatibility
    def register_skill(self, name: str, skill_func: callable) -> None:
        """Register a new skill"""
        self.skills[name] = skill_func
    
    def get_skill(self, name: str) -> Optional[callable]:
        """Get a skill by name"""
        return self.skills.get(name)
    
    def list_skills(self) -> list:
        """List all registered skills"""
        return list(self.skills.keys())

    def find_candidates_for(self, action: Action) -> list:
        skill_name = action.skill_name

        if skill_name in self._skill_variants:
            variants = [
                (v["func"], v["id"], v["version"])
                for v in self._skill_variants[skill_name]
                if v["is_active"]
            ]
            if variants:
                return variants

        func = self.skills.get(skill_name)
        if func:
            return [(func, skill_name, "v1")]
        return []

    def register_variant(
        self,
        skill_name: str,
        skill_func: callable,
        skill_id: str,
        version: str,
        is_active: bool = True,
    ) -> None:
        self._skill_variants.setdefault(skill_name, []).append({
            "func": skill_func,
            "id": skill_id,
            "version": version,
            "is_active": is_active,
        })

    def deactivate_variant(self, skill_name: str, version: str) -> bool:
        if skill_name not in self._skill_variants:
            return False
        for v in self._skill_variants[skill_name]:
            if v["version"] == version:
                v["is_active"] = False
                return True
        return False