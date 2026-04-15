import pytest

from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.diagonal_base_rule import DiagonalBaseRule


def valid_diagonal_waves():
    return {
        "wave1": wave(low=10, high=20, gross_price_movement=10, duration=10),
        "wave2": wave(low=12, high=17, gross_price_movement=5, duration=10),
        "wave3": wave(low=17, high=29, gross_price_movement=12, duration=10),
        "wave4": wave(low=16, high=18, gross_price_movement=4, duration=10),
        "wave5": wave(low=18, high=27, gross_price_movement=9, duration=10),
    }


@pytest.mark.parametrize(
    ("key", "names"),
    [
        ("w12_a", ["wave1", "wave2"]),
        ("w135_a", ["wave1", "wave3", "wave5"]),
        ("w135_b", ["wave1", "wave3", "wave5"]),
        ("w14_a", ["wave1", "wave4"]),
        ("w23_a", ["wave2", "wave3"]),
        ("w234_a", ["wave2", "wave3", "wave4"]),
        ("w24_a", ["wave2", "wave4"]),
        ("w345_a", ["wave3", "wave4", "wave5"]),
        ("w35_a", ["wave3", "wave5"]),
        ("w45_a", ["wave4", "wave5"]),
    ],
)
def test_diagonal_base_conditions_pass_for_valid_diagonal(key, names):
    waves = valid_diagonal_waves()
    fn = condition(DiagonalBaseRule(), key, trend="up" if key == "w14_a" else None)

    assert fn(*(waves[name] for name in names)) is True


def test_diagonal_wave4_can_overlap_wave1_but_not_go_beyond_wave1_start():
    up_fn = condition(DiagonalBaseRule(), "w14_a", trend="up")
    down_fn = condition(DiagonalBaseRule(), "w14_a", trend="down")

    assert up_fn(wave(low=10, high=20), wave(low=10.1, high=18)) is True
    assert up_fn(wave(low=10, high=20), wave(low=10, high=18)) is False
    assert down_fn(wave(low=10, high=20), wave(low=12, high=19.9)) is True
    assert down_fn(wave(low=10, high=20), wave(low=12, high=20)) is False


def test_diagonal_wave5_must_not_be_longest_and_must_reach_wave4_minimum():
    rule = DiagonalBaseRule()

    assert condition(rule, "w135_b")(wave(gross_price_movement=10), wave(gross_price_movement=12), wave(gross_price_movement=12)) is True
    assert condition(rule, "w135_b")(wave(gross_price_movement=10), wave(gross_price_movement=12), wave(gross_price_movement=13)) is False
    assert condition(rule, "w45_a")(wave(gross_price_movement=10), wave(gross_price_movement=8)) is True
    assert condition(rule, "w45_a")(wave(gross_price_movement=10), wave(gross_price_movement=7.9)) is False


def test_diagonal_slope_uses_price_delta_over_index_delta():
    assert DiagonalBaseRule().slope(2, 6, 10.0, 18.0) == 2.0
