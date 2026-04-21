import pytest
import time
from unittest.mock import MagicMock, AsyncMock, patch
from prome.core.unified_executor import UnifiedSkillExecutor, PRIMITIVE_SKILLS, _SimpleActionEdge
from prome.core.schemas import Action
from prome.brains.protocols import ActionResult
from prome.skills.registry import SkillRegistryImpl


class TestSimpleActionEdge:
    def test_click_action(self):
        action = Action(skill_name="click", parameters={"x": 100, "y": 200})
        edge = _SimpleActionEdge(action)
        assert edge.action == {"type": "click", "x": 100, "y": 200}
        assert edge.from_state_id == ""
        assert edge.to_state_id is None

    def test_type_action(self):
        action = Action(skill_name="type", parameters={"text": "hello"})
        edge = _SimpleActionEdge(action)
        assert edge.action == {"type": "type", "text": "hello"}

    def test_scroll_action(self):
        action = Action(skill_name="scroll", parameters={"x": 0, "y": 0, "clicks": 3})
        edge = _SimpleActionEdge(action)
        assert edge.action == {"type": "scroll", "x": 0, "y": 0, "clicks": 3}

    def test_wait_action(self):
        action = Action(skill_name="wait", parameters={})
        edge = _SimpleActionEdge(action)
        assert edge.action == {"type": "wait"}

    def test_custom_action(self):
        action = Action(skill_name="custom_skill", parameters={"key": "value"})
        edge = _SimpleActionEdge(action)
        assert edge.action == {"type": "custom_skill", "key": "value"}


class TestUnifiedSkillExecutor:
    def setup_method(self):
        self.registry = SkillRegistryImpl()
        self.registry.register_skill("mock_grab", lambda target="obj": {"success": True, "result": f"grabbed {target}"})
        self.registry.register_skill("mock_analyze", lambda **kw: {"success": True, "result": "analyzed"})
        self.executor = UnifiedSkillExecutor(skill_registry=self.registry)

    def test_init_default(self):
        executor = UnifiedSkillExecutor()
        assert executor.actor is None
        assert executor.skill_registry is None

    def test_init_with_registry(self):
        registry = SkillRegistryImpl()
        executor = UnifiedSkillExecutor(skill_registry=registry)
        assert executor.skill_registry is registry

    def test_is_primitive_action(self):
        for skill_name in PRIMITIVE_SKILLS:
            action = Action(skill_name=skill_name, parameters={})
            assert self.executor._is_primitive_action(action), f"{skill_name} should be primitive"

        action = Action(skill_name="mock_grab", parameters={})
        assert not self.executor._is_primitive_action(action)

    def test_execute_skill_sync_success(self):
        action = Action(skill_name="mock_grab", parameters={"target": "box"})
        result = self.executor.execute_sync(action)
        assert result["success"] is True
        assert "execution_time_ms" in result
        assert result["retry_count"] == 0

    def test_execute_skill_sync_not_found(self):
        action = Action(skill_name="nonexistent", parameters={})
        result = self.executor.execute_sync(action)
        assert result["success"] is False
        assert "not found" in result["message"].lower() or "error" in result["message"].lower()

    def test_execute_primitive_sync_no_actor(self):
        action = Action(skill_name="click", parameters={"x": 100, "y": 200})
        result = self.executor.execute_sync(action)
        assert result["success"] is False
        assert "Actor" in result["message"]

    def test_execute_primitive_sync_with_actor(self):
        mock_mouse = MagicMock()
        mock_mouse.click.return_value = True
        from prome.brains.actor import Actor
        actor = Actor(mouse=mock_mouse)
        self.executor.actor = actor

        action = Action(skill_name="click", parameters={"x": 100, "y": 200})
        result = self.executor.execute_sync(action)
        assert result["success"] is True
        assert result["retry_count"] == 0

    def test_execute_primitive_sync_with_retry(self):
        mock_mouse = MagicMock()
        mock_mouse.click.side_effect = [False, False, True]
        from prome.brains.actor import Actor
        actor = Actor(mouse=mock_mouse)
        self.executor.actor = actor

        action = Action(skill_name="click", parameters={"x": 100, "y": 200})
        result = self.executor.execute_sync(action)
        assert result["success"] is True
        assert result["retry_count"] == 2

    def test_execute_step_click(self):
        mock_mouse = MagicMock()
        mock_mouse.click.return_value = True
        from prome.brains.actor import Actor
        actor = Actor(mouse=mock_mouse)
        self.executor.actor = actor

        result = self.executor.execute_step("click", {"x": 100, "y": 200})
        assert result["success"] is True

    def test_execute_step_type(self):
        mock_mouse = MagicMock()
        mock_mouse.type_text.return_value = True
        from prome.brains.actor import Actor
        actor = Actor(mouse=mock_mouse)
        self.executor.actor = actor

        result = self.executor.execute_step("type", {"text": "hello"})
        assert result["success"] is True

    def test_execute_step_scroll(self):
        mock_mouse = MagicMock()
        mock_mouse.scroll.return_value = True
        from prome.brains.actor import Actor
        actor = Actor(mouse=mock_mouse)
        self.executor.actor = actor

        result = self.executor.execute_step("scroll", {"x": 0, "y": 0, "clicks": 3})
        assert result["success"] is True

    def test_execute_step_wait(self):
        mock_mouse = MagicMock()
        from prome.brains.actor import Actor
        actor = Actor(mouse=mock_mouse)
        self.executor.actor = actor

        result = self.executor.execute_step("wait", {})
        assert result["success"] is True

    def test_execute_step_special_capture(self):
        result = self.executor.execute_step("capture", {})
        assert result["success"] is True

    def test_execute_step_special_analyze(self):
        result = self.executor.execute_step("analyze", {})
        assert result["success"] is True

    def test_execute_step_special_report(self):
        result = self.executor.execute_step("report", {})
        assert result["success"] is True

    def test_execute_step_skill(self):
        result = self.executor.execute_step("mock_grab", {"target": "box"})
        assert result["success"] is True

    def test_register_skill(self):
        self.executor.register_skill("new_skill", lambda: {"success": True})
        action = Action(skill_name="new_skill", parameters={})
        result = self.executor.execute_sync(action)
        assert result["success"] is True

    def test_get_available_skills(self):
        skills = self.executor.get_available_skills()
        assert isinstance(skills, list)
        assert len(skills) >= 2

    def test_actor_setter(self):
        mock_mouse = MagicMock()
        from prome.brains.actor import Actor
        actor = Actor(mouse=mock_mouse)
        self.executor.actor = actor
        assert self.executor.actor is actor

    def test_skill_registry_setter(self):
        new_registry = SkillRegistryImpl()
        self.executor.skill_registry = new_registry
        assert self.executor.skill_registry is new_registry


@pytest.mark.asyncio
class TestUnifiedSkillExecutorAsync:
    def setup_method(self):
        self.registry = SkillRegistryImpl()
        self.registry.register_skill("mock_grab", lambda target="obj": {"success": True, "result": f"grabbed {target}"})
        self.executor = UnifiedSkillExecutor(skill_registry=self.registry)

    async def test_execute_skill_async(self):
        action = Action(skill_name="mock_grab", parameters={"target": "box"})
        result = await self.executor.execute(action)
        assert result["success"] is True
        assert "execution_time_ms" in result

    async def test_execute_primitive_async_no_actor(self):
        action = Action(skill_name="click", parameters={"x": 100, "y": 200})
        result = await self.executor.execute(action)
        assert result["success"] is False
        assert "Actor" in result["message"]

    async def test_execute_primitive_async_with_actor(self):
        mock_mouse = MagicMock()
        mock_mouse.click.return_value = True
        from prome.brains.actor import Actor
        actor = Actor(mouse=mock_mouse)
        self.executor.actor = actor

        action = Action(skill_name="click", parameters={"x": 100, "y": 200})
        result = await self.executor.execute(action)
        assert result["success"] is True
        assert result["retry_count"] == 0

    async def test_execute_not_found_async(self):
        action = Action(skill_name="nonexistent", parameters={})
        result = await self.executor.execute(action)
        assert result["success"] is False
