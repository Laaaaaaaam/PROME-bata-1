import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

from prome.brains import Action, ActionResult, L0Log


@pytest.fixture
def mock_store():
    store = MagicMock()
    store.save_log = AsyncMock()
    store.inc_visit = AsyncMock()
    return store


@pytest.fixture
def mock_llm():
    llm = MagicMock()
    llm.chat = AsyncMock()
    return llm


@pytest.fixture
def mock_mouse():
    mouse = MagicMock()
    mouse.click = MagicMock(return_value=True)
    mouse.type_text = MagicMock(return_value=True)
    mouse.scroll = MagicMock(return_value=True)
    return mouse


@pytest.fixture
def mock_state():
    state = MagicMock()
    state.state_id = "abc123def456ghij"
    state.elements = [MagicMock(name="button", position=(0, 0, 100, 50))]
    state.env = ["windows", "chrome"]
    return state


@pytest.fixture
def mock_action_result():
    return ActionResult(
        success=True,
        message="click executed",
        before_state_id="abc123def456ghij",
        after_state_id="xyz789uvw456rst0",
        execution_time_ms=150.5,
        retry_count=0,
    )


@pytest.fixture
def mock_edge():
    edge = MagicMock()
    edge.edge_id = "edge001"
    edge.from_state_id = "abc123def456ghij"
    edge.to_state_id = "xyz789uvw456rst0"
    edge.action = {"type": "click", "x": 100, "y": 200}
    edge.aqs = 0.8
    edge.visits = 5
    edge.avg_reward = 0.7
    edge.is_unexplored = False
    return edge


@pytest.fixture
def mock_graph():
    graph = MagicMock()
    graph.get_unexplored = AsyncMock(return_value=[])
    graph.get_all = AsyncMock(return_value=[])
    return graph
