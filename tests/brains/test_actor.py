import pytest
from unittest.mock import MagicMock

from prome.brains import Actor, ActionResult


class TestActor:
    @pytest.mark.asyncio
    async def test_actor_execute_click_success(self, mock_mouse):
        actor = Actor(mock_mouse)

        edge = MagicMock()
        edge.from_state_id = "state1"
        edge.to_state_id = "state2"
        edge.action = {"type": "click", "x": 100, "y": 200}

        result = await actor.execute(edge)

        assert result.success is True
        assert result.message == "ok"
        assert result.before_state_id == "state1"
        assert result.after_state_id == "state2"
        assert result.retry_count == 0
        mock_mouse.click.assert_called_once_with(100, 200)

    @pytest.mark.asyncio
    async def test_actor_execute_type_success(self, mock_mouse):
        actor = Actor(mock_mouse)

        edge = MagicMock()
        edge.from_state_id = "state1"
        edge.to_state_id = "state2"
        edge.action = {"type": "type", "text": "hello world"}

        result = await actor.execute(edge)

        assert result.success is True
        mock_mouse.type_text.assert_called_once_with("hello world")

    @pytest.mark.asyncio
    async def test_actor_execute_scroll_success(self, mock_mouse):
        actor = Actor(mock_mouse)

        edge = MagicMock()
        edge.from_state_id = "state1"
        edge.to_state_id = "state2"
        edge.action = {"type": "scroll", "x": 100, "y": 200, "clicks": 5}

        result = await actor.execute(edge)

        assert result.success is True
        mock_mouse.scroll.assert_called_once_with(5, 100, 200)

    @pytest.mark.asyncio
    async def test_actor_retry_3_times(self, mock_mouse):
        mock_mouse.click = MagicMock(return_value=False)
        actor = Actor(mock_mouse)

        edge = MagicMock()
        edge.from_state_id = "state1"
        edge.to_state_id = "state2"
        edge.action = {"type": "click", "x": 100, "y": 200}

        result = await actor.execute(edge)

        assert result.success is False
        assert result.retry_count == 3
        assert mock_mouse.click.call_count == 4

    @pytest.mark.asyncio
    async def test_actor_retry_success_on_second_attempt(self, mock_mouse):
        call_count = [0]

        def click_side_effect(x, y):
            call_count[0] += 1
            return call_count[0] > 1

        mock_mouse.click = MagicMock(side_effect=click_side_effect)
        actor = Actor(mock_mouse)

        edge = MagicMock()
        edge.from_state_id = "state1"
        edge.to_state_id = "state2"
        edge.action = {"type": "click", "x": 100, "y": 200}

        result = await actor.execute(edge)

        assert result.success is True
        assert result.retry_count == 1

    @pytest.mark.asyncio
    async def test_actor_wait_action(self, mock_mouse):
        actor = Actor(mock_mouse)

        edge = MagicMock()
        edge.from_state_id = "state1"
        edge.to_state_id = "state2"
        edge.action = {"type": "wait"}

        result = await actor.execute(edge)

        assert result.success is True

    @pytest.mark.asyncio
    async def test_actor_unknown_action_type(self, mock_mouse):
        actor = Actor(mock_mouse)

        edge = MagicMock()
        edge.from_state_id = "state1"
        edge.to_state_id = "state2"
        edge.action = {"type": "unknown"}

        result = await actor.execute(edge)

        assert result.success is False

    @pytest.mark.asyncio
    async def test_actor_exception_handling(self, mock_mouse):
        mock_mouse.click = MagicMock(side_effect=Exception("Mouse error"))
        actor = Actor(mock_mouse)

        edge = MagicMock()
        edge.from_state_id = "state1"
        edge.to_state_id = "state2"
        edge.action = {"type": "click", "x": 100, "y": 200}

        result = await actor.execute(edge)

        assert result.success is False
        assert "Mouse error" in result.message
