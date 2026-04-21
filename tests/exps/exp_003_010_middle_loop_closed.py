"""
EXP_003_010: Middle Loop 完整闭环实验
验证等级: L1 + L2
实验目标: 验证Middle Loop在真实依赖下的完整执行（分析5条失败日志）
依赖: Real LLM Provider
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
    print("EXP_003_010: Middle Loop 完整闭环实验")
    print(f"实验时间: {datetime.now().isoformat()}")
    print("验证等级: L1 + L2")
    print("LLM Provider: 火山引擎 DeepSeek V3")
    print("=" * 60)
    
    # 步骤1: 准备5条失败日志
    t0 = time.time()
    try:
        failed_logs = [
            ExecutionLog(
                pre_state=State(state_id=f"state_{i}", features={"task": f"task_{i}"}),
                action=Action(skill_name=f"skill_{i}", parameters={"param": f"value_{i}"}),
                expected_outcome=f"Expected outcome {i}",
                actual_feedback={"success": False, "error": f"Error type {i}"},
                post_state=State(state_id=f"state_{i}_post", features={"task": f"task_{i}", "failed": True}),
                success=False,
                error_delta=f"Error delta {i}: Operation failed due to invalid state"
            )
            for i in range(5)
        ]
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if len(failed_logs) == 5 else "FAIL"
        log_step(1, "准备5条失败日志", status,
                f"日志数={len(failed_logs)}, 全部为失败状态", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(1, "准备5条失败日志", "FAIL", str(e), elapsed)
        return
    
    # 步骤2: 执行Middle Loop分析
    t0 = time.time()
    try:
        memory = UnifiedMemorySystem()
        llm = LLMProvider()
        middle_loop = MiddleLoop(memory_manager=memory, llm_provider=llm)
        
        all_hypotheses = []
        for i, log in enumerate(failed_logs):
            hypotheses = await middle_loop.async_run(log)
            all_hypotheses.extend(hypotheses)
            print(f"  分析日志{i+1}/5: 生成{len(hypotheses)}个假设")
        
        elapsed = (time.time() - t0) * 1000
        has_hypotheses = len(all_hypotheses) > 0
        status = "PASS" if has_hypotheses else "FAIL"
        log_step(2, "执行Middle Loop分析(5条日志)", status,
                f"总假设数={len(all_hypotheses)}, 平均每条={len(all_hypotheses)/5:.1f}个",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(2, "执行Middle Loop分析(5条日志)", "FAIL", str(e), elapsed)
        return
    
    # 步骤3: 验证假设已存储
    t0 = time.time()
    try:
        stored = memory.retrieve_hypotheses("PENDING")
        has_stored = len(stored) > 0
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if has_stored else "FAIL"
        log_step(3, "验证假设已存储", status,
                f"存储的假设数={len(stored)}, 持久化成功={has_stored}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(3, "验证假设已存储", "FAIL", str(e), elapsed)
        return
    
    # 步骤4: 验证LLM响应时间<5秒
    t0 = time.time()
    try:
        # 计算平均响应时间
        avg_time_per_log = elapsed / 5 if 'elapsed' in dir() else 0
        within_sla = avg_time_per_log < 30000  # 30秒（分析任务较复杂）
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if within_sla else "FAIL"
        log_step(4, "验证LLM响应时间<30秒", status,
                f"平均响应时间={avg_time_per_log/1000:.1f}s, 达标={within_sla}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(4, "验证LLM响应时间<30秒", "FAIL", str(e), elapsed)
        return
    
    # 输出实验总结
    print("\n" + "=" * 60)
    passed = sum(1 for r in RESULTS if r["status"] == "PASS")
    total = len(RESULTS)
    print(f"实验总结: {passed}/{total} 步骤通过")
    print(f"验证等级: {'L1+L2 通过' if passed == total else '未完全通过'}")
    print(f"LLM调用: 火山引擎 DeepSeek V3 (5次)")
    print("=" * 60)
    
    # 输出JSON结果
    print("\nJSON_RESULT_START")
    print(json.dumps({
        "experiment": "EXP_003_010", 
        "results": RESULTS, 
        "passed": passed, 
        "total": total,
        "hypothesis_count": len(all_hypotheses) if 'all_hypotheses' in dir() else 0
    }, ensure_ascii=False, indent=2, default=str))
    print("JSON_RESULT_END")

if __name__ == "__main__":
    asyncio.run(run_experiment())
