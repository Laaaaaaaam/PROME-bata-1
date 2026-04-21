import logging
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field

from .l0_to_l1 import L0L1
from .l1_to_l2 import L1L2
from .l2_to_l3 import L2L3
from .heartbeat import DistillationHeartbeat, HeartbeatConfig
from ..core.event_bus import UnifiedEventBus, EventType

logger = logging.getLogger(__name__)


MAX_ERRORS = 200
HEARTBEAT_SESSION_ID = "__heartbeat__"


@dataclass
class DistillationStats:
    l0_l1_calls: int = 0
    l1_l2_calls: int = 0
    l2_l3_calls: int = 0
    l0_l1_success: int = 0
    l1_l2_success: int = 0
    l2_l3_success: int = 0
    errors: List[str] = field(default_factory=list)

    def add_error(self, msg: str) -> None:
        self.errors.append(msg)
        if len(self.errors) > MAX_ERRORS:
            self.errors = self.errors[-MAX_ERRORS:]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "l0_l1_calls": self.l0_l1_calls,
            "l1_l2_calls": self.l1_l2_calls,
            "l2_l3_calls": self.l2_l3_calls,
            "l0_l1_success": self.l0_l1_success,
            "l1_l2_success": self.l1_l2_success,
            "l2_l3_success": self.l2_l3_success,
            "errors": self.errors.copy(),
        }


class DistillationEngine:
    def __init__(
        self,
        bus: UnifiedEventBus,
        store: Any,
        chroma: Any,
        graph: Any,
        llm: Any,
        enable_heartbeat: bool = True,
        heartbeat_config: Optional[HeartbeatConfig] = None,
    ):
        self.l0_l1 = L0L1(store, chroma, llm)
        self.l1_l2 = L1L2(chroma, llm)
        self.l2_l3 = L2L3(chroma, graph, llm)
        self._stats = DistillationStats()
        self._bus = bus
        self._store = store
        self._chroma = chroma

        bus.subscribe_sync(EventType.STATE_EXPLORED_ROOM, self.on_room)
        bus.subscribe_sync(EventType.STATE_EXPLORED_100, self.on_room)
        bus.subscribe_sync(EventType.GAME_SESSION_END, self.on_session)
        logger.info("DistillationEngine subscribed to UnifiedEventBus")
        
        if enable_heartbeat:
            self._heartbeat = DistillationHeartbeat(
                engine=self,
                store=store,
                chroma=chroma,
                config=heartbeat_config,
            )
            logger.info("DistillationHeartbeat initialized")
        else:
            self._heartbeat = None
            logger.info("DistillationHeartbeat disabled")

    @property
    def stats(self) -> DistillationStats:
        return self._stats

    def get_stats(self) -> Dict[str, Any]:
        return self._stats.to_dict()

    async def on_room(self, data: Dict[str, Any]) -> None:
        self._stats.l0_l1_calls += 1
        try:
            state_id = data.get("state_id")
            env = data.get("env", [])
            app_name = data.get("app_name", "unknown")
            if not state_id:
                logger.warning("on_room called without state_id")
                return

            logger.info(f"L0→L1 distillation triggered for state {state_id[:12]}")
            result = await self.l0_l1.distill(state_id, env, app_name)
            if result:
                self._stats.l0_l1_success += 1
                logger.info(f"L0→L1 distillation completed: {result}")
                self._bus.publish_nowait("distill.l0_l1", {"state_id": state_id[:12], "result": str(result)})
            else:
                logger.warning(f"L0→L1 distillation returned None for state {state_id[:12]}")
        except Exception as e:
            error_msg = f"L0→L1 distillation error: {e}"
            logger.error(error_msg, exc_info=True)
            self._stats.add_error(error_msg)

    async def on_session(self, data: Dict[str, Any]) -> None:
        self._stats.l1_l2_calls += 1
        self._stats.l2_l3_calls += 1
        try:
            session_id = data.get("session_id")
            app_name = data.get("app_name", "unknown")
            if not session_id:
                logger.warning("on_session called without session_id")
                return

            logger.info(f"L1→L2 distillation triggered for session {session_id[:12]}")
            result = await self.l1_l2.distill(session_id, app_name)
            if result:
                self._stats.l1_l2_success += 1
                logger.info(f"L1→L2 distillation completed: {result}")
                self._bus.publish_nowait("distill.l1_l2", {"session_id": session_id[:12], "result": str(result)})
            else:
                logger.warning(f"L1→L2 distillation returned None for session {session_id[:12]}")

            logger.info("L2→L3 distillation check triggered")
            check_result = await self.l2_l3.check()
            if check_result:
                self._stats.l2_l3_success += 1
                logger.info("L2→L3 distillation completed: cross-game principles generated")
                self._bus.publish_nowait("distill.l2_l3", {"result": "cross-game principles generated"})
            else:
                logger.debug("L2→L3 distillation skipped: not enough games")
        except Exception as e:
            error_msg = f"L1→L2/L2→L3 distillation error: {e}"
            logger.error(error_msg, exc_info=True)
            self._stats.add_error(error_msg)

    async def manual_distill_l0_l1(self, state_id: str, env: List[str], app_name: str = "unknown") -> Optional[str]:
        self._stats.l0_l1_calls += 1
        try:
            result = await self.l0_l1.distill(state_id, env, app_name)
            if result:
                self._stats.l0_l1_success += 1
            return result
        except Exception as e:
            error_msg = f"Manual L0→L1 distillation error: {e}"
            logger.error(error_msg, exc_info=True)
            self._stats.add_error(error_msg)
            return None

    async def manual_distill_l1_l2(self, session_id: str, app_name: str) -> Optional[str]:
        self._stats.l1_l2_calls += 1
        try:
            result = await self.l1_l2.distill(session_id, app_name)
            if result:
                self._stats.l1_l2_success += 1
            return result
        except Exception as e:
            error_msg = f"Manual L1→L2 distillation error: {e}"
            logger.error(error_msg, exc_info=True)
            self._stats.add_error(error_msg)
            return None

    async def manual_check_l2_l3(self) -> bool:
        self._stats.l2_l3_calls += 1
        try:
            result = await self.l2_l3.check()
            if result:
                self._stats.l2_l3_success += 1
            return result
        except Exception as e:
            error_msg = f"Manual L2→L3 distillation error: {e}"
            logger.error(error_msg, exc_info=True)
            self._stats.add_error(error_msg)
            return False
    
    async def start_heartbeat(self) -> None:
        """启动心跳检查（如果已启用）"""
        if self._heartbeat:
            await self._heartbeat.start()
        else:
            logger.warning("Cannot start heartbeat: heartbeat is disabled")
    
    async def stop_heartbeat(self) -> None:
        """停止心跳检查"""
        if self._heartbeat:
            await self._heartbeat.stop()
        else:
            logger.warning("Cannot stop heartbeat: heartbeat is disabled")
    
    def get_heartbeat_stats(self) -> Optional[Dict[str, Any]]:
        """获取心跳统计信息"""
        if self._heartbeat:
            return self._heartbeat.get_stats()
        return None
