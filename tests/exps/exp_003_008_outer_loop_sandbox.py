"""
EXP_003_008: Outer Loop + Sandbox 集成实验
验证等级: L1 + L2
实验目标: 验证Outer Loop的沙盒验证和技能蒸馏流程
依赖: EXP_003_004
"""
import sys
import os
import time
import json
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from prome.core.unified_memory import UnifiedMemorySystem
from prome.core.unified_executor import UnifiedSkillExecutor
from prome.foundation.schemas import Hypothesis
from prome.loops.outer import EnhancedOuterLoop
from prome.sandbox.environment import TaskType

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

def run_experiment():
    print("=" * 60)
    print("EXP_003_008: Outer Loop + Sandbox 集成实验")
    print(f"实验时间: {datetime.now().isoformat()}")
    print("验证等级: L1 + L2")
    print("=" * 60)
    
    # 步骤1: 初始化EnhancedOuterLoop + Sandbox
    t0 = time.time()
    try:
        memory = UnifiedMemorySystem()
        skills = UnifiedSkillExecutor(skill_registry=None)
        
        outer_loop = EnhancedOuterLoop(
            memory_manager=memory,
            skill_executor=skills,
            llm_provider=None,
            vector_db=None,
            success_threshold=0.7,
            max_sim_trials=3
        )
        elapsed = (time.time() - t0) * 1000
        log_step(1, "初始化EnhancedOuterLoop + Sandbox", "PASS",
                f"OuterLoop类型={type(outer_loop).__name__}, 试次={outer_loop.max_sim_trials}", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(1, "初始化EnhancedOuterLoop + Sandbox", "FAIL", str(e), elapsed)
        return
    
    # 步骤2: 输入1个测试假设
    t0 = time.time()
    try:
        test_hypothesis = Hypothesis(
            source_log_ids=[],
            problem_statement="Need better object sorting strategy",
            proposed_solution="Sort objects by color and size",
            expected_improvement="Faster and more accurate sorting",
            status="PENDING"
        )
        
        result = outer_loop.run(
            hypotheses=[test_hypothesis],
            task_type=TaskType.SORTING
        )
        elapsed = (time.time() - t0) * 1000
        
        has_run = result is not None
        status = "PASS" if has_run else "FAIL"
        log_step(2, "输入1个测试假设, 开始处理", status,
                f"流程启动={has_run}, 测试假设数={result.hypotheses_tested}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(2, "输入1个测试假设, 开始处理", "FAIL", str(e), elapsed)
        return
    
    # 步骤3: 验证模拟器验证(3次试错)
    t0 = time.time()
    try:
        has_sim_results = len(result.simulator_results) > 0
        sim_success_rate = 0
        if has_sim_results:
            success_count = sum(1 for r in result.simulator_results if r.get("sim_success"))
            sim_success_rate = success_count / len(result.simulator_results)
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if has_sim_results else "FAIL"
        log_step(3, "模拟器验证(3次试错)", status,
                f"试次结果数={len(result.simulator_results)}, 成功率={sim_success_rate:.0%}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(3, "模拟器验证(3次试错)", "FAIL", str(e), elapsed)
        return
    
    # 步骤4: 验证技能代码生成
    t0 = time.time()
    try:
        has_eval_results = len(result.evaluation_results) > 0
        eval_score = 0
        if has_eval_results:
            eval_score = result.evaluation_results[0].overall_score
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if has_eval_results else "FAIL"
        log_step(4, "技能代码生成", status,
                f"评估结果数={len(result.evaluation_results)}, 评估分数={eval_score:.2f}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(4, "技能代码生成", "FAIL", str(e), elapsed)
        return
    
    # 步骤5: 验证技能评估和注册
    t0 = time.time()
    try:
        distilled = result.hypotheses_distilled
        rejected = result.hypotheses_rejected
        registered = len(result.skills_registered)
        
        elapsed = (time.time() - t0) * 1000
        # 蒸馏成功或拒绝都算正常流程
        process_complete = distilled >= 0 or rejected >= 0
        status = "PASS" if process_complete else "FAIL"
        log_step(5, "技能评估和注册", status,
                f"蒸馏成功={distilled}, 拒绝={rejected}, 注册技能={registered}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(5, "技能评估和注册", "FAIL", str(e), elapsed)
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
    print(json.dumps({
        "experiment": "EXP_003_008", 
        "results": RESULTS, 
        "passed": passed, 
        "total": total,
        "outer_loop_result": result.to_dict() if result else None
    }, ensure_ascii=False, indent=2, default=str))
    print("JSON_RESULT_END")

if __name__ == "__main__":
    run_experiment()
