import pytest
import random
from prome.world_state import (
    compute_state_id,
    hamming_distance,
    calculate_aqs,
    Element,
    ElementType,
    HAMMING_THRESHOLD,
)


def _make_elements(names_types):
    return [
        Element(type=t, name=n, position=(0, 0, 100, 100))
        for n, t in names_types
    ]


class TestSimhashStability:
    def test_same_elements_different_order(self):
        elems_a = _make_elements([("OK", ElementType.BUTTON), ("Cancel", ElementType.BUTTON), ("Title", ElementType.TEXT)])
        elems_b = _make_elements([("Cancel", ElementType.BUTTON), ("Title", ElementType.TEXT), ("OK", ElementType.BUTTON)])
        env = ["digital", "windows"]
        id_a = compute_state_id(elems_a, env)
        id_b = compute_state_id(elems_b, env)
        assert id_a == id_b

    def test_same_elements_different_positions(self):
        elems_a = _make_elements([("OK", ElementType.BUTTON), ("Cancel", ElementType.BUTTON)])
        elems_b = [
            Element(type=ElementType.BUTTON, name="OK", position=(10, 20, 30, 40)),
            Element(type=ElementType.BUTTON, name="Cancel", position=(50, 60, 70, 80)),
        ]
        env = ["digital"]
        id_a = compute_state_id(elems_a, env)
        id_b = compute_state_id(elems_b, env)
        assert id_a == id_b

    def test_id_is_16_char_hex(self):
        elems = _make_elements([("OK", ElementType.BUTTON)])
        sid = compute_state_id(elems, ["digital"])
        assert len(sid) == 16
        int(sid, 16)

    def test_env_order_irrelevant(self):
        elems = _make_elements([("OK", ElementType.BUTTON)])
        id_a = compute_state_id(elems, ["digital", "windows"])
        id_b = compute_state_id(elems, ["windows", "digital"])
        assert id_a == id_b

    def test_simhash_order_invariant(self, btn):
        elems_a = [btn, Element(type=ElementType.TEXT, name="Label", position=(0, 0, 50, 50))]
        elems_b = [Element(type=ElementType.TEXT, name="Label", position=(0, 0, 50, 50)), btn]
        id_a = compute_state_id(elems_a, ["digital"])
        id_b = compute_state_id(elems_b, ["digital"])
        assert id_a == id_b


class TestSimhashChange:
    def test_add_button_hamming_gt_5(self):
        elems_a = _make_elements([("OK", ElementType.BUTTON), ("Cancel", ElementType.BUTTON)])
        elems_b = _make_elements([("OK", ElementType.BUTTON), ("Cancel", ElementType.BUTTON), ("Submit", ElementType.BUTTON)])
        env = ["digital", "windows"]
        id_a = compute_state_id(elems_a, env)
        id_b = compute_state_id(elems_b, env)
        dist = hamming_distance(id_a, id_b)
        assert dist > 5

    def test_different_env_changes_id(self):
        elems = _make_elements([("OK", ElementType.BUTTON)])
        id_a = compute_state_id(elems, ["digital"])
        id_b = compute_state_id(elems, ["physical"])
        assert id_a != id_b

    def test_different_name_changes_id(self):
        elems_a = _make_elements([("OK", ElementType.BUTTON)])
        elems_b = _make_elements([("Confirm", ElementType.BUTTON)])
        id_a = compute_state_id(elems_a, ["digital"])
        id_b = compute_state_id(elems_b, ["digital"])
        assert id_a != id_b


class TestCollision:
    def test_collision_rate_below_1_percent(self):
        random.seed(42)
        ids = set()
        collisions = 0
        total = 1000
        for _ in range(total):
            name = f"btn_{random.randint(0, 999999)}"
            elems = [Element(type=ElementType.BUTTON, name=name, position=(0, 0, 100, 100))]
            sid = compute_state_id(elems, ["digital"])
            if sid in ids:
                collisions += 1
            ids.add(sid)
        collision_rate = collisions / total
        assert collision_rate < 0.01, f"Collision rate {collision_rate:.2%} >= 1%"


class TestAQSGameVsPhysical:
    def test_game_click_aqs_higher_than_physical(self):
        info_gain = 0.5
        exec_time = 1.0
        game_risk = 0.1
        physical_risk = 0.9

        aqs_game = calculate_aqs(info_gain, exec_time, game_risk)
        aqs_physical = calculate_aqs(info_gain, exec_time, physical_risk)
        assert aqs_game > aqs_physical

    def test_aqs_zero_risk(self):
        aqs = calculate_aqs(1.0, 1.0, 0.0)
        assert aqs == pytest.approx(1.0 / 1.0, rel=1e-3)

    def test_aqs_high_risk_penalty(self):
        aqs_low = calculate_aqs(1.0, 1.0, 0.0)
        aqs_high = calculate_aqs(1.0, 1.0, 0.5)
        assert aqs_low > aqs_high

    def test_aqs_zero_exec_time(self):
        aqs = calculate_aqs(1.0, 0.0, 0.0)
        assert aqs == pytest.approx(1.0 / 1e-6, rel=1e-3)


class TestHammingThreshold:
    def test_hamming_threshold_constant(self):
        assert HAMMING_THRESHOLD == 3

    def test_hamming_distance_zero_for_same_id(self):
        sid = "deadbeef12345678"
        assert hamming_distance(sid, sid) == 0
