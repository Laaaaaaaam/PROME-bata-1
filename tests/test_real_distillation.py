"""
Phase 0 真实环境验证脚本

目标：
1. 使用真实 LLM + Chroma 验证蒸馏链路
2. 触发 L0→L1→L2 完整蒸馏流程
3. 观察每一步的运行情况
4. 生成验证报告

使用方式：
    python tests/test_real_distillation.py
"""

import asyncio
import logging
import os
import sys
import tempfile
import time
from datetime import datetime
from typing import Any, Dict, List

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("real_distillation_test")


class ValidationResult:
    """验证结果记录器"""
    
    def __init__(self):
        self.steps: List[Dict[str, Any]] = []
        self.start_time = time.time()
    
    def record(self, step_name: str, success: bool, details: str = "", data: Any = None):
        self.steps.append({
            "name": step_name,
            "success": success,
            "details": details,
            "data": data,
            "timestamp": datetime.now().isoformat(),
        })
    
    def generate_report(self) -> str:
        duration = time.time() - self.start_time
        passed = sum(1 for s in self.steps if s["success"])
        failed = sum(1 for s in self.steps if not s["success"])
        total = len(self.steps)
        
        report = []
        report.append("=" * 70)
        report.append("Phase 0 真实环境验证报告")
        report.append("=" * 70)
        report.append(f"验证时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"验证耗时: {duration:.2f} 秒")
        report.append("")
        
        report.append("验证步骤详情:")
        report.append("-" * 70)
        for i, step in enumerate(self.steps, 1):
            mark = "✅" if step["success"] else "❌"
            report.append(f"  {mark} 步骤 {i}: {step['name']}")
            if step["details"]:
                report.append(f"     详情: {step['details']}")
            report.append("")
        
        report.append("=" * 70)
        report.append(f"总计: {passed} 通过 / {failed} 失败 / {total} 项")
        report.append("=" * 70)
        
        if failed == 0:
            report.append("结论: 真实环境验证通过，蒸馏链路已完全打通")
        else:
            report.append(f"结论: 验证失败 {failed} 项，需要修复")
            report.append("")
            report.append("失败项:")
            for step in self.steps:
                if not step["success"]:
                    report.append(f"  - {step['name']}: {step['details']}")
        
        return "\n".join(report)


async def main():
    """主验证流程"""
    result = ValidationResult()
    
    logger.info("*" * 70)
    logger.info("Phase 0 真实环境验证启动")
    logger.info("*" * 70)
    
    # ==========================================
    # 步骤 1: 初始化 LLM Provider
    # ==========================================
    logger.info("=" * 70)
    logger.info("步骤 1: 初始化 LLM Provider")
    logger.info("=" * 70)
    
    try:
        from prome.llm.provider import LLMProvider
        llm = LLMProvider()
        logger.info(f"  LLM Provider 初始化成功")
        logger.info(f"  Model: {llm.model}")
        logger.info(f"  Base URL: {llm.base_url}")
        
        # 验证 API Key 格式
        if llm.api_key and llm.api_key.startswith("ark-"):
            logger.info("  API Key 格式正确 (ark- 开头)")
            result.record("LLM Provider 初始化", True, f"Model: {llm.model}")
        else:
            logger.warning("  API Key 可能未正确配置")
            result.record("LLM Provider 初始化", False, "API Key 未正确配置")
            logger.info("\n⚠️ 请确保 .env 中配置了正确的火山引擎 API Key")
            return
    except Exception as e:
        logger.error(f"  LLM Provider 初始化失败: {e}")
        result.record("LLM Provider 初始化", False, str(e))
        logger.info("\n⚠️ 请确保 .env 中配置了火山引擎 API")
        return
    
    # ==========================================
    # 步骤 2: 初始化本地 Chroma
    # ==========================================
    logger.info("=" * 70)
    logger.info("步骤 2: 初始化本地 Chroma")
    logger.info("=" * 70)
    
    chroma_path = os.path.join(PROJECT_ROOT, "data", "chroma_distillation_test")
    
    try:
        import chromadb
        chroma_client = chromadb.PersistentClient(path=chroma_path)
        logger.info(f"  Chroma 初始化成功: {chroma_path}")
        
        # 包装为蒸馏系统适配接口
        from prome.core.chroma_adapter import ChromaAdapter
        chroma = ChromaAdapter(chroma_client)
        
        # 创建集合（验证适配器工作正常）
        l1_collection = await chroma.get_collection("l1_room")
        l2_collection = await chroma.get_collection("l2_session")
        logger.info(f"  集合创建成功: l1_room, l2_session")
        
        result.record("Chroma 初始化", True, f"Path: {chroma_path}")
    except Exception as e:
        logger.error(f"  Chroma 初始化失败: {e}")
        result.record("Chroma 初始化", False, str(e))
        return
    
    # ==========================================
    # 步骤 3: 初始化 SQLiteStore
    # ==========================================
    logger.info("=" * 70)
    logger.info("步骤 3: 初始化 SQLiteStore")
    logger.info("=" * 70)
    
    db_path = os.path.join(PROJECT_ROOT, "data", "test_distillation.db")
    
    try:
        from prome.world_state.sqlite_store import SQLiteStore
        sqlite_store = SQLiteStore(path=db_path)
        await sqlite_store.initialize()
        logger.info(f"  SQLiteStore 初始化成功: {db_path}")
        
        result.record("SQLiteStore 初始化", True, f"Path: {db_path}")
    except Exception as e:
        logger.error(f"  SQLiteStore 初始化失败: {e}")
        result.record("SQLiteStore 初始化", False, str(e))
        return
    
    # ==========================================
    # 步骤 4: 初始化 UnifiedLogStore
    # ==========================================
    logger.info("=" * 70)
    logger.info("步骤 4: 初始化 UnifiedLogStore")
    logger.info("=" * 70)
    
    try:
        from prome.knowledge.log_store_adapter import UnifiedLogStore
        log_store = UnifiedLogStore(sqlite_store)
        logger.info("  UnifiedLogStore 初始化成功")
        
        result.record("UnifiedLogStore 初始化", True)
    except Exception as e:
        logger.error(f"  UnifiedLogStore 初始化失败: {e}")
        result.record("UnifiedLogStore 初始化", False, str(e))
        return
    
    # ==========================================
    # 步骤 5: 写入测试 L0 日志（模拟学习系统产出）
    # ==========================================
    logger.info("=" * 70)
    logger.info("步骤 5: 写入测试 L0 日志（模拟学习系统产出）")
    logger.info("=" * 70)
    
    state_id = f"test_{int(time.time())}"
    app_name = "宝箱房间攻略"
    
    tutorial_content = (
        f"游戏：{app_name}\n"
        f"教程：宝箱房间完整攻略\n"
        f"步骤1：检查环境\n"
        f"  先检查房间四个角落，确认没有陷阱\n"
        f"步骤2：打开宝箱\n"
        f"  使用正确的钥匙打开宝箱\n"
        f"步骤3：收集奖励\n"
        f"  获得金币和装备\n"
        f"步骤4：安全离开\n"
        f"  确认没有触发警报后离开房间\n"
    )
    
    try:
        await log_store.save_log(
            log_id=f"tutorial_{state_id}",
            log_content=tutorial_content,
            log_type="L0"
        )
        logger.info(f"  L0 日志写入成功: state_id={state_id}")
        logger.info(f"  内容预览: {tutorial_content[:50]}...")
        
        # 验证读取
        logs = await log_store.get_logs(state_id, "L0")
        logger.info(f"  读取到 {len(logs)} 条 L0 日志")
        
        if len(logs) > 0:
            result.record("L0 日志写入和读取", True, f"日志数: {len(logs)}")
        else:
            result.record("L0 日志写入和读取", False, "写入后无法读取")
            return
    except Exception as e:
        logger.error(f"  L0 日志写入失败: {e}")
        result.record("L0 日志写入和读取", False, str(e))
        return
    
    # ==========================================
    # 步骤 6: 初始化事件总线和 DistillationEngine
    # ==========================================
    logger.info("=" * 70)
    logger.info("步骤 6: 初始化事件总线和 DistillationEngine")
    logger.info("=" * 70)
    
    try:
        from prome.core.event_bus import UnifiedEventBus, reset_event_bus
        from prome.distillation import DistillationEngine
        
        reset_event_bus()
        bus = UnifiedEventBus()
        
        engine = DistillationEngine(
            bus=bus,
            store=log_store,
            chroma=chroma,
            graph=None,
            llm=llm,
            enable_heartbeat=False,
        )
        
        logger.info("  DistillationEngine 初始化成功")
        logger.info(f"  L0L1: {engine.l0_l1 is not None}")
        logger.info(f"  L1L2: {engine.l1_l2 is not None}")
        logger.info(f"  L2L3: {engine.l2_l3 is not None}")
        
        result.record("DistillationEngine 初始化", True)
    except Exception as e:
        logger.error(f"  DistillationEngine 初始化失败: {e}")
        result.record("DistillationEngine 初始化", False, str(e))
        return
    
    # ==========================================
    # 步骤 7: 触发 L0→L1 蒸馏（使用真实 LLM）
    # ==========================================
    logger.info("=" * 70)
    logger.info("步骤 7: 触发 L0→L1 蒸馏（使用真实 LLM）")
    logger.info("=" * 70)
    
    try:
        logger.info("  正在调用 LLM 进行 L0→L1 蒸馏...")
        
        l1_doc_id = await engine.l0_l1.distill(
            sid=state_id,
            env=[app_name],
            app_name=app_name,
        )
        
        if l1_doc_id:
            logger.info(f"  ✅ L0→L1 蒸馏成功!")
            logger.info(f"  L1 文档 ID: {l1_doc_id}")
            
            result.record("L0→L1 蒸馏", True, f"Doc ID: {l1_doc_id}")
        else:
            logger.warning("  ⚠️ L0→L1 蒸馏返回 None")
            result.record("L0→L1 蒸馏", False, "返回 None")
    except Exception as e:
        logger.error(f"  L0→L1 蒸馏失败: {e}")
        result.record("L0→L1 蒸馏", False, str(e))
    
    # ==========================================
    # 步骤 8: 验证 Chroma 中 L1 文档
    # ==========================================
    logger.info("=" * 70)
    logger.info("步骤 8: 验证 Chroma 中 L1 文档")
    logger.info("=" * 70)
    
    try:
        l1_docs = await chroma.query("l1_room", "", n_results=100)
        
        if l1_docs and len(l1_docs) > 0:
            doc_count = len(l1_docs)
            logger.info(f"  ✅ Chroma 中有 {doc_count} 个 L1 文档")
            for i, doc in enumerate(l1_docs[:3]):
                content = doc.get("document", "")
                logger.info(f"  文档 {i+1}: {content[:100]}...")
            
            result.record("Chroma L1 文档验证", True, f"文档数: {doc_count}")
        else:
            logger.warning("  ⚠️ Chroma 中没有 L1 文档")
            result.record("Chroma L1 文档验证", False, "无文档")
    except Exception as e:
        logger.error(f"  Chroma L1 文档验证失败: {e}")
        result.record("Chroma L1 文档验证", False, str(e))
    
    # ==========================================
    # 步骤 9: 触发 L1→L2 蒸馏（如果 L1 存在）
    # ==========================================
    logger.info("=" * 70)
    logger.info("步骤 9: 触发 L1→L2 蒸馏")
    logger.info("=" * 70)
    
    try:
        logger.info("  正在调用 L1→L2 蒸馏...")
        
        l2_doc_id = await engine.l1_l2.distill(
            session_id=state_id,
            app_name=app_name,
        )
        
        if l2_doc_id:
            logger.info(f"  ✅ L1→L2 蒸馏成功!")
            logger.info(f"  L2 文档 ID: {l2_doc_id}")
            
            # 验证 L2 文档
            l2_docs = await chroma.query("l2_session", "", n_results=10)
            if l2_docs:
                for i, doc in enumerate(l2_docs[:3]):
                    content = doc.get("document", "")
                    logger.info(f"  L2 知识 {i+1}: {content[:100]}...")
            
            result.record("L1→L2 蒸馏", True, f"Doc ID: {l2_doc_id}")
        else:
            logger.warning("  ⚠️ L1→L2 蒸馏返回 None（可能 L1 文档不足）")
            result.record("L1→L2 蒸馏", False, "返回 None，L1 文档不足")
    except Exception as e:
        logger.error(f"  L1→L2 蒸馏失败: {e}")
        result.record("L1→L2 蒸馏", False, str(e))
    
    # ==========================================
    # 步骤 10: 生成验证报告
    # ==========================================
    report = result.generate_report()
    
    print("\n")
    print(report)
    
    # 保存报告
    report_path = os.path.join(PROJECT_ROOT, "data", f"validation_report_{int(time.time())}.md")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    
    logger.info(f"\n报告已保存到: {report_path}")
    
    # 清理
    await sqlite_store.close()
    logger.info("SQLiteStore 已关闭")


if __name__ == "__main__":
    asyncio.run(main())
