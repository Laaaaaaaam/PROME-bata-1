"""
EXP_003_006: Inner Loop + Memory 集成实验
验证等级: L1 + L2
实验目标: 验证Inner Loop与Memory系统的交互（使用Real LLM）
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
from prome.core.unified_executor import UnifiedSkillExecutor
from prome.llm.provider import LLMProvider
from prome.foundation.schemas import State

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
    print("EXP_003_006: Inner Loop + Memory 集成实验")
    print(f"实验时间: {datetime.now().isoformat()}")
    print("验证等级: L1 + L2")
    print("LLM Provider: 火山引擎 DeepSeek V3")
    print("=" * 60)
    
    # 步骤1: 初始化UnifiedMemorySystem + InnerLoop(Real LLM)
    t0 = time.time()
    try:
        memory = UnifiedMemorySystem()
        skills = UnifiedSkillExecutor(skill_registry=None)
        llm = LLMProvider()
        
        from prome.loops.inner import InnerLoop
        inner_loop = InnerLoop(
            memory=memory,
            skills=skills,
            llm_client=llm,
            executor=skills
        )
        elapsed = (time.time() - t0) * 1000
        log_step(1, "初始化UnifiedMemorySystem + InnerLoop(Real LLM)", "PASS",
                f"Memory类型={type(memory).__name__}, LLM模型={llm.model}", elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(1, "初始化UnifiedMemorySystem + InnerLoop(Real LLM)", "FAIL", str(e), elapsed)
        return
    
    # 步骤2: 执行单次async_step
    t0 = time.time()
    try:
        current_state = State(
            state_id="init_state",
            features={"environment": "test", "objects": ["obj_1", "obj_2"]}
        )
        goal = "Observe the environment and report status"
        
        new_state = await inner_loop.async_step(current_state, goal)
        elapsed = (time.time() - t0) * 1000
        
        is_valid_state = new_state is not None and new_state.state_id != current_state.state_id
        status = "PASS" if is_valid_state else "FAIL"
        log_step(2, "执行单次async_step", status,
                f"新State ID={new_state.state_id[:8]}..., 状态变化={is_valid_state}, 耗时={elapsed:.0f}ms",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(2, "执行单次async_step", "FAIL", str(e), elapsed)
        return
    
    # 步骤3: 验证日志已存储到Memory
    t0 = time.time()
    try:
        logs = memory.retrieve_execution_logs("test", limit=10)
        has_logs = len(logs) > 0
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if has_logs else "FAIL"
        log_step(3, "验证日志已存储到Memory", status,
                f"检索到日志数={len(logs)}, 数据流转正确={has_logs}",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(3, "验证日志已存储到Memory", "FAIL", str(e), elapsed)
        return
    
    # 步骤4: 连续执行3次step验证稳定性
    t0 = time.time()
    try:
        state = current_state
        success_count = 0
        for i in range(3):
            try:
                state = await inner_loop.async_step(state, f"Continue exploration step {i+2}")
                success_count += 1
            except Exception as e:
                print(f"  第{i+2}步异常: {e}")
        
        elapsed = (time.time() - t0) * 1000
        status = "PASS" if success_count == 3 else "FAIL"
        log_step(4, "连续执行3次step验证稳定性", status,
                f"成功{success_count}/3次, 最终State ID={state.state_id[:8]}...",
                elapsed)
    except Exception as e:
        elapsed = (time.time() - t0) * 1000
        log_step(4, "连续执行3次step验证稳定性", "FAIL", str(e), elapsed)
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
    print(json.dumps({"experiment": "EXP_003_006", "results": RESULTS, "passed": passed, "total": total}, ensure_ascii=False, indent=2, default=str))
    print("JSON_RESULT_END")

if __name__ == "__main__":
    asyncio.run(run_experiment())
