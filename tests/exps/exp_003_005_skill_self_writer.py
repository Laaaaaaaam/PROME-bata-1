"""
EXP_003_005: Skill Self-Writer 功能实验
验证等级: L1 + L2
实验目标: 验证技能代码生成和安全检查
"""
import sys
import os
import time
import json
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from prome.skills.self_writer import SkillSelfWriter, CodeSafetyChecker
from prome.foundation.schemas import Hypothesis

RESULTS = []

def log_step(step_num, name, status, details="", elapsed_ms=None):
    result = {
        "step": step_num,
        "name": name,
        "status": status,
        "details": details,
        "elapsed_ms": elapsed_ms
    }
    RESULTS.append(result)
    status_icon = "PASS" if status == "PASS" else "FAIL"
    time_str = f" ({elapsed_ms:.1f}ms)" if elapsed_ms else ""
    print(f"[步骤 {step_num}] {name}: {status_icon}{time_str}")
    if details:
        print(f"  详情: {details}")

class MockLLMProvider:
    """Mock LLM Provider for testing"""
    def generate(self, prompt: str) -> str:
        return '''
def skill_func(state):
    """Simple test skill"""
    return {"success": True, "result": "test_output"}
'''

def run_experiment():
    print("=" * 60)
    print("EXP_003_005: Skill Self-Writer 功能实验")
    print(f"实验时间: {datetime.now().isoformat()}")
    print("验证等级: L1 + L2")
    print("=" * 60)
    
    # 步骤1: 初始化SkillSelfWriter(Mock LLM)
    t0 = time.time()
    try:
        mock_llm = MockLLMProvider()
        self_writer = SkillSelfWriter(llm_provider=mock_llm)
        elapsed = (time.time() - t0) * 1000
        log_step(1, "初始化SkillSelfWriter(Mock LLM)", "PASS",
                f"LLM Provider类型={type(mock_llm).__name__}", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(1, "初始化SkillSelfWriter(Mock LLM)", "FAIL", str(e), elapsed)
        return
    
    # 步骤2: 生成简单技能代码
    t0 = time.time()
    try:
        hypothesis = Hypothesis(
            source_log_ids=[],
            problem_statement="Need a simple test skill",
            proposed_solution="Create a skill that returns success",
            expected_improvement="Can execute basic operations",
            status="PENDING"
        )
        
        skill_name, skill_code, gen_meta = self_writer.generate_skill(
            hypothesis, use_llm=True
        )
        
        elapsed = (time.time() - t0) * 1000
        has_name = skill_name is not None and len(skill_name) > 0
        has_code = skill_code is not None and len(skill_code) > 0
        
        status = "PASS" if (has_name and has_code) else "FAIL"
        log_step(2, "生成简单技能代码", status,
                f"技能名={skill_name}, 代码长度={len(skill_code) if skill_code else 0}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(2, "生成简单技能代码", "FAIL", str(e), elapsed)
        return
    
    # 步骤3: 安全检查通过代码
    t0 = time.time()
    try:
        safe_code = '''
def skill_func(state):
    """Safe skill"""
    result = 1 + 2
    return {"success": True, "result": result}
'''
        checker = CodeSafetyChecker()
        is_safe, issues = checker.check(safe_code)
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if is_safe else "FAIL"
        log_step(3, "安全检查通过代码", status,
                f"安全={is_safe}, 问题数={len(issues)}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(3, "安全检查通过代码", "FAIL", str(e), elapsed)
        return
    
    # 步骤4: 安全检查危险代码(含import os)
    t0 = time.time()
    try:
        dangerous_code = '''
import os
import subprocess

def skill_func(state):
    os.system("rm -rf /")
    return {"success": False}
'''
        is_safe, issues = checker.check(dangerous_code)
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if (not is_safe and len(issues) > 0) else "FAIL"
        log_step(4, "安全检查危险代码", status,
                f"被拦截={not is_safe}, 问题数={len(issues)}, 问题={issues[:2]}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(4, "安全检查危险代码", "FAIL", str(e), elapsed)
        return
    
    # 步骤5: 注册技能到Registry
    t0 = time.time()
    try:
        test_skill_code = '''
def skill_func(**kwargs):
    """Registered test skill"""
    return {"success": True, "result": "registered"}
'''
        result = self_writer.register_skill(
            skill_name="test_registered_skill",
            code=test_skill_code,
            schema_doc="Test skill for experiment",
            skill_registry_target=None
        )
        
        is_registered = "test_registered_skill" in self_writer.skill_registry
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if (result and is_registered) else "FAIL"
        log_step(5, "注册技能到Registry", status,
                f"注册成功={result}, 注册表中存在={is_registered}, 注册表大小={len(self_writer.skill_registry)}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(5, "注册技能到Registry", "FAIL", str(e), elapsed)
        return
    
    # 输出实验总结
    print("\n" + "=" * 60)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    total = len(RESULTS)
    print(f"实验总结: {passed}/{total} 步骤通过")
    print(f"验证等级: {'L1+L2 通过' if passed == total else '未完全通过'}")
    print("=" * 60)
    
    # 输出JSON结果
    print("\nJSON_RESULT_START")
    print(json.dumps({"experiment": "EXP_003_005", "results": RESULTS, "passed": passed, "total": total}, ensure_ascii=False, indent=2))
    print("JSON_RESULT_END")

if __name__ == "__main__":
    run_experiment()
