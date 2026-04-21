import pytest
from prome.world_state import (
    Element,
    StateNode,
    ActionEdge,
    ElementType,
    Affordance,
)
from prome.core.schemas import KnowledgeLevel


class TestElementModel:
    def test_valid_element(self):
        e = Element(type=ElementType.BUTTON, name="OK", position=(0, 0, 100, 100))
        assert e.type == ElementType.BUTTON
        assert e.name == "ok"
        assert e.position == (0, 0, 100, 100)
        assert e.affordances == []

    def test_element_with_affordances(self):
        e = Element(
            type=ElementType.INPUT,
            name="Search",
            position=(0, 0, 200, 50),
            affordances=[Affordance.TYPEABLE, Affordance.CLICKABLE],
        )
        assert len(e.affordances) == 2
        assert Affordance.TYPEABLE in e.affordances

    def test_invalid_type_raises(self):
        with pytest.raises(Exception):
            Element(type="invalid", name="X", position=(0, 0, 100, 100))

    def test_all_valid_types(self):
        for t in ElementType:
            e = Element(type=t, name="X", position=(0, 0, 100, 100))
            assert e.type == t

    def test_name_normalized(self):
        e = Element(type=ElementType.BUTTON, name="  OK BUTTON  ", position=(0, 0, 100, 100))
        assert e.name == "ok button"


class TestStateNodeModel:
    def test_state_node_defaults(self):
        node = StateNode(
            state_id="a1b2c3d4e5f6a7b8",
            elements=[Element(type=ElementType.BUTTON, name="OK", position=(0, 0, 100, 100))],
            env=["digital"],
        )
        assert node.explored_ratio == 0.0
        assert node.source_logs == []
        assert node.first_seen is not None
        assert node.last_seen is not None

    def test_state_id_is_str_not_uuid(self):
        node = StateNode(
            state_id="deadbeef12345678",
            elements=[],
            env=["digital"],
        )
        assert isinstance(node.state_id, str)
        assert len(node.state_id) == 16

    def test_state_id_validation_length(self):
        with pytest.raises(Exception):
            StateNode(state_id="short", elements=[], env=["digital"])

    def test_state_id_validation_hex(self):
        with pytest.raises(Exception):
            StateNode(state_id="ghijklmnopqrstuv", elements=[], env=["digital"])


class TestActionEdgeModel:
    def test_edge_auto_generates_id(self):
        edge = ActionEdge(
            from_state_id="aaa",
            to_state_id="bbb",
            action={"type": "click", "x": 100, "y": 200},
        )
        assert edge.edge_id != ""
        assert len(edge.edge_id) == 36

    def test_edge_action_dict(self):
        edge = ActionEdge(
            from_state_id="aaa",
            to_state_id="bbb",
            action={"type": "type", "text": "hello"},
        )
        assert edge.action["type"] == "type"
        assert edge.action["text"] == "hello"

    def test_edge_default_values(self):
        edge = ActionEdge(from_state_id="aaa", action={})
        assert edge.to_state_id is None
        assert edge.aqs == 0.0
        assert edge.visits == 0
        assert edge.avg_reward == 0.0

    def test_edge_is_unexplored_no_visits(self):
        edge = ActionEdge(from_state_id="aaa", to_state_id="bbb", action={}, visits=0)
        assert edge.is_unexplored is True

    def test_edge_is_unexplored_no_to_state(self):
        edge = ActionEdge(from_state_id="aaa", to_state_id=None, action={}, visits=5)
        assert edge.is_unexplored is True

    def test_edge_is_explored(self):
        edge = ActionEdge(from_state_id="aaa", to_state_id="bbb", action={}, visits=5)
        assert edge.is_unexplored is False


class TestKnowledgeLevel:
    def test_enum_values(self):
        assert KnowledgeLevel.L0.value == "L0"
        assert KnowledgeLevel.L1.value == "L1"
        assert KnowledgeLevel.L2.value == "L2"
        assert KnowledgeLevel.L3.value == "L3"

    def test_enum_is_str(self):
        assert isinstance(KnowledgeLevel.L0, str)
        assert KnowledgeLevel.L0 == "L0"


class TestElementType:
    def test_enum_values(self):
        assert ElementType.BUTTON.value == "button"
        assert ElementType.TEXT.value == "text"
        assert ElementType.ICON.value == "icon"
        assert ElementType.WINDOW.value == "window"
        assert ElementType.INPUT.value == "input"


class TestAffordance:
    def test_enum_values(self):
        assert Affordance.CLICKABLE.value == "clickable"
        assert Affordance.DRAGGABLE.value == "draggable"
        assert Affordance.TYPEABLE.value == "typeable"
