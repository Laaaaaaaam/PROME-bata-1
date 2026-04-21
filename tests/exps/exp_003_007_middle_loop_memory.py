"""
EXP_003_007: Middle Loop + Memory 集成实验
验证等级: L1 + L2
实验目标: 验证Middle Loop的失败分析和假设生成（使用Real LLM）
依赖: EXP_003_001, Real LLM Provider
"""
import sys
import os
import time
import json
import asyncio
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from prome.core.unified_memory import UnifiedMemorySystem
from prome.llm.provider import LLMProvider
from prome.foundation.schemas import ExecutionLog, Action, State, Hypothesis
from prome.loops.middle import MiddleLoop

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

async def run_experiment():
    print("=" * 60)
    print("EXP_003_007: Middle Loop + Memory 集成实验")
    print(f"实验时间: {datetime.now().isoformat()}")
    print("验证等级: L1 + L2")
    print("LLM Provider: 火山引擎 DeepSeek V3")
    print("=" * 60)
    
    # 步骤1: 初始化MiddleLoop + Memory(Real LLM)
    t0 = time.time()
    try:
        memory = UnifiedMemorySystem()
        llm = LLMProvider()
        
        middle_loop = MiddleLoop(
            memory_manager=memory,
            llm_provider=llm
        )
        elapsed = (time.time() - t0) * 1000
        log_step(1, "初始化MiddleLoop + Memory(Real LLM)", "PASS",
                f"MiddleLoop类型={type(middle_loop).__name__}, LLM模型={llm.model}", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(1, "初始化MiddleLoop + Memory(Real LLM)", "FAIL", str(e), elapsed)
        return
    
    # 步骤2: 输入失败日志, 验证返回假设列表
    t0 = time.time()
    try:
        failed_log = ExecutionLog(
            pre_state=State(state_id="state_before", features={"task": "grab_object"}),
            action=Action(skill_name="grab", parameters={"target": "obj_1"}),
            expected_outcome="Successfully grabbed object",
            actual_feedback={"success": False, "error": "Target object not reachable"},
            post_state=State(state_id="state_after", features={"task": "grab_object", "failed": True}),
            success=False,
            error_delta="Target object not reachable - position invalid"
        )
        
        hypotheses = await middle_loop.async_run(failed_log)
        elapsed = (time.time() - t0) * 1000
        
        has_hypotheses = len(hypotheses) > 0
        status = "PASS" if has_hypotheses else "FAIL"
        log_step(2, "输入失败日志, 验证返回假设列表", status,
                f"假设数量={len(hypotheses)}, 首个假设问题={hypotheses[0].problem_statement[:50]}...",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(2, "输入失败日志, 验证返回假设列表", "FAIL", str(e), elapsed)
        return
    
    # 步骤3: 输入成功日志, 验证返回空列表
    t0 = time.time()
    try:
        success_log = ExecutionLog(
            pre_state=State(state_id="state_ok", features={"task": "observe"}),
            action=Action(skill_name="observe", parameters={"target": "all"}),
            expected_outcome="Observed environment",
            actual_feedback={"success": True},
            post_state=State(state_id="state_ok_post", features={"task": "observe", "done": True}),
            success=True,
            error_delta=None
        )
        
        hypotheses = await middle_loop.async_run(success_log)
        elapsed = (time.time() - t0) * 1000
        
        is_empty = len(hypotheses) == 0
        status = "PASS" if is_empty else "FAIL"
        log_step(3, "输入成功日志, 验证返回空列表", status,
                f"假设数量={len(hypotheses)}(应为0), 无失败不分析={is_empty}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(3, "输入成功日志, 验证返回空列表", "FAIL", str(e), elapsed)
        return
    
    # 步骤4: 验证假设已存储到Memory
    t0 = time.time()
    try:
        stored_hypotheses = memory.retrieve_hypotheses("PENDING")
        has_stored = len(stored_hypotheses) > 0
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if has_stored else "FAIL"
        log_step(4, "验证假设已存储到Memory", status,
                f"存储的假设数={len(stored_hypotheses)}, 数据持久化={has_stored}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(4, "验证假设已存储到Memory", "FAIL", str(e), elapsed)
        return
    
    # 输出实验总结
    print("\n" + "=" * 60)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    total = len(RESULTS)
    print(f"实验总结: {passed}/{total} 步骤通过")
    print(f"验证等级: {'L1+L2 通过' if passed == total else '未完全通过'}")
    print(f"LLM调用: 火山引擎 DeepSeek V3")
    print("=" * 60)
    
    # 输出JSON结果
    print("\nJSON_RESULT_START")
    print(json.dumps({"experiment": "EXP_003_007", "results": RESULTS, "passed": passed, "total": total}, ensure_ascii=False, indent=2, default=str))
    print("JSON_RESULT_END")

if __name__ == "__main__":
    asyncio.run(run_experiment())
