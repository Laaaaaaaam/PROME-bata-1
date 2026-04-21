"""
EXP_003_002: Vector DB 功能实验
验证等级: L1 + L2
实验目标: 验证Vector DB在启用/未启用状态下的行为和降级路径
"""
import sys
import os
import time
import json
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from prome.memory.vector_db import VectorDB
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
    print("EXP_003_002: Vector DB 功能实验")
    print(f"实验时间: {datetime.now().isoformat()}")
    print("验证等级: L1 + L2")
    print("=" * 60)
    
    # 步骤1: 无API Key时初始化
    t0 = time.time()
    try:
        os.environ["PINECONE_API_KEY"] = ""
        from importlib import reload
        import prome.core.config
        reload(prome.core.config)
        from prome.core.config import settings
        
        vdb = VectorDB()
        elapsed = (time.time() - t0) * 1000
        
        status = "PASS" if not vdb.enabled else "FAIL"
        log_step(1, "无API Key时初始化", status,
                f"enabled={vdb.enabled}(应为False)", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(1, "无API Key时初始化", "FAIL", str(e), elapsed)
        return
    
    # 步骤2: 存储执行日志(未启用状态)
    t0 = time.time()
    try:
        log_entry = ExecutionLog(
            pre_state=State(state_id="state_1", features={"test": True}),
            action=Action(skill_name="test_skill", parameters={"key": "value"}),
            expected_outcome="Test outcome",
            actual_feedback={"success": True},
            post_state=State(state_id="state_1_post", features={"done": True}),
            success=True,
            error_delta=None
        )
        result_id = vdb.store_execution_log(log_entry)
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if result_id == str(log_entry.log_id) else "FAIL"
        log_step(2, "存储执行日志(未启用状态)", status,
                f"返回ID={result_id[:8]}..., 与原ID一致={result_id == str(log_entry.log_id)}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(2, "存储执行日志(未启用状态)", "FAIL", str(e), elapsed)
        return
    
    # 步骤3: 检索相似项(未启用状态)
    t0 = time.time()
    try:
        results = vdb.retrieve_similar("test query", limit=5)
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if results == [] else "FAIL"
        log_step(3, "检索相似项(未启用状态)", status,
                f"返回结果数={len(results)}(应为0), 优雅降级={isinstance(results, list)}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(3, "检索相似项(未启用状态)", "FAIL", str(e), elapsed)
        return
    
    # 步骤4: 存储假设(未启用状态)
    t0 = time.time()
    try:
        hypothesis = Hypothesis(
            source_log_ids=[],
            problem_statement="Test problem",
            proposed_solution="Test solution",
            expected_improvement="Test improvement",
            status="PENDING"
        )
        result_id = vdb.store_hypothesis(hypothesis)
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if result_id == str(hypothesis.hypothesis_id) else "FAIL"
        log_step(4, "存储假设(未启用状态)", status,
                f"返回ID={result_id[:8]}..., 与原ID一致={result_id == str(hypothesis.hypothesis_id)}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(4, "存储假设(未启用状态)", "FAIL", str(e), elapsed)
        return
    
    # 输出实验总结
    print("\n" + "=" * 60)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    total = len(RESULTS)
    print(f"实验总结: {passed}/{total} 步骤通过")
    print(f"验证等级: {'L1+L2 通过' if passed == total else '未完全通过'}")
    print(f"降级路径验证: {'已验证' if passed >= 3 else '未完全验证'}")
    print("=" * 60)
    
    # 输出JSON结果
    print("\nJSON_RESULT_START")
    print(json.dumps({"experiment": "EXP_003_002", "results": RESULTS, "passed": passed, "total": total}, ensure_ascii=False, indent=2))
    print("JSON_RESULT_END")

if __name__ == "__main__":
    run_experiment()
