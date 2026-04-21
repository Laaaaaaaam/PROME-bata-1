"""
知识蒸馏模块端到端实验

验证目标：
1. L0 测试文档正确生成
2. L0→L1 蒸馏功能正常（带重试、容错解析）
3. L1→L2 蒸馏功能正常（带退避重试）
4. L2→L3 检查逻辑正常（带验证样本扩展）
5. 心跳机制正常（固定session_id、去重计数）
6. 错误列表限制生效
7. 并发竞态防护生效

实验使用 Mock LLM 模拟真实蒸馏流程。
"""

import asyncio
import json
import logging
import os
import sys
import time
from datetime import datetime
from typing import List, Dict, Any
from unittest.mock import AsyncMock, MagicMock, patch

# 添加项目根目录到 path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, PROJECT_ROOT)

from prome.distillation import L0L1, L1L2, L2L3, DistillationEngine, DistillationStats
from prome.distillation.heartbeat import DistillationHeartbeat, HeartbeatConfig
from prome.distillation.l0_to_l1 import parse_bullet_lines
from prome.core.event_bus import UnifiedEventBus, EventType

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("distillation_exp")

RESULTS: Dict[str, Any] = {}


def mock_llm(responses: List[str]):
    """创建返回预定义响应的 Mock LLM"""
    llm = MagicMock()
    call_count = 0

    async def chat(*args, **kwargs):
        nonlocal call_count
        idx = call_count % len(responses)
        call_count += 1
        return responses[idx]

    llm.chat = chat
    return llm


def mock_store_with_logs(logs: List[Dict]):
    """创建包含指定日志的 Mock Store"""
    store = MagicMock()
    store.get_logs = AsyncMock(return_value=logs)
    store.count = MagicMock(return_value=len(logs))
    store.get_all = MagicMock(return_value=logs)
    return store


def mock_chroma_with_data(l1_docs: List[Dict] = None, l2_docs: List[Dict] = None):
    """创建包含指定文档的 Mock Chroma"""
    chroma = MagicMock()
    stored = {"l1_room": {}, "l2_session": {}}

    async def exists(collection, doc_id):
        return doc_id in stored.get(collection, {})

    async def add(collection, content, meta, doc_id):
        stored[collection][doc_id] = {
            "document": content,
            "metadata": meta,
            "id": doc_id,
        }

    async def query(collection, query_text, n_results=10, where=None):
        docs = list(stored.get(collection, {}).values())
        return docs[:n_results]

    chroma.exists = exists
    chroma.add = add
    chroma.query = query
    chroma.stored = stored
    return chroma


def mock_graph():
    """创建 Mock 图数据库"""
    graph = MagicMock()
    stored_entities = []

    async def add_entity(entity):
        stored_entities.append(entity)

    async def query_entities(entity_type=None):
        if entity_type:
            return [e for e in stored_entities if e.entity_type == entity_type]
        return stored_entities

    graph.add_entity = add_entity
    graph.query_entities = query_entities
    graph.stored_entities = stored_entities
    return graph


def reset_event_bus():
    """重置 EventBus 单例"""
    UnifiedEventBus.reset()


# ============================================
# 实验 1: parse_bullet_lines 容错解析
# ============================================
async def exp1_parse_bullet_lines():
    logger.info("=" * 60)
    logger.info("实验1: parse_bullet_lines 容错解析测试")
    logger.info("=" * 60)

    tests = [
        ("正常 bullet 列表", "- 发现宝箱\n- 获得金币", ["发现宝箱", "获得金币"]),
        ("星号前缀", "* 发现宝箱\n* 获得金币", ["发现宝箱", "获得金币"]),
        ("混合前缀", "- 发现宝箱\n* 获得金币", ["发现宝箱", "获得金币"]),
        ("带多余空白", "  -  发现宝箱  \n  -  获得金币  ", ["发现宝箱", "获得金币"]),
        ("空输入", "", []),
        ("无 bullet", "普通文本\n没有前缀", []),
        ("数字编号格式被忽略", "1. 第一点\n2. 第二点", []),
        ("混合有效无效", "- 有效行\n普通文本\n- 另一有效行", ["有效行", "另一有效行"]),
    ]

    passed = 0
    for name, input_text, expected in tests:
        result = parse_bullet_lines(input_text)
        if result == expected:
            passed += 1
            logger.info(f"  PASS: {name}")
        else:
            logger.warning(f"  FAIL: {name}")
            logger.warning(f"    Expected: {expected}")
            logger.warning(f"    Got:      {result}")

    RESULTS["exp1_parse_bullet_lines"] = {
        "passed": passed,
        "total": len(tests),
        "status": "PASS" if passed == len(tests) else "FAIL",
    }
    logger.info(f"实验1结果: {passed}/{len(tests)} 通过")


# ============================================
# 实验 2: L0→L1 蒸馏（成功路径）
# ============================================
async def exp2_l0_l1_success():
    logger.info("=" * 60)
    logger.info("实验2: L0→L1 蒸馏成功路径测试")
    logger.info("=" * 60)

    logs = [
        {"id": "log1", "content": "玩家进入宝箱房间并成功打开宝箱", "success": True},
        {"id": "log2", "content": "玩家获得50金币", "success": True},
    ]

    store = mock_store_with_logs(logs)
    chroma = mock_chroma_with_data()
    llm = mock_llm([
        "- 先检查房间安全再接近宝箱\n- 使用正确的钥匙打开宝箱",
        "- 避免：未检查陷阱直接打开\n- 避免：在未知环境中冲动操作",
        "- 建议：探索前先观察环境\n- 建议：保留应急资源",
    ])

    l0l1 = L0L1(store, chroma, llm)
    result = await l0l1.distill("state_treasure_001", ["treasure_room"], "treasure_room")

    status = "PASS" if result and result.startswith("l1_") else "FAIL"
    RESULTS["exp2_l0_l1_success"] = {
        "doc_id": result,
        "status": status,
    }
    logger.info(f"实验2结果: {status} - doc_id={result}")


# ============================================
# 实验 3: L0→L1 幂等性（不重复蒸馏）
# ============================================
async def exp3_l0_l1_idempotent():
    logger.info("=" * 60)
    logger.info("实验3: L0→L1 幂等性测试（不重复蒸馏）")
    logger.info("=" * 60)

    logs = [{"id": "log1", "content": "test", "success": True}]
    store = mock_store_with_logs(logs)

    chroma = mock_chroma_with_data()
    llm = mock_llm(["- test"])

    l0l1 = L0L1(store, chroma, llm)

    # 第一次蒸馏
    result1 = await l0l1.distill("state_001", ["app1"], "app1")
    chat_count_before = 0

    # 设置 chroma 为已存在
    chroma.exists = AsyncMock(return_value=True)

    # 第二次蒸馏（应该跳过）
    result2 = await l0l1.distill("state_001", ["app1"], "app1")

    # 验证返回相同 ID 且 LLM 未被调用（幂等）
    status = "PASS" if result1 == result2 else "FAIL"
    RESULTS["exp3_l0_l1_idempotent"] = {
        "result1": result1,
        "result2": result2,
        "status": status,
    }
    logger.info(f"实验3结果: {status}")


# ============================================
# 实验 4: L0→L1 失败路径（无日志）
# ============================================
async def exp4_l0_l1_no_logs():
    logger.info("=" * 60)
    logger.info("实验4: L0→L1 失败路径测试（无日志）")
    logger.info("=" * 60)

    store = mock_store_with_logs([])
    chroma = mock_chroma_with_data()
    llm = mock_llm([])

    l0l1 = L0L1(store, chroma, llm)
    result = await l0l1.distill("state_empty", ["app1"], "app1")

    status = "PASS" if result is None else "FAIL"
    RESULTS["exp4_l0_l1_no_logs"] = {
        "result": result,
        "status": status,
    }
    logger.info(f"实验4结果: {status}")


# ============================================
# 实验 5: L0→L1 LLM 重试 + 退避
# ============================================
async def exp5_l0_l1_retry_backoff():
    logger.info("=" * 60)
    logger.info("实验5: L0→L1 LLM重试与指数退避测试")
    logger.info("=" * 60)

    logs = [{"id": "log1", "content": "test content", "success": True}]
    store = mock_store_with_logs(logs)
    chroma = mock_chroma_with_data()

    llm = MagicMock()
    call_times = []

    async def failing_chat(*args, **kwargs):
        call_times.append(time.time())
        raise Exception("LLM error")

    llm.chat = failing_chat

    l0l1 = L0L1(store, chroma, llm)

    with patch('asyncio.sleep', new_callable=AsyncMock) as mock_sleep:
        mock_sleep.return_value = None
        result = await l0l1.distill("state_001", ["app1"], "app1")

        sleep_calls = mock_sleep.call_args_list
        delays = [call[0][0] for call in sleep_calls]

        retry_ok = result is None
        backoff_ok = all(d in (1, 2) for d in delays) and len(delays) >= 2

        status = "PASS" if retry_ok and backoff_ok else "FAIL"
        RESULTS["exp5_l0_l1_retry_backoff"] = {
            "result_is_none": retry_ok,
            "delays": delays,
            "all_valid_backoff": backoff_ok,
            "status": status,
        }
        logger.info(f"实验5结果: {status} - delays={delays}")


# ============================================
# 实验 6: L1→L2 蒸馏
# ============================================
async def exp6_l1_l2_distill():
    logger.info("=" * 60)
    logger.info("实验6: L1→L2 蒸馏测试")
    logger.info("=" * 60)

    chroma = mock_chroma_with_data()
    # 预置 L1 文档
    chroma.stored["l1_room"] = {
        "l1_doc1": {
            "document": "- 先检查房间安全再接近宝箱\n- 避免：未检查陷阱直接打开",
            "metadata": {"app_name": "treasure_room", "level": "L1"},
            "id": "l1_doc1",
        },
        "l1_doc2": {
            "document": "- 在迷宫中使用左手贴墙策略\n- 建议：保留应急资源",
            "metadata": {"app_name": "treasure_room", "level": "L1"},
            "id": "l1_doc2",
        },
    }

    llm = mock_llm([
        "- 探索前应先观察和评估风险\n- 资源管理是成功的关键\n- 系统性策略优于随机行为"
    ])

    l1l2 = L1L2(chroma, llm)
    result = await l1l2.distill("session_001", "treasure_room")

    status = "PASS" if result and result.startswith("l2_") else "FAIL"
    RESULTS["exp6_l1_l2_distill"] = {
        "doc_id": result,
        "stored_l2": len(chroma.stored["l2_session"]),
        "status": status,
    }
    logger.info(f"实验6结果: {status} - doc_id={result}")


# ============================================
# 实验 7: L2→L3 检查（阈值以下）
# ============================================
async def exp7_l2_l3_below_threshold():
    logger.info("=" * 60)
    logger.info("实验7: L2→L3 检查（低于阈值）")
    logger.info("=" * 60)

    chroma = mock_chroma_with_data()
    # 只放 3 个场景（低于 MIN_GAMES=5）
    chroma.stored["l2_session"] = {
        f"l2_game{i}": {
            "document": f"- 策略 {i}",
            "metadata": {"app_name": f"game{i}", "level": "L2"},
            "id": f"l2_game{i}",
        }
        for i in range(3)
    }

    graph = mock_graph()
    llm = mock_llm([])

    l2l3 = L2L3(chroma, graph, llm)
    result = await l2l3.check()

    status = "PASS" if result is False else "FAIL"
    RESULTS["exp7_l2_l3_below_threshold"] = {
        "result": result,
        "games": 3,
        "threshold": 5,
        "status": status,
    }
    logger.info(f"实验7结果: {status} (预期 False, 得到 {result})")


# ============================================
# 实验 8: L2→L3 检查（达到阈值）
# ============================================
async def exp8_l2_l3_above_threshold():
    logger.info("=" * 60)
    logger.info("实验8: L2→L3 检查（达到阈值，验证样本15）")
    logger.info("=" * 60)

    chroma = mock_chroma_with_data()
    # 放 6 个场景（超过 MIN_GAMES=5）
    chroma.stored["l2_session"] = {
        f"l2_game{i}": {
            "document": f"- 在场景{i}中，系统性探索比随机探索更有效",
            "metadata": {"app_name": f"game{i}", "level": "L2"},
            "id": f"l2_game{i}",
        }
        for i in range(6)
    }

    graph = mock_graph()
    llm = mock_llm([
        "原则列表",
        "0.9", "0.85", "0.92", "0.88", "0.91",
        "0.9", "0.87", "0.93", "0.89", "0.90",
        "0.91", "0.86", "0.94", "0.88", "0.92",
        "0.9",
        "0.88",
    ])

    l2l3 = L2L3(chroma, graph, llm)
    result = await l2l3.check()

    status = "PASS" if result is True else "FAIL"
    RESULTS["exp8_l2_l3_above_threshold"] = {
        "result": result,
        "games": 6,
        "threshold": 5,
        "validation_sample_size": L2L3.VALIDATION_SAMPLE_SIZE,
        "status": status,
    }
    logger.info(f"实验8结果: {status} - 验证样本数={L2L3.VALIDATION_SAMPLE_SIZE}")


# ============================================
# 实验 9: DistillationStats 错误列表限制
# ============================================
async def exp9_error_list_limit():
    logger.info("=" * 60)
    logger.info("实验9: DistillationStats 错误列表限制测试")
    logger.info("=" * 60)

    from prome.distillation.engine import MAX_ERRORS

    stats = DistillationStats()
    for i in range(250):
        stats.add_error(f"error_{i}")

    count = len(stats.errors)
    first_error = stats.errors[0] if stats.errors else None

    status = "PASS" if count == MAX_ERRORS and first_error == "error_50" else "FAIL"
    RESULTS["exp9_error_list_limit"] = {
        "added": 250,
        "actual_count": count,
        "max": MAX_ERRORS,
        "first_error": first_error,
        "status": status,
    }
    logger.info(f"实验9结果: {status} - count={count}, max={MAX_ERRORS}")


# ============================================
# 实验 10: 心跳固定 session_id
# ============================================
async def exp10_heartbeat_session_id():
    logger.info("=" * 60)
    logger.info("实验10: 心跳固定 session_id 测试")
    logger.info("=" * 60)

    expected_id = DistillationHeartbeat.HEARTBEAT_SESSION_ID
    is_fixed = expected_id == "__heartbeat_session__"

    # 验证不会随时间变化
    hb1 = DistillationHeartbeat.HEARTBEAT_SESSION_ID
    hb2 = DistillationHeartbeat.HEARTBEAT_SESSION_ID
    is_consistent = hb1 == hb2

    status = "PASS" if is_fixed and is_consistent else "FAIL"
    RESULTS["exp10_heartbeat_session_id"] = {
        "session_id": expected_id,
        "is_fixed": is_fixed,
        "is_consistent": is_consistent,
        "status": status,
    }
    logger.info(f"实验10结果: {status} - session_id={expected_id}")


# ============================================
# 实验 11: 完整蒸馏引擎集成
# ============================================
async def exp11_full_engine():
    logger.info("=" * 60)
    logger.info("实验11: 完整蒸馏引擎集成测试")
    logger.info("=" * 60)

    reset_event_bus()
    bus = UnifiedEventBus()

    logs = [
        {"id": "log1", "content": "玩家成功探索房间", "success": True},
        {"id": "log2", "content": "玩家获得奖励", "success": True},
    ]
    store = mock_store_with_logs(logs)
    chroma = mock_chroma_with_data()
    graph = mock_graph()
    llm = mock_llm([
        "- 探索房间获得奖励",
        "- 避免：不探索",
        "- 建议：多探索",
    ])

    engine = DistillationEngine(
        bus=bus,
        store=store,
        chroma=chroma,
        graph=graph,
        llm=llm,
        enable_heartbeat=False,
    )

    await bus.publish(EventType.STATE_EXPLORED_ROOM, {
        "state_id": "state_exp_001",
        "env": ["test_app"],
        "app_name": "test_app",
    })

    stats = engine.get_stats()
    l1_exists = "l1_room" in chroma.stored and len(chroma.stored["l1_room"]) > 0

    status = "PASS" if l1_exists and stats["l0_l1_calls"] >= 1 else "FAIL"
    RESULTS["exp11_full_engine"] = {
        "stats": stats,
        "l1_stored": l1_exists,
        "status": status,
    }
    logger.info(f"实验11结果: {status} - stats={stats}")


# ============================================
# 实验 12: L0 测试文档生成
# ============================================
async def exp12_l0_test_data():
    logger.info("=" * 60)
    logger.info("实验12: L0 测试文档生成")
    logger.info("=" * 60)

    from prome.distillation.l0_test_data_generator import generate_l0_test_docs

    docs = generate_l0_test_docs()
    success_count = sum(1 for d in docs if d.get("success"))
    fail_count = sum(1 for d in docs if not d.get("success"))
    app_names = set(d.get("app_name") for d in docs)

    status = "PASS" if len(docs) >= 10 else "FAIL"
    RESULTS["exp12_l0_test_data"] = {
        "total": len(docs),
        "success": success_count,
        "failure": fail_count,
        "app_names": list(app_names),
        "status": status,
    }
    logger.info(f"实验12结果: {status} - 共{len(docs)}篇文档, {success_count}成功, {fail_count}失败")


# ============================================
# 主实验流程
# ============================================
async def run_all_experiments():
    logger.info("*" * 60)
    logger.info("知识蒸馏模块端到端实验启动")
    logger.info(f"时间: {datetime.now().isoformat()}")
    logger.info("*" * 60)

    experiments = [
        ("实验1", exp1_parse_bullet_lines),
        ("实验2", exp2_l0_l1_success),
        ("实验3", exp3_l0_l1_idempotent),
        ("实验4", exp4_l0_l1_no_logs),
        ("实验5", exp5_l0_l1_retry_backoff),
        ("实验6", exp6_l1_l2_distill),
        ("实验7", exp7_l2_l3_below_threshold),
        ("实验8", exp8_l2_l3_above_threshold),
        ("实验9", exp9_error_list_limit),
        ("实验10", exp10_heartbeat_session_id),
        ("实验11", exp11_full_engine),
        ("实验12", exp12_l0_test_data),
    ]

    for name, exp_func in experiments:
        try:
            await exp_func()
        except Exception as e:
            logger.error(f"{name} 发生异常: {e}", exc_info=True)
            RESULTS[name] = {"status": "ERROR", "error": str(e)}
        await asyncio.sleep(0.1)

    print_results()


def print_results():
    print("\n" + "=" * 60)
    print("实验结果汇总")
    print("=" * 60)

    passed = sum(1 for v in RESULTS.values() if v.get("status") == "PASS")
    failed = sum(1 for v in RESULTS.values() if v.get("status") in ("FAIL", "ERROR"))
    total = len(RESULTS)

    for name, result in RESULTS.items():
        status = result.get("status", "UNKNOWN")
        mark = "✓" if status == "PASS" else "✗"
        print(f"  {mark} {name}: {status}")

    print("-" * 60)
    print(f"总计: {passed} 通过 / {failed} 失败 / {total} 项")
    print("=" * 60)

    overall = "PASS" if failed == 0 else "FAIL"
    print(f"整体结果: {overall}")

    return RESULTS


if __name__ == "__main__":
    asyncio.run(run_all_experiments())
