import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Optional, List, Dict
from uuid import uuid4

from ..world_state.sqlite_store import SQLiteStore
from ..world_state.graph_manager import GraphManager
from ..memory.chroma_vector_db import ChromaVectorDB
from ..memory.manager import MemoryManagerImpl
from ..brains.archivist import Archivist
from ..brains.planner import Planner, NoPlanError
from ..brains.actor import Actor
from ..perception.pipeline import PerceptionPipeline
from ..llm.provider import LLMProvider
from ..skills.self_writer import SkillSelfWriter
from ..skills.registry import SkillRegistryImpl
from ..core.event_bus import UnifiedEventBus, EventType, get_event_bus
from ..core.exploration_tracker import ExplorationTracker

logger = logging.getLogger(__name__)


@dataclass
class MetaConfig:
    db_path: str = "data/world_state.db"
    chroma_path: str = "data/chroma_db"
    env: list[str] = field(default_factory=lambda: ["default"])
    max_loop_hz: float = 10.0
    llm_timeout: float = 15.0
    goal_check_interval: int = 5  # 每 N 帧检测一次目标


class EngineStateMachine:
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"

    _VALID_TRANSITIONS = {
        IDLE: {RUNNING},
        RUNNING: {PAUSED, STOPPED, ERROR},
        PAUSED: {RUNNING, STOPPED},
        ERROR: {STOPPED, IDLE},
        STOPPED: {IDLE, STOPPED},
    }

    def __init__(self):
        self._state = self.IDLE
        self._lock = asyncio.Lock()

    @property
    def state(self) -> str:
        return self._state

    def can_transition(self, target: str) -> bool:
        return target in self._VALID_TRANSITIONS.get(self._state, set())

    async def transition(self, target: str) -> None:
        async with self._lock:
            if not self.can_transition(target):
                raise ValueError(f"Invalid transition: {self._state} -> {target}")
            self._state = target
            logger.info(f"Engine state: {self._state}")


class LLMClient:
    def __init__(self, provider: Optional[LLMProvider] = None):
        self.provider = provider or LLMProvider()
        self.temperature = 0.7

    async def chat(self, prompt: str, temperature: Optional[float] = None) -> str:
        temperature = temperature if temperature is not None else self.temperature
        try:
            return await asyncio.wait_for(
                asyncio.get_event_loop().run_in_executor(
                    None, lambda: self.provider.generate(prompt, temperature=temperature)
                ),
                timeout=10.0,
            )
        except asyncio.TimeoutError:
            raise TimeoutError("LLM chat timed out after 10 seconds")


class LLMAdapter:
    def __init__(self, client, timeout: float = 15.0):
        self._client = client
        self._timeout = timeout

    async def chat(self, prompt: str, temperature: float = 0.0) -> str:
        return await asyncio.wait_for(
            self._client.chat(prompt, temperature=temperature),
            timeout=self._timeout
        )


class SessionManager:
    def __init__(self, event_bus: UnifiedEventBus):
        self._event_bus = event_bus
        self._session_id: Optional[str] = None
        self._start_time: Optional[float] = None
        self._app_name: str = "unknown"
        self._lock = asyncio.Lock()

    @property
    def session_id(self) -> Optional[str]:
        return self._session_id

    @property
    def app_name(self) -> str:
        return self._app_name

    @app_name.setter
    def app_name(self, value: str) -> None:
        self._app_name = value

    @property
    def is_active(self) -> bool:
        return self._session_id is not None

    async def start_session(self, app_name: str = "unknown") -> str:
        async with self._lock:
            self._session_id = uuid4().hex
            self._start_time = time.time()
            self._app_name = app_name
            logger.info(f"Session started: {self._session_id}")
            return self._session_id

    async def end_session(self, app_name: str = "unknown", metadata: Optional[dict] = None) -> None:
        async with self._lock:
            if self._session_id is None:
                return
            duration = time.time() - self._start_time if self._start_time else 0
            payload = {
                "session_id": self._session_id,
                "app_name": app_name,
                "duration": duration,
                "metadata": metadata or {}
            }
            await self._event_bus.publish(
                EventType.GAME_SESSION_END,
                payload,
                source="SessionManager"
            )
            logger.info(f"Session ended: {self._session_id}, duration={duration:.2f}s")
            self._session_id = None
            self._start_time = None


class MouseAutomation:
    def click(self, x: int, y: int) -> bool:
        try:
            import pyautogui
            pyautogui.click(x, y)
            return True
        except Exception as e:
            logger.error(f"Click failed: {e}")
            return False

    def type_text(self, text: str) -> bool:
        try:
            import pyautogui
            pyautogui.typewrite(text)
            return True
        except Exception as e:
            logger.error(f"Type failed: {e}")
            return False

    def scroll(self, clicks: int, x: int, y: int) -> bool:
        try:
            import pyautogui
            pyautogui.scroll(clicks, x, y)
            return True
        except Exception as e:
            logger.error(f"Scroll failed: {e}")
            return False


class WorldStateGraph:
    def __init__(self, store: SQLiteStore):
        self.store = store
        self._graph_manager: Optional[GraphManager] = None

    async def initialize(self) -> None:
        self._graph_manager = GraphManager(self.store.path)
        await self._graph_manager.init()

    async def get_or_create(
        self, state_id: str, elements: list, env: list[str]
    ) -> tuple:
        if self._graph_manager is None:
            raise RuntimeError("Graph not initialized")
        from ..world_state.state_node import Element
        parsed_elements = [Element(**e) if isinstance(e, dict) else e for e in elements]
        return await self._graph_manager.get_or_create_state(parsed_elements, env)

    async def get_unexplored(self, state_id: str) -> list:
        if self._graph_manager is None:
            return []
        return await self._graph_manager.get_unexplored_edges_from(state_id)

    async def get_all(self, state_id: str) -> list:
        if self._graph_manager is None:
            return []
        return await self._graph_manager.store.get_edges_from(state_id)

    async def inc_visit(self, edge_id: str, reward: float) -> None:
        if self._graph_manager is None:
            return
        edge = await self._graph_manager.store.get_edge(edge_id)
        if edge:
            edge.visits += 1
            edge.avg_reward = (edge.avg_reward * (edge.visits - 1) + reward) / edge.visits
            await self._graph_manager.store.save_edge(edge)


from ..core.storage_manager import StorageManager
from ..core.execution_manager import ExecutionManager
from ..core.learning_manager import LearningManager
from ..core.task import Task, TaskStatus


class MetaController:
    """元控制器 - 仅负责协调和生命周期"""

    def __init__(self, cfg: MetaConfig):
        self.cfg = cfg
        self.state = EngineStateMachine()
        self.shutdown_event = asyncio.Event()
        self.task: Optional[asyncio.Task] = None
        self._initialized = False

        self.storage = StorageManager(cfg.db_path, cfg.chroma_path)
        self._session_manager = SessionManager(get_event_bus())
        self._exploration_tracker = ExplorationTracker()

        self.memory_manager: Optional[MemoryManagerImpl] = None
        self.skill_registry: Optional[SkillRegistryImpl] = None
        self.execution_manager: Optional[ExecutionManager] = None
        self.learning_manager: Optional[LearningManager] = None
        self.perception: Optional[PerceptionPipeline] = None

    @property
    def distillation_engine(self):
        return self.learning_manager.distillation_engine if self.learning_manager else None

    @property
    def event_bus(self) -> UnifiedEventBus:
        return get_event_bus()

    @property
    def exploration_tracker(self) -> ExplorationTracker:
        return self._exploration_tracker

    @property
    def session_manager(self) -> SessionManager:
        return self._session_manager

    async def start(self, run_loop: bool = True) -> None:
        if self._initialized:
            return

        # Allow restart from STOPPED state by transitioning to IDLE first
        if self.state.state == EngineStateMachine.STOPPED:
            await self.state.transition(EngineStateMachine.IDLE)

        await self.storage.initialize()

        llm_provider = LLMProvider()
        self.execution_manager = ExecutionManager(
            store=self.storage.store,
            llm_provider=llm_provider,
        )
        self.execution_manager.initialize_llm()
        self.execution_manager.set_graph(self.storage.graph)

        from ..brains.mouse_adapter import PyAutoGUIMouseAdapter
        self.execution_manager.set_actor(Actor(PyAutoGUIMouseAdapter()))

        self.learning_manager = LearningManager(
            event_bus=get_event_bus(),
            store=self.storage.store,
            chroma=self.storage.chroma,
            graph=self.storage.graph,
            llm_adapter=self.execution_manager.llm_adapter,
        )
        self.learning_manager.initialize_distillation()

        self.memory_manager = MemoryManagerImpl()
        self.skill_registry = SkillRegistryImpl()

        self.perception = PerceptionPipeline()
        await self.perception.warmup()
        self.perception.set_env(self.cfg.env)

        # Initialize search provider
        from ..perception.search_provider import SearchProvider
        from ..core.config import settings
        self.search_provider = SearchProvider(
            http_url=getattr(settings, 'everything_http_url', 'http://localhost:80/')
        )
        search_available = await self.search_provider.is_available()
        logger.info(f"Search provider available: {search_available}")

        # Initialize UI Automation (screen understanding layer - algorithm)
        from ..perception.ui_automation import get_ui_automation
        self.ui_automation = get_ui_automation()
        logger.info(f"UI Automation available: {self.ui_automation.is_available}")

        app_name = next((e for e in self.cfg.env if e not in {"digital", "windows"}), "unknown")
        await self.session_manager.start_session(app_name)

        await self.state.transition(EngineStateMachine.RUNNING)
        self._initialized = True
        if run_loop:
            self.task = asyncio.create_task(self._loop())
            logger.info("MetaController started (loop mode)")
        else:
            logger.info("MetaController started (task mode)")

    async def stop(self) -> None:
        if self.state.state == EngineStateMachine.STOPPED:
            return

        self.shutdown_event.set()

        if self.task and not self.task.done():
            try:
                await asyncio.wait_for(self.task, timeout=5.0)
            except asyncio.TimeoutError:
                self.task.cancel()
                try:
                    await self.task
                except asyncio.CancelledError:
                    pass

        app_name = self.session_manager.app_name
        await self.session_manager.end_session(app_name)

        await self.state.transition(EngineStateMachine.STOPPED)
        await self.storage.close()
        self._initialized = False
        logger.info("MetaController stopped")

    async def _loop(self) -> None:
        interval = 1.0 / self.cfg.max_loop_hz

        while not self.shutdown_event.is_set():
            t0 = time.perf_counter()
            try:
                frame = await self.perception.process()
                state, is_new = await self.storage.store.get_or_create(
                    frame.state_id, frame.elements, self.cfg.env
                )
                if is_new:
                    explored_ratio = getattr(state, 'explored_ratio', 0.0)
                    await self._exploration_tracker.check_and_publish(
                        self.event_bus, state.state_id, explored_ratio,
                        self.cfg.env, self.session_manager.app_name
                    )
                    await self._exploration_tracker.increment_and_check(
                        self.event_bus, state.state_id,
                        self.cfg.env, self.session_manager.app_name
                    )
                edge = self.execution_manager.planner.select(
                    self.storage.graph, state.state_id
                )
                result = await self.execution_manager.actor.execute(edge)
                await self.execution_manager.archivist.observe(state, result)
            except Exception as e:
                logger.error(f"loop error: {e}", exc_info=True)

            elapsed = time.perf_counter() - t0
            await asyncio.sleep(max(0, interval - elapsed))

    async def learn_from_web(
        self,
        game_name: str,
        max_pages: int = 5
    ) -> Dict[str, Any]:
        """
        从网页学习游戏教程（兼容旧接口，内部使用LearningOrchestrator）

        使用六大模块协作：
        1. 感知管道 - OCR识别网页内容
        2. 三脑架构(Actor) - 模拟键鼠操作浏览器
        3. 世界状态图 - 记录浏览状态
        4. 记忆系统 - 存储教程内容
        5. LLM - 理解教程、生成技能代码
        6. 四级蒸馏 - 提炼知识

        Args:
            game_name: 游戏名称
            max_pages: 最多访问的页面数

        Returns:
            学习结果
        """
        if not self._initialized:
            return {
                "success": False,
                "error": "MetaController not initialized"
            }

        # 使用新的学习编排器
        from ..skills.self_writer import SkillSelfWriter
        
        orchestrator = self._get_learning_orchestrator()
        return await orchestrator.learn_from_web(game_name, max_pages)
    
    def _get_learning_orchestrator(self):
        """
        获取或创建学习编排器（延迟初始化）
        """
        if not hasattr(self, '_learning_orchestrator') or self._learning_orchestrator is None:
            from ..skills.self_writer import SkillSelfWriter
            from ..learning.orchestrator import LearningOrchestrator
            
            self._learning_orchestrator = LearningOrchestrator(
                actor=self.execution_manager.actor,
                perception=self.perception,
                graph_manager=self.storage.graph,
                memory_manager=self.memory_manager,
                llm_provider=self.execution_manager._llm_provider,
                skill_writer=SkillSelfWriter(self.execution_manager._llm_provider),
                event_bus=self.event_bus
            )
        
        return self._learning_orchestrator

    async def run_task(self, goal: str, max_steps: int = 50) -> Task:
        """Run a goal-driven task loop.
        
        This is the MVP-6 task loop: perception → plan → execute → goal check → repeat
        """
        # Re-initialize if not initialized or storage was closed
        if not self._initialized or not self.storage or not self.storage.is_initialized:
            await self.start(run_loop=False)

        task = Task(goal=goal, max_steps=max_steps)
        task.start()
        logger.info(f"Task started: {task.task_id}, goal={goal}")

        try:
            await self._task_loop(task)
        except Exception as e:
            task.finish(TaskStatus.FAILED)
            task.add_step_log({"error": str(e)})
            logger.error(f"Task failed: {task.task_id}, error={e}", exc_info=True)
        finally:
            await self.stop()

        return task

    async def _task_loop(self, task: Task) -> None:
        """Execute the task loop until goal is achieved or max steps reached."""
        interval = 1.0 / self.cfg.max_loop_hz
        prev_edge_id = None
        consecutive_failures = 0
        action_history: list = []
        last_screenshot = None
        search_used = False  # Track if search has been used to open an app
        search_success = False  # Track if search successfully opened the target app

        for step in range(task.max_steps):
            t0 = time.perf_counter()
            try:
                # 1. Perceive
                frame = await self.perception.process()
                state, is_new = await self.storage.store.get_or_create(
                    frame.state_id, frame.elements, self.cfg.env
                )

                # 2. Check goal completion (throttled)
                if step % self.cfg.goal_check_interval == 0 or step == task.max_steps - 1:
                    goal_achieved = await self._check_goal_completion(state, task.goal)
                    if goal_achieved:
                        task.finish(TaskStatus.COMPLETED)
                        task.add_step_log({"step": step, "state_id": state.state_id, "goal_achieved": True})
                        logger.info(f"Goal achieved at step {step}")
                        break

                # 3. Plan: select an action edge
                try:
                    edge = await self.execution_manager.planner.select(
                        self.storage.graph, state.state_id, task.goal
                    )
                except NoPlanError as e:
                    # Cold start or no edges — try search first, then LLM fallback
                    logger.warning(f"Planner failed: {e}")
                    
                    # Try search-based approach first (only once per task)
                    if not search_used:
                        search_edge = await self._search_based_action(task.goal)
                        search_used = True
                        if search_edge is not None:
                            logger.info("Search-based action succeeded, app opened")
                            
                            # Retry goal detection multiple times (window may take time to load)
                            goal_achieved = False
                            for retry in range(5):
                                await asyncio.sleep(1.0 + retry * 0.5)  # 1.0s, 1.5s, 2.0s, 2.5s, 3.0s
                                
                                # Re-perceive to get updated screen state
                                frame = await self.perception.process()
                                state, is_new = await self.storage.store.get_or_create(
                                    frame.state_id, frame.elements, self.cfg.env
                                )
                                
                                # Check if goal is now achieved
                                if await self._check_goal_completion(state, task.goal):
                                    logger.info(f"Goal achieved after search (retry {retry+1}): {task.goal}")
                                    task.finish(TaskStatus.COMPLETED)
                                    goal_achieved = True
                                    break
                                else:
                                    logger.info(f"Goal not achieved after search (retry {retry+1}), waiting...")
                            
                            if goal_achieved:
                                break
                            
                            consecutive_failures = 0
                            # Let next iteration handle LLM planning for next steps
                            await asyncio.sleep(interval)
                            continue
                    
                    # Fallback to LLM
                    logger.info("Search failed or already used, falling back to LLM")
                    edge = await self._llm_fallback_action(state, task.goal, action_history, last_screenshot)
                    if edge is None:
                        consecutive_failures += 1
                        if consecutive_failures >= 3:
                            task.finish(TaskStatus.FAILED)
                            logger.error("3 consecutive planning failures, task aborted")
                            break
                        await asyncio.sleep(interval)
                        continue
                    consecutive_failures = 0

                # 4. Execute
                result = await self.execution_manager.actor.execute(edge)

                # 5. Update edge stats in graph
                if prev_edge_id and result.success:
                    await self.execution_manager.planner.update_visit(prev_edge_id, 1.0)
                prev_edge_id = getattr(edge, 'edge_id', None)

                # 6. Record
                await self.execution_manager.archivist.observe(state, result)
                step_log = {
                    "step": step,
                    "state_id": state.state_id,
                    "action": edge.action if hasattr(edge, 'action') else str(edge),
                    "success": result.success,
                }
                task.add_step_log(step_log)

                # 7. Update action history
                action_history.append({
                    "action": edge.action if hasattr(edge, 'action') else str(edge),
                    "success": result.success,
                })

                # 8. Capture screenshot for next fallback (before any changes)
                if hasattr(self.perception, 'capture') and self.perception.capture:
                    try:
                        last_screenshot = self.perception.capture.capture_region(None)
                    except Exception:
                        pass

                consecutive_failures = 0
                if not result.success:
                    consecutive_failures += 1

                # 9. Detect stuck: 3 consecutive same actions
                if len(action_history) >= 3:
                    last_3 = [h["action"] for h in action_history[-3:]]
                    if last_3[0] == last_3[1] == last_3[2]:
                        logger.warning("Detected stuck: 3 identical actions, forcing strategy change")
                        action_history.append({"action": "stuck_detected", "success": False})

            except Exception as e:
                logger.error(f"Task loop error at step {step}: {e}", exc_info=True)
                task.add_step_log({"step": step, "error": str(e)})
                consecutive_failures += 1
                if consecutive_failures >= 5:
                    task.finish(TaskStatus.FAILED)
                    logger.error("5 consecutive errors, task aborted")
                    break

            elapsed = time.perf_counter() - t0
            await asyncio.sleep(max(0, interval - elapsed))
        else:
            # Max steps reached without completing
            task.finish(TaskStatus.TIMEOUT)
            logger.info(f"Task timed out after {task.max_steps} steps")

        # Generate reflection after task ends
        task.reflection = await self._generate_reflection(task)
        logger.info(f"Task finished: {task.task_id}, status={task.status.value}")

    async def _check_goal_completion(self, state, goal: str) -> bool:
        """Check if goal is achieved.
        
        Algorithm priority:
        1. UI Automation window detection + content verification (fast, reliable)
        2. Windows process detection (fallback)
        3. OCR-based indicator check
        4. LLM judgment (last resort)
        """
        try:
            # Get app indicators at the start for all strategies
            app_indicators = self._get_app_indicators(goal)
            is_open_goal = any(kw in goal for kw in ["打开", "open", "启动", "launch"])
            
            # Strategy 1: UI Automation window detection + content verification
            if hasattr(self, 'ui_automation') and self.ui_automation.is_available and app_indicators:
                matched_title = self.ui_automation.check_window_exists(app_indicators)
                if matched_title:
                    logger.info(f"Goal check (UI Automation): found window '{matched_title}'")
                    
                    if is_open_goal:
                        # For "open" type goals, window existence = goal achieved
                        logger.info(f"Goal achieved (UI Automation): window '{matched_title}' exists")
                        return True
                    else:
                        # For "input" type goals, verify window content
                        window_text = self.ui_automation.get_window_text_content(app_indicators)
                        if window_text:
                            # Extract target content from goal
                            target_content = self._extract_target_content(goal)
                            if target_content and target_content.lower() in window_text.lower():
                                logger.info(f"Goal achieved (UI Automation): found '{target_content}' in window content")
                                return True
                            else:
                                logger.info(f"Content not yet achieved: looking for '{target_content}' in window")
                                return False
                        else:
                            # Can't read content, fallback to LLM
                            logger.info(f"Can't read window content, falling back to LLM...")
            
            # Strategy 2: Windows process detection (fallback for open goals)
            if is_open_goal and app_indicators:
                process_name = self._is_process_running(app_indicators)
                if process_name:
                    logger.info(f"Goal achieved (Process): found running process '{process_name}'")
                    return True
            
            # Strategy 3: OCR-based indicator check (only for open goals)
            if is_open_goal and app_indicators:
                for indicator in app_indicators:
                    if any(indicator.lower() in e.name.lower() for e in state.elements):
                        logger.info(f"Goal achieved (OCR): found indicator '{indicator}'")
                        return True
            
            # Strategy 4: LLM judgment (last resort)
            elements_desc = "\n".join(
                f"  {e.type.value}: {e.name} pos={e.position}"
                for e in state.elements[:20]
            )
            prompt = (
                f"You are checking if a task goal has been achieved.\n"
                f"Goal: {goal}\n"
                f"Current screen elements:\n{elements_desc}\n"
                f"Reply with only 'YES' or 'NO' (no explanation)."
            )
            response = await self.execution_manager.llm_adapter.chat(prompt, temperature=0.0)
            return "YES" in response.upper()
        except Exception as e:
            logger.warning(f"Goal check failed: {e}")
            return False
    
    def _extract_target_content(self, goal: str) -> Optional[str]:
        """Extract target content from goal string.
        
        Examples:
            "在记事本中输入 hello" -> "hello"
            "在记事本中写入 测试内容" -> "测试内容"
            "type hello into notepad" -> "hello"
        """
        import re
        
        # Chinese patterns
        patterns_cn = [
            r"输入\s*(.+)$",
            r"写入\s*(.+)$",
            r"键入\s*(.+)$",
        ]
        for pattern in patterns_cn:
            match = re.search(pattern, goal)
            if match:
                return match.group(1).strip()
        
        # English patterns
        patterns_en = [
            r"type\s+(\w+)\s+into",
            r"input\s+(\w+)\s+into",
            r"enter\s+(\w+)\s+in",
            r"write\s+(\w+)\s+in",
        ]
        for pattern in patterns_en:
            match = re.search(pattern, goal, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _is_process_running(self, app_indicators: list) -> Optional[str]:
        """Check if any of the app indicators is running as a process."""
        try:
            import subprocess
            result = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=5.0
            )
            output = result.stdout.lower()
            for indicator in app_indicators:
                indicator_lower = indicator.lower()
                # Check for common process names
                process_map = {
                    "notepad": "notepad.exe",
                    "记事本": "notepad.exe",
                    "calc": "calc.exe",
                    "计算器": "calc.exe",
                    "chrome": "chrome.exe",
                    "edge": "msedge.exe",
                    "wechat": "wechat.exe",
                    "微信": "wechat.exe",
                    "outlook": "outlook.exe",
                    "mail": "outlook.exe",
                    "cmd": "cmd.exe",
                    "powershell": "powershell.exe",
                    "mspaint": "mspaint.exe",
                    "画图": "mspaint.exe",
                }
                process_name = process_map.get(indicator_lower, f"{indicator_lower}.exe")
                if process_name in output:
                    return process_name
            return None
        except Exception as e:
            logger.warning(f"Process check failed: {e}")
            return None
    
    def _get_app_indicators(self, goal: str) -> list:
        """Get app name indicators from task goal."""
        indicators = []
        app_map = {
            "记事本": ["notepad", "记事本", "无标题"],
            "计算器": ["calc", "calculator", "计算器"],
            "浏览器": ["chrome", "Chrome", "Edge", "edge"],
            "微信": ["wechat", "WeChat", "微信"],
            "邮件": ["outlook", "mail", "邮件"],
            "终端": ["cmd", "命令提示符", "powershell", "PowerShell"],
            "画图": ["mspaint", "paint", "画图"],
            "设置": ["settings", "设置"],
            "文件管理器": ["explorer", "文件资源管理器"],
        }
        for keyword, indicator_list in app_map.items():
            if keyword in goal:
                indicators.extend(indicator_list)
        return indicators

    async def _search_based_action(self, task_goal: str):
        """Search-based action: use Everything to find and open target app.
        
        This bypasses the need for screen understanding by directly searching
        for the target application and opening it.
        """
        from ..core.config import settings
        if not getattr(settings, 'search_enabled', True):
            logger.info("Search is disabled in config")
            return None
        
        from ..world_state.action_edge import ActionEdge
        
        # 1. Extract app name from task goal (rule-based, no LLM)
        app_query = self._extract_app_name_simple(task_goal)
        if not app_query:
            logger.warning(f"Could not extract app name from: {task_goal}")
            return None
        
        logger.info(f"Searching for app: {app_query}")
        
        # 2. Search for the app
        results = await self.search_provider.search_app(app_query, max_results=3)
        if not results:
            logger.warning(f"No results found for: {app_query}")
            return None
        
        # 3. Open the best match directly
        best = results[0]
        logger.info(f"Found: {best.path} (confidence: {best.confidence})")
        
        success = await self.search_provider.open_app(best.path)
        if success:
            logger.info(f"Successfully opened: {best.path}")
            # Return a wait action - the app is already opened
            return ActionEdge(from_state_id="search", action={"type": "wait"})
        else:
            logger.warning(f"Failed to open: {best.path}")
            return None
    
    def _extract_app_name_simple(self, task_goal: str) -> Optional[str]:
        """Extract app name from task goal using simple rules (no LLM)."""
        # Common app name mappings
        app_map = {
            "记事本": "notepad",
            "notepad": "notepad",
            "计算器": "calc",
            "calc": "calc",
            "计算器": "calc",
            "浏览器": "chrome",
            "chrome": "chrome",
            "Chrome": "chrome",
            "微信": "wechat",
            "WeChat": "WeChat",
            "QQ": "QQ",
            "邮件": "outlook",
            "mail": "outlook",
            "设置": "settings",
            "settings": "settings",
            "文件管理器": "explorer",
            "explorer": "explorer",
            "终端": "cmd",
            "命令": "cmd",
            "cmd": "cmd",
            "powershell": "powershell",
            "PowerShell": "powershell",
            "画图": "mspaint",
            "paint": "mspaint",
            "截图": "snippingtool",
            "相机": "camera",
            "store": "store",
            "商店": "store",
        }
        
        for keyword, app_name in app_map.items():
            if keyword in task_goal:
                return app_name
        
        # Fallback: try to extract a single word from the goal
        words = task_goal.split()
        for word in words:
            word = word.strip("，。！？、）（()").lower()
            if len(word) >= 2 and not any(c in word for c in "打开关闭使用请输入点击"):
                return word
        
        return None

    async def _llm_fallback_action(self, state, task_goal: str, action_history: list = None, screenshot=None):
        """Generate a goal-directed action via LLM when planner has no edges.
        Uses GLM-4V for visual understanding of the screenshot + keyboard shortcut reference.
        """
        try:
            # 1. Get visual understanding from GLM-4V-Flash
            visual_desc = "(Screenshot unavailable)"
            if screenshot is not None:
                try:
                    visual_desc = await self.execution_manager.llm_adapter._client.provider.understand_image(
                        screenshot,
                        f"Describe this desktop screenshot. Focus on: visible applications, window titles, "
                        f"start menu state, taskbar items, and any interactive elements. "
                        f"Task context: {task_goal}"
                    )
                except Exception as e:
                    visual_desc = f"(Visual understanding failed: {e})"

            # 2. Get OCR elements
            elements_desc = "\n".join(
                f"  {e.type.value}: {e.name} pos={e.position}"
                for e in state.elements[:15]
            )
            if not state.elements:
                elements_desc = "(No elements detected by OCR)"

            # 3. Action history
            history_desc = ""
            if action_history:
                history_lines = []
                for i, h in enumerate(action_history[-7:]):
                    status = "OK" if h.get("success") else "FAILED"
                    history_lines.append(f"  Step {i+1}: {h['action']} → {status}")
                history_desc = "\n".join(history_lines)

            # 4. Keyboard shortcut reference (for common desktop operations)
            keyboard_ref = (
                "KEYBOARD SHORTCUT REFERENCE:\n"
                "  - Open Start menu: use type action with text '#{ESC}' (Win key)\n"
                "  - Open Run dialog: use type action with text '#{r}' (Win+R)\n"
                "  - Search: type text then wait\n"
                "  - Confirm/Enter: use type action with text '{ENTER}'\n"
                "  - Close window: use type action with text '%{F4}' (Alt+F4)\n"
                "  - Switch app: use type action with text '%{TAB}' (Alt+Tab)\n"
                "  IMPORTANT: Use type action with the shortcut text, the system will automatically convert it to key combinations.\n"
            )

            prompt = (
                f"You are learning to complete this desktop task: {task_goal}\n\n"
                f"LEARNING FRAMEWORK:\n"
                f"1. ANALYZE: Look at the visual description and OCR elements. What applications are visible?\n"
                f"2. PLAN: What is the next step toward the goal? Think about prerequisites.\n"
                f"   - If the target app is NOT visible, open Start menu first (Win key: '#{{ESC}}')\n"
                f"   - Then type the app name to search, then press Enter ('{{{{ENTER}}}}')\n"
                f"   - If the target app IS visible but not focused, click on it first.\n"
                f"   - Only after the app is open and focused, perform the main action.\n"
                f"3. EXECUTE: Choose ONE action to take.\n"
                f"4. VERIFY: After executing, you will check if progress was made.\n\n"
                f"DO NOT repeat actions you already tried (see history below).\n\n"
                f"VISUAL DESCRIPTION (from GLM-4V):\n{visual_desc}\n\n"
                f"OCR ELEMENTS:\n{elements_desc}\n\n"
                f"PREVIOUS ACTIONS:\n{history_desc if history_desc else '  (None - this is your first action)'}\n\n"
                f"{keyboard_ref}\n"
                f"Choose ONE action that best advances toward the goal.\n"
                f"Reply with ONLY a JSON object (no explanation):\n"
                f'{{"type": "click", "x": 100, "y": 200}} or '
                f'{{"type": "type", "text": "hello"}} or '
                f'{{"type": "wait"}}\n'
                f"Types: click, type, scroll, wait"
            )
            response = await self.execution_manager.llm_adapter.chat(prompt, temperature=0.0)
            import json, re

            # Try multiple JSON extraction strategies
            action_data = None

            # Strategy 1: Full JSON object (handle nested braces)
            match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', response, re.DOTALL)
            if match:
                try:
                    action_data = json.loads(match.group())
                except json.JSONDecodeError:
                    pass

            # Strategy 2: Find JSON code block
            if action_data is None:
                code_match = re.search(r'```(?:json)?\s*\n(.*?)\n\s*```', response, re.DOTALL)
                if code_match:
                    try:
                        action_data = json.loads(code_match.group(1))
                    except json.JSONDecodeError:
                        pass

            # Strategy 3: Extract key-value pairs manually
            if action_data is None:
                type_match = re.search(r'"type"\s*:\s*"(\w+)"', response)
                if type_match:
                    action_type = type_match.group(1)
                    action_data = {"type": action_type}
                    if action_type == "type":
                        text_match = re.search(r'"text"\s*:\s*"([^"]*)"', response)
                        if text_match:
                            action_data["text"] = text_match.group(1)
                    elif action_type == "click":
                        x_match = re.search(r'"x"\s*:\s*(\d+)', response)
                        y_match = re.search(r'"y"\s*:\s*(\d+)', response)
                        if x_match and y_match:
                            action_data["x"] = int(x_match.group(1))
                            action_data["y"] = int(y_match.group(1))
                    elif action_type == "wait":
                        pass  # No additional params needed

            if action_data and "type" in action_data:
                from ..world_state.action_edge import ActionEdge
                return ActionEdge(from_state_id=state.state_id, action=action_data)
            else:
                logger.warning(f"LLM returned unparseable response: {response[:200]}")
        except Exception as e:
            logger.warning(f"LLM fallback failed: {e}")
        return None

    async def _generate_reflection(self, task: Task) -> str:
        """Generate a reflection report after task completion."""
        try:
            log_summary = "\n".join(
                f"  Step {i}: {entry.get('action', 'N/A')} success={entry.get('success', '?')}"
                for i, entry in enumerate(task.execution_log[:20])
            )
            prompt = (
                f"Task reflection report:\n"
                f"Goal: {task.goal}\n"
                f"Status: {task.status.value}\n"
                f"Steps: {task.steps_executed}\n"
                f"Duration: {task.elapsed_seconds():.1f}s\n"
                f"Execution log:\n{log_summary}\n"
                f"Provide a brief analysis:\n"
                f"1. What worked well?\n"
                f"2. What went wrong?\n"
                f"3. Suggestions for improvement?\n"
                f"Keep it under 200 words."
            )
            return await self.execution_manager.llm_adapter.chat(prompt, temperature=0.3)
        except Exception as e:
            logger.warning(f"Reflection generation failed: {e}")
            return f"Reflection failed: {e}"

    def get_stats(self) -> Dict[str, Any]:
        """
        获取统计信息

        Returns:
            统计信息字典
        """
        return {
            "current_state": self.state.state,
            "session_id": self.session_manager.session_id if self.session_manager else None,
            "initialized": self._initialized,
            "skills_registered": len(self.skill_registry.list_skills()) if self.skill_registry else 0
        }
