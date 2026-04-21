import pytest
from unittest.mock import AsyncMock, MagicMock

from prome.brains import Planner, NoPlanError


class TestPlanner:
    @pytest.mark.asyncio
    async def test_planner_no_llm(self, mock_store, mock_graph):
        planner = Planner(mock_store)

        mock_edge = MagicMock()
        mock_edge.edge_id = "edge1"
        mock_edge.from_state_id = "state1"
        mock_edge.to_state_id = "state2"
        mock_edge.action = {"type": "click", "x": 100, "y": 200}
        mock_edge.aqs = 0.8
        mock_edge.visits = 5
        mock_edge.avg_reward = 0.7
        mock_edge.is_unexplored = False

        mock_graph.get_unexplored.return_value = [mock_edge]

        result = await planner.select(mock_graph, "state1")

        assert result == mock_edge

    @pytest.mark.asyncio
    async def test_planner_raises_no_plan_when_empty(self, mock_store, mock_graph):
        planner = Planner(mock_store)
        mock_graph.get_unexplored.return_value = []
        mock_graph.get_all.return_value = []

        with pytest.raises(NoPlanError):
            await planner.select(mock_graph, "state1")

    @pytest.mark.asyncio
    async def test_planner_selects_unexplored_first(self, mock_store, mock_graph):
        planner = Planner(mock_store)

        unexplored_edge = MagicMock()
        unexplored_edge.edge_id = "unexplored1"
        unexplored_edge.from_state_id = "state1"
        unexplored_edge.to_state_id = None
        unexplored_edge.action = {"type": "click", "x": 100, "y": 200}
        unexplored_edge.aqs = 0.5
        unexplored_edge.visits = 0
        unexplored_edge.avg_reward = 0.0
        unexplored_edge.is_unexplored = True

        explored_edge = MagicMock()
        explored_edge.edge_id = "explored1"
        explored_edge.from_state_id = "state1"
        explored_edge.to_state_id = "state2"
        explored_edge.action = {"type": "click", "x": 200, "y": 300}
        explored_edge.aqs = 0.9
        explored_edge.visits = 10
        explored_edge.avg_reward = 0.8
        explored_edge.is_unexplored = False

        mock_graph.get_unexplored.return_value = [unexplored_edge]
        mock_graph.get_all.return_value = [explored_edge]

        result = await planner.select(mock_graph, "state1")

        assert result.edge_id == "unexplored1"

    @pytest.mark.asyncio
    async def test_planner_update_visit(self, mock_store):
        planner = Planner(mock_store)

        await planner.update_visit("edge1", 0.8)

        mock_store.inc_visit.assert_called_once_with("edge1", 0.8)
        assert planner.total_visits == 1

    @pytest.mark.asyncio
    async def test_planner_ucb_selection(self, mock_store, mock_graph):
        planner = Planner(mock_store)
        planner._total_visits = 10

        edge1 = MagicMock()
        edge1.edge_id = "edge1"
        edge1.from_state_id = "state1"
        edge1.to_state_id = "state2"
        edge1.action = {"type": "click", "x": 100, "y": 200}
        edge1.aqs = 0.5
        edge1.visits = 5
        edge1.avg_reward = 0.8
        edge1.is_unexplored = False

        edge2 = MagicMock()
        edge2.edge_id = "edge2"
        edge2.from_state_id = "state1"
        edge2.to_state_id = "state3"
        edge2.action = {"type": "click", "x": 200, "y": 300}
        edge2.aqs = 0.9
        edge2.visits = 8
        edge2.avg_reward = 0.6
        edge2.is_unexplored = False

        mock_graph.get_unexplored.return_value = []
        mock_graph.get_all.return_value = [edge1, edge2]

        result = await planner.select(mock_graph, "state1")

        assert result in [edge1, edge2]
