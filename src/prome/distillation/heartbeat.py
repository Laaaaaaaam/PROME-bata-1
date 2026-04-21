"""
蒸馏心跳触发机制

解决事件驱动蒸馏的单点故障问题：
- 当事件未发布时，心跳定时检查知识积压
- 积压超过阈值时自动触发蒸馏
- 提供手动触发接口作为最后兜底
"""

import logging
import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger(__name__)


@dataclass
class HeartbeatConfig:
    """心跳配置"""
    
    interval_seconds: float = 300.0
    """心跳检查间隔（秒），默认5分钟"""
    
    l0_backlog_threshold: int = 10
    """L0日志积压阈值，超过此值触发L0→L1蒸馏"""
    
    l1_backlog_threshold: int = 50
    """L1知识积压阈值，超过此值触发L1→L2蒸馏"""
    
    l2_backlog_threshold: int = 5
    """L2知识积压阈值，超过此值触发L2→L3蒸馏检查"""
    
    max_backlog_check_attempts: int = 3
    """最大积压检查次数，防止无限重试"""


class DistillationHeartbeat:
    """
    蒸馏心跳——定时检查未蒸馏知识积压
    
    作为事件驱动蒸馏的补充机制，确保知识不会因事件丢失而停滞。
    """
    
    HEARTBEAT_SESSION_ID = "__heartbeat_session__"
    
    def __init__(
        self,
        engine: Any,
        store: Any,
        chroma: Any,
        config: Optional[HeartbeatConfig] = None,
    ):
        self._engine = engine
        self._store = store
        self._chroma = chroma
        self._config = config or HeartbeatConfig()
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._check_count = 0
        self._last_trigger: Dict[str, str] = {}
        self._distilled_l0_ids: Set[str] = set()
    
    async def start(self):
        """启动心跳检查循环"""
        if self._running:
            logger.warning("DistillationHeartbeat already running")
            return
        
        self._running = True
        self._task = asyncio.create_task(self._heartbeat_loop())
        logger.info(f"DistillationHeartbeat started: interval={self._config.interval_seconds}s")
    
    async def stop(self):
        """停止心跳检查循环"""
        if not self._running:
            return
        
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("DistillationHeartbeat stopped")
    
    async def _heartbeat_loop(self):
        """心跳检查主循环"""
        while self._running:
            try:
                await asyncio.sleep(self._config.interval_seconds)
                await self._check_backlog()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Heartbeat check error: {e}", exc_info=True)
    
    async def _check_backlog(self):
        """检查各层知识积压"""
        self._check_count += 1
        logger.debug(f"Heartbeat check #{self._check_count} started")
        
        # 检查L0→L1积压
        await self._check_l0_backlog()
        
        # 检查L1→L2积压
        await self._check_l1_backlog()
        
        # 检查L2→L3积压
        await self._check_l2_backlog()
    
    async def _check_l0_backlog(self):
        """检查L0日志积压"""
        try:
            backlog_count = self._count_l0_logs()
            if backlog_count >= self._config.l0_backlog_threshold:
                logger.info(
                    f"L0 backlog detected: {backlog_count} logs >= {self._config.l0_backlog_threshold} threshold"
                )
                
                if self._should_trigger("l0_l1"):
                    await self._trigger_l0_l1()
            else:
                logger.debug(f"L0 backlog OK: {backlog_count} < {self._config.l0_backlog_threshold}")
        except Exception as e:
            logger.warning(f"L0 backlog check error: {e}")
    
    async def _check_l1_backlog(self):
        """检查L1知识积压"""
        try:
            backlog_count = self._count_l1_knowledge()
            if backlog_count >= self._config.l1_backlog_threshold:
                logger.info(
                    f"L1 backlog detected: {backlog_count} items >= {self._config.l1_backlog_threshold} threshold"
                )
                
                if self._should_trigger("l1_l2"):
                    await self._trigger_l1_l2()
            else:
                logger.debug(f"L1 backlog OK: {backlog_count} < {self._config.l1_backlog_threshold}")
        except Exception as e:
            logger.warning(f"L1 backlog check error: {e}")
    
    async def _check_l2_backlog(self):
        """检查L2知识积压"""
        try:
            backlog_count = self._count_l2_knowledge()
            if backlog_count >= self._config.l2_backlog_threshold:
                logger.info(
                    f"L2 backlog detected: {backlog_count} items >= {self._config.l2_backlog_threshold} threshold"
                )
                
                if self._should_trigger("l2_l3"):
                    await self._trigger_l2_l3()
            else:
                logger.debug(f"L2 backlog OK: {backlog_count} < {self._config.l2_backlog_threshold}")
        except Exception as e:
            logger.warning(f"L2 backlog check error: {e}")
    
    def _count_l0_logs(self) -> int:
        """统计未蒸馏的L0日志数量（排除已蒸馏的）"""
        try:
            if hasattr(self._store, 'count'):
                total = self._store.count()
                return max(0, total - len(self._distilled_l0_ids))
            elif hasattr(self._store, 'get_all'):
                all_logs = self._store.get_all()
                if not all_logs:
                    return 0
                undistilled = [
                    log for log in all_logs
                    if log.get("id", "") not in self._distilled_l0_ids
                ]
                return len(undistilled)
            return 0
        except Exception as e:
            logger.warning(f"L0 count error: {e}")
            return 0
    
    def _count_l1_knowledge(self) -> int:
        """统计L1知识数量"""
        try:
            if hasattr(self._chroma, 'count'):
                return self._chroma.count(collection_name="l1_room")
            elif hasattr(self._chroma, 'get_collection'):
                collection = self._chroma.get_collection("l1_room")
                return collection.count() if collection else 0
            return 0
        except Exception as e:
            logger.warning(f"L1 count error: {e}")
            return 0
    
    def _count_l2_knowledge(self) -> int:
        """统计L2知识数量"""
        try:
            if hasattr(self._chroma, 'count'):
                return self._chroma.count(collection_name="l2_session")
            elif hasattr(self._chroma, 'get_collection'):
                collection = self._chroma.get_collection("l2_session")
                return collection.count() if collection else 0
            return 0
        except Exception as e:
            logger.warning(f"L2 count error: {e}")
            return 0
    
    def _should_trigger(self, distillation_type: str) -> bool:
        """
        检查是否应该触发蒸馏（防抖动）
        
        如果上次触发时间距现在不足检查间隔的一半，则不触发
        """
        import time
        last_trigger_time = self._last_trigger.get(distillation_type, 0)
        min_interval = self._config.interval_seconds * 0.5
        
        if time.time() - last_trigger_time < min_interval:
            logger.debug(f"{distillation_type} debounce: last trigger too recent")
            return False
        
        return True
    
    async def _trigger_l0_l1(self):
        """触发L0→L1蒸馏"""
        try:
            import time
            self._last_trigger["l0_l1"] = time.time()
            
            latest_logs = self._get_latest_l0_logs(limit=5)
            for log in latest_logs:
                state_id = log.get("state_id", "")
                log_id = log.get("id", "")
                env = log.get("env", [])
                app_name = log.get("app_name", "unknown")
                if state_id and log_id not in self._distilled_l0_ids:
                    await self._engine.manual_distill_l0_l1(state_id, env, app_name)
                    self._distilled_l0_ids.add(log_id)
            
            logger.info(f"L0→L1 heartbeat distillation triggered for {len(latest_logs)} logs")
        except Exception as e:
            logger.error(f"L0→L1 heartbeat trigger error: {e}")
    
    async def _trigger_l1_l2(self):
        """触发L1→L2蒸馏"""
        try:
            import time
            self._last_trigger["l1_l2"] = time.time()
            
            await self._engine.manual_distill_l1_l2(
                self.HEARTBEAT_SESSION_ID, "auto"
            )
            
            logger.info("L1→L2 heartbeat distillation triggered")
        except Exception as e:
            logger.error(f"L1→L2 heartbeat trigger error: {e}")
    
    async def _trigger_l2_l3(self):
        """触发L2→L3蒸馏检查"""
        try:
            import time
            self._last_trigger["l2_l3"] = time.time()
            
            await self._engine.manual_check_l2_l3()
            
            logger.info("L2→L3 heartbeat distillation check triggered")
        except Exception as e:
            logger.error(f"L2→L3 heartbeat trigger error: {e}")
    
    def _get_latest_l0_logs(self, limit: int = 5) -> List[Dict[str, Any]]:
        """获取最新的L0日志"""
        try:
            if hasattr(self._store, 'get_all'):
                all_logs = self._store.get_all()
                if all_logs:
                    return all_logs[-limit:]
            return []
        except Exception as e:
            logger.warning(f"Get latest L0 logs error: {e}")
            return []
    
    def get_stats(self) -> Dict[str, Any]:
        """获取心跳统计信息"""
        return {
            "running": self._running,
            "check_count": self._check_count,
            "interval_seconds": self._config.interval_seconds,
            "last_triggers": self._last_trigger.copy(),
            "thresholds": {
                "l0": self._config.l0_backlog_threshold,
                "l1": self._config.l1_backlog_threshold,
                "l2": self._config.l2_backlog_threshold,
            }
        }
