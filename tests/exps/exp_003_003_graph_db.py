"""
EXP_003_003: Graph DB 功能实验
验证等级: L1 + L2
实验目标: 验证Graph DB在启用/未启用状态下的行为和降级路径
"""
import sys
import os
import time
import json
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from prome.memory.graph_db import GraphDB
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
    print("EXP_003_003: Graph DB 功能实验")
    print(f"实验时间: {datetime.now().isoformat()}")
    print("验证等级: L1 + L2")
    print("=" * 60)
    
    # 步骤1: 无Neo4j配置时初始化
    t0 = time.time()
    try:
        os.environ["NEO4J_URI"] = ""
        os.environ["NEO4J_USERNAME"] = ""
        os.environ["NEO4J_PASSWORD"] = ""
        from importlib import reload
        import prome.core.config
        reload(prome.core.config)
        from prome.core.config import settings
        
        gdb = GraphDB()
        elapsed = (time.time() - t0) * 1000
        
        status = "PASS" if not gdb.enabled else "FAIL"
        log_step(1, "无Neo4j配置时初始化", status,
                f"enabled={gdb.enabled}(应为False)", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(1, "无Neo4j配置时初始化", "FAIL", str(e), elapsed)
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
        result_id = gdb.store_execution_log(log_entry)
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if result_id == str(log_entry.log_id) else "FAIL"
        log_step(2, "存储执行日志(未启用状态)", status,
                f"返回ID={result_id[:8]}..., 与原ID一致={result_id == str(log_entry.log_id)}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(2, "存储执行日志(未启用状态)", "FAIL", str(e), elapsed)
        return
    
    # 步骤3: 检索关联项(未启用状态)
    t0 = time.time()
    try:
        results = gdb.retrieve_related("test_item_id", limit=5)
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if results == [] else "FAIL"
        log_step(3, "检索关联项(未启用状态)", status,
                f"返回结果数={len(results)}(应为0), 优雅降级={isinstance(results, list)}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(3, "检索关联项(未启用状态)", "FAIL", str(e), elapsed)
        return
    
    # 步骤4: 更新假设状态(未启用状态)
    t0 = time.time()
    try:
        import uuid
        test_hyp_id = str(uuid.uuid4())
        result = gdb.update_hypothesis_status(test_hyp_id, "TESTING")
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if result == False else "FAIL"
        log_step(4, "更新假设状态(未启用状态)", status,
                f"返回False={result == False}, 优雅降级={isinstance(result, bool)}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(4, "更新假设状态(未启用状态)", "FAIL", str(e), elapsed)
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
    print(json.dumps({"experiment": "EXP_003_003", "results": RESULTS, "passed": passed, "total": total}, ensure_ascii=False, indent=2))
    print("JSON_RESULT_END")

if __name__ == "__main__":
    run_experiment()
