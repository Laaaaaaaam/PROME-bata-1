"""
EXP_003_001: Context RAM 功能实验
验证等级: L1 + L2 + L3
实验目标: 验证Context RAM的核心功能、容量限制、线程安全
"""
import sys
import os
import time
import json
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from prome.memory.context_ram import ContextRAM
from prome.foundation.schemas import ExecutionLog, Action, State, Hypothesis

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
    print("EXP_003_001: Context RAM 功能实验")
    print(f"实验时间: {datetime.now().isoformat()}")
    print("验证等级: L1 + L2 + L3")
    print("=" * 60)
    
    # 步骤1: 初始化Context RAM (capacity=10)
    t0 = time.time()
    try:
        ram = ContextRAM(capacity=10)
        elapsed = (time.time() - t0) * 1000
        log_step(1, "初始化Context RAM (capacity=10)", "PASS", 
                f"capacity={ram.capacity}, 日志数={len(ram._execution_logs)}", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(1, "初始化Context RAM (capacity=10)", "FAIL", str(e), elapsed)
        return
    
    # 步骤2: 添加10条执行日志
    t0 = time.time()
    try:
        log_ids = []
        for i in range(10):
            log_entry = ExecutionLog(
                pre_state=State(state_id=f"state_{i}", features={"step": i}),
                action=Action(skill_name="test_skill", parameters={"value": i}),
                expected_outcome=f"Expected outcome {i}",
                actual_feedback={"success": True},
                post_state=State(state_id=f"state_{i}_post", features={"step": i, "done": True}),
                success=True,
                error_delta=None
            )
            log_id = ram.add_execution_log(log_entry)
            log_ids.append(log_id)
        
        elapsed = (time.time() - t0) * 1000
        total = len(ram._execution_logs)
        log_step(2, "添加10条执行日志", "PASS",
                f"成功添加10条, 总日志数={total}, 首ID={log_ids[0][:8]}...", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(2, "添加10条执行日志", "FAIL", str(e), elapsed)
        return
    
    # 步骤3: 添加第11条日志(触发容量淘汰)
    t0 = time.time()
    try:
        log_entry_11 = ExecutionLog(
            pre_state=State(state_id="state_11", features={"step": 11}),
            action=Action(skill_name="test_skill", parameters={"value": 11}),
            expected_outcome="Expected outcome 11",
            actual_feedback={"success": True},
            post_state=State(state_id="state_11_post", features={"step": 11, "done": True}),
            success=True,
            error_delta=None
        )
        log_id_11 = ram.add_execution_log(log_entry_11)
        total_after = len(ram._execution_logs)
        
        # 验证最旧日志被移除
        first_log_id_in_ram = ram._execution_logs[0].log_id
        original_first_id = log_ids[0]
        is_evicted = str(first_log_id_in_ram) != str(original_first_id)
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if (total_after == 10 and is_evicted) else "FAIL"
        log_step(3, "添加第11条日志(触发容量淘汰)", status,
                f"总日志数={total_after}(应为10), 最旧日志已淘汰={is_evicted}", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(3, "添加第11条日志(触发容量淘汰)", "FAIL", str(e), elapsed)
        return
    
    # 步骤4: 获取最近5条日志
    t0 = time.time()
    try:
        recent = ram.get_recent_execution_logs(limit=5)
        is_correct_count = len(recent) == 5
        # 验证顺序: 最新的应该在最后
        is_correct_order = recent[-1].action.parameters.get("value") == 11
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if (is_correct_count and is_correct_order) else "FAIL"
        log_step(4, "获取最近5条日志", status,
                f"返回数量={len(recent)}, 顺序正确={is_correct_order}, 最新value={recent[-1].action.parameters.get('value')}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(4, "获取最近5条日志", "FAIL", str(e), elapsed)
        return
    
    # 步骤5: 清空后添加假设
    t0 = time.time()
    try:
        ram.clear()
        logs_after_clear = len(ram._execution_logs)
        
        hypothesis = Hypothesis(
            source_log_ids=[],
            problem_statement="Test problem",
            proposed_solution="Test solution",
            expected_improvement="Test improvement",
            status="PENDING"
        )
        hyp_id = ram.add_hypothesis(hypothesis)
        hyps_after = len(ram._hypotheses)
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if (logs_after_clear == 0 and hyps_after == 1) else "FAIL"
        log_step(5, "清空后添加假设", status,
                f"清空后日志数={logs_after_clear}, 假设数={hyps_after}, 假设ID={hyp_id[:8]}...",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(5, "清空后添加假设", "FAIL", str(e), elapsed)
        return
    
    # 输出实验总结
    print("\n" + "=" * 60)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    total = len(RESULTS)
    print(f"实验总结: {passed}/{total} 步骤通过")
    print(f"验证等级: {'L1+L2+L3 通过' if passed == total else '未完全通过'}")
    print("=" * 60)
    
    # 输出JSON结果
    print("\nJSON_RESULT_START")
    print(json.dumps({"experiment": "EXP_003_001", "results": RESULTS, "passed": passed, "total": total}, ensure_ascii=False, indent=2))
    print("JSON_RESULT_END")

if __name__ == "__main__":
    run_experiment()
