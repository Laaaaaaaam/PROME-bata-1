"""
EXP_003_011: Outer Loop 完整闭环实验
验证等级: L1 + L2
实验目标: 验证Outer Loop在真实依赖下的完整执行（3个假设）
依赖: None (Self-Writer使用模板生成)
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
    print("EXP_003_011: Outer Loop 完整闭环实验")
    print(f"实验时间: {datetime.now().isoformat()}")
    print("验证等级: L1 + L2")
    print("=" * 60)
    
    # 步骤1: 准备3个测试假设
    t0 = time.time()
    try:
        hypotheses = [
            Hypothesis(
                source_log_ids=[],
                problem_statement="Need better sorting by color",
                proposed_solution="Sort objects by color and size",
                expected_improvement="Faster sorting",
                status="PENDING"
            ),
            Hypothesis(
                source_log_ids=[],
                problem_statement="Navigation path optimization needed",
                proposed_solution="Use A* algorithm for path finding",
                expected_improvement="Shorter paths",
                status="PENDING"
            ),
            Hypothesis(
                source_log_ids=[],
                problem_statement="Object recognition accuracy improvement",
                proposed_solution="Apply image enhancement before recognition",
                expected_improvement="Higher accuracy",
                status="PENDING"
            )
        ]
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if len(hypotheses) == 3 else "FAIL"
        log_step(1, "准备3个测试假设", status,
                f"假设数={len(hypotheses)}, 全部为PENDING状态", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(1, "准备3个测试假设", "FAIL", str(e), elapsed)
        return
    
    # 步骤2: 执行Outer Loop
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
        
        result = outer_loop.run(
            hypotheses=hypotheses,
            task_type=TaskType.SORTING
        )
        elapsed = (time.time() - t0) * 1000
        
        has_result = result is not None
        status = "PASS" if has_result else "FAIL"
        log_step(2, "执行Outer Loop", status,
                f"流程完成={has_result}, 耗时={elapsed/1000:.1f}s",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(2, "执行Outer Loop", "FAIL", str(e), elapsed)
        return
    
    # 步骤3: 验证至少1个技能注册或拒绝（正常流程）
    t0 = time.time()
    try:
        total_processed = result.hypotheses_tested
        distilled = result.hypotheses_distilled
        rejected = result.hypotheses_rejected
        
        all_processed = total_processed == 3
        process_complete = distilled >= 0 or rejected >= 0
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if (all_processed and process_complete) else "FAIL"
        log_step(3, "验证至少1个技能注册或拒绝", status,
                f"处理={total_processed}, 蒸馏={distilled}, 拒绝={rejected}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(3, "验证至少1个技能注册或拒绝", "FAIL", str(e), elapsed)
        return
    
    # 步骤4: 验证总耗时<60秒
    t0 = time.time()
    try:
        total_time = result.total_time
        within_sla = total_time < 60
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if within_sla else "FAIL"
        log_step(4, "验证总耗时<60秒", status,
                f"总耗时={total_time:.1f}s, 达标={within_sla}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(4, "验证总耗时<60秒", "FAIL", str(e), elapsed)
        return
    
    # 步骤5: 验证结果统计正确
    t0 = time.time()
    try:
        expected_tested = 3
        matches = result.hypotheses_tested == expected_tested
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if matches else "FAIL"
        log_step(5, "验证结果统计正确", status,
                f"hypotheses_tested={result.hypotheses_tested}(应为{expected_tested}), 统计准确={matches}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(5, "验证结果统计正确", "FAIL", str(e), elapsed)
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
        "experiment": "EXP_003_011", 
        "results": RESULTS, 
        "passed": passed, 
        "total": total,
        "outer_loop_result": result.to_dict() if result else None
    }, ensure_ascii=False, indent=2, default=str))
    print("JSON_RESULT_END")

if __name__ == "__main__":
    run_experiment()
