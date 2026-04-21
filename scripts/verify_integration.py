import asyncio
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class IntegrationVerifier:
    def __init__(self):
        self.results: List[Dict[str, Any]] = []
        self.passed = 0
        self.failed = 0

    def check(self, name: str, condition: bool, message: str = "") -> bool:
        result = {
            "name": name,
            "passed": condition,
            "message": message,
        }
        self.results.append(result)

        if condition:
            self.passed += 1
            logger.info(f"✓ {name}")
        else:
            self.failed += 1
            logger.error(f"✗ {name}: {message}")

        return condition

    async def verify_imports(self) -> bool:
        try:
            from prome.meta.controller import MetaController, MetaConfig
            from prome.meta.health import HealthChecker
            from prome.meta.shutdown import GracefulShutdown
            from prome.meta.rl_stub import RLStub
            from prome.adapter.claw_compat import ClawEngineAdapter

            self.check("import_meta_controller", True)
            self.check("import_health_checker", True)
            self.check("import_shutdown", True)
            self.check("import_rl_stub", True)
            self.check("import_claw_compat", True)
            return True
        except ImportError as e:
            self.check("imports", False, str(e))
            return False

    async def verify_controller_init(self) -> bool:
        try:
            from prome.meta.controller import MetaController, MetaConfig

            cfg = MetaConfig(
                db_path="data/test_verify.db",
                chroma_path="data/test_chroma_verify",
                env=["test"],
                max_loop_hz=1.0,
            )
            ctrl = MetaController(cfg)

            self.check("controller_init", True)
            self.check("controller_has_store", hasattr(ctrl, "store"))
            self.check("controller_has_chroma", hasattr(ctrl, "chroma"))
            self.check("controller_has_graph", hasattr(ctrl, "graph"))
            self.check("controller_has_perception", hasattr(ctrl, "perception"))
            self.check("controller_has_state", hasattr(ctrl, "state"))

            return True
        except Exception as e:
            self.check("controller_init", False, str(e))
            return False

    async def verify_state_machine(self) -> bool:
        try:
            from prome.meta.controller import EngineStateMachine

            sm = EngineStateMachine()

            self.check("state_machine_init", sm.state == "idle")
            self.check("state_machine_can_transition", sm.can_transition("running"))

            await sm.transition("running")
            self.check("state_machine_transition", sm.state == "running")

            return True
        except Exception as e:
            self.check("state_machine", False, str(e))
            return False

    async def verify_health_checker(self) -> bool:
        try:
            from prome.meta.controller import MetaController, MetaConfig
            from prome.meta.health import HealthChecker

            cfg = MetaConfig(
                db_path="data/test_health.db",
                chroma_path="data/test_chroma_health",
                env=["test"],
            )
            ctrl = MetaController(cfg)
            hc = HealthChecker(ctrl)

            self.check("health_checker_init", True)

            result = await hc.check()
            self.check("health_checker_returns_dict", isinstance(result, dict))
            self.check("health_checker_has_healthy_key", "healthy" in result)

            return True
        except Exception as e:
            self.check("health_checker", False, str(e))
            return False

    async def verify_shutdown(self) -> bool:
        try:
            from prome.meta.shutdown import GracefulShutdown

            gs = GracefulShutdown(timeout=5.0)

            self.check("shutdown_init", True)
            self.check("shutdown_has_timeout", gs.timeout == 5.0)
            self.check("shutdown_not_started", not gs.is_shutdown_requested)

            return True
        except Exception as e:
            self.check("shutdown", False, str(e))
            return False

    async def verify_rl_stub(self) -> bool:
        try:
            from prome.meta.rl_stub import RLStub, RLState, RLAction, RLReward

            rl = RLStub()
            state = RLState(state_id="test", features={})
            action = await rl.select_action(state)

            self.check("rl_stub_init", True)
            self.check("rl_stub_select_action", action is not None)

            reward = RLReward(value=1.0, info={})
            await rl.update(state, action, reward)

            stats = rl.get_stats()
            self.check("rl_stub_update", stats["total_updates"] == 1)

            return True
        except Exception as e:
            self.check("rl_stub", False, str(e))
            return False

    async def verify_claw_compat(self) -> bool:
        try:
            from prome.meta.controller import MetaController, MetaConfig
            from prome.adapter.claw_compat import ClawEngineAdapter

            cfg = MetaConfig(
                db_path="data/test_compat.db",
                chroma_path="data/test_chroma_compat",
                env=["test"],
            )
            ctrl = MetaController(cfg)
            adapter = ClawEngineAdapter(ctrl)

            self.check("claw_compat_init", True)
            self.check("claw_compat_has_controller", adapter.c is ctrl)
            self.check("claw_compat_not_running", not adapter.is_running)

            return True
        except Exception as e:
            self.check("claw_compat", False, str(e))
            return False

    async def verify_start_stop(self) -> bool:
        try:
            from prome.meta.controller import MetaController, MetaConfig

            cfg = MetaConfig(
                db_path="data/test_start_stop.db",
                chroma_path="data/test_chroma_start_stop",
                env=["test"],
                max_loop_hz=1.0,
            )
            ctrl = MetaController(cfg)

            await ctrl.start()
            self.check("start_stop_started", ctrl.task is not None)
            self.check("start_stop_task_running", not ctrl.task.done())

            await asyncio.sleep(0.5)

            await ctrl.stop()
            self.check("start_stop_stopped", ctrl.task.done())

            return True
        except Exception as e:
            self.check("start_stop", False, str(e))
            return False

    async def verify_idempotent_stop(self) -> bool:
        try:
            from prome.meta.controller import MetaController, MetaConfig

            cfg = MetaConfig(
                db_path="data/test_idempotent.db",
                chroma_path="data/test_chroma_idempotent",
                env=["test"],
            )
            ctrl = MetaController(cfg)

            await ctrl.start()
            await asyncio.sleep(0.2)

            await ctrl.stop()
            self.check("idempotent_first_stop", ctrl.task.done())

            await ctrl.stop()
            self.check("idempotent_second_stop", True)

            return True
        except Exception as e:
            self.check("idempotent_stop", False, str(e))
            return False

    async def run_all(self) -> Dict[str, Any]:
        logger.info("=" * 60)
        logger.info("Starting Integration Verification")
        logger.info("=" * 60)

        await self.verify_imports()
        await self.verify_controller_init()
        await self.verify_state_machine()
        await self.verify_health_checker()
        await self.verify_shutdown()
        await self.verify_rl_stub()
        await self.verify_claw_compat()
        await self.verify_start_stop()
        await self.verify_idempotent_stop()

        logger.info("=" * 60)
        logger.info(f"Results: {self.passed} passed, {self.failed} failed")
        logger.info("=" * 60)

        return {
            "passed": self.passed,
            "failed": self.failed,
            "total": self.passed + self.failed,
            "success": self.failed == 0,
            "results": self.results,
        }


async def main():
    verifier = IntegrationVerifier()
    result = await verifier.run_all()

    if result["success"]:
        logger.info("All integration tests passed!")
        sys.exit(0)
    else:
        logger.error(f"Integration tests failed: {result['failed']} failures")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
