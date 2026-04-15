import pytest

from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.impulse_rule import ImpulseRule


def valid_impulse_waves():
    return {
        "wave1": wave(low=10, high=20, gross_price_movement=10, gross_percentage_movement=10, duration=10),
        "wave2": wave(low=12, high=16, gross_price_movement=4, gross_percentage_movement=4, duration=8),
        "wave3": wave(low=16, high=36, gross_price_movement=20, gross_percentage_movement=20, duration=12),
        "wave4": wave(low=40, high=45, gross_price_movement=5, gross_percentage_movement=5, duration=8),
        "wave5": wave(low=45, high=61, gross_price_movement=16, gross_percentage_movement=16, duration=10),
    }


@pytest.mark.parametrize(
    ("key", "names"),
    [
        ("w12_a", ["wave1", "wave2"]),
        ("w12_b", ["wave1", "wave2"]),
        ("w12_c", ["wave1", "wave2"]),
        ("w124_a", ["wave1", "wave2", "wave4"]),
        ("w13_a", ["wave1", "wave3"]),
        ("w13_b", ["wave1", "wave3"]),
        ("w13_c", ["wave1", "wave3"]),
        ("w135_a", ["wave1", "wave3", "wave5"]),
        ("w135_b", ["wave1", "wave3", "wave5"]),
        ("w23_a", ["wave2", "wave3"]),
        ("w24_a", ["wave2", "wave4"]),
        ("w24_b", ["wave2", "wave4"]),
        ("w24_c", ["wave2", "wave4"]),
        ("w24_d", ["wave2", "wave4"]),
        ("w34_a", ["wave3", "wave4"]),
        ("w35_a", ["wave3", "wave5"]),
        ("w35_b", ["wave3", "wave5"]),
        ("w45_a", ["wave4", "wave5"]),
    ],
)
def test_impulse_conditions_pass_for_valid_five_wave_impulse(key, names):
    rule = ImpulseRule()
    waves = valid_impulse_waves()
    fn = condition(rule, key, trend="up" if key == "w12_a" else None)

    assert fn(*(waves[name] for name in names)) is True


def test_impulse_wave2_cannot_retrace_beyond_wave1_start_for_both_trends():
    rule = ImpulseRule()
    up_fn = condition(rule, "w12_a", trend="up")
    down_fn = condition(rule, "w12_a", trend="down")

    assert up_fn(wave(low=10, high=20), wave(low=10, high=16)) is False
    assert down_fn(wave(low=10, high=20), wave(low=12, high=20)) is False


def test_impulse_wave3_must_not_be_shorter_than_both_wave1_and_wave5():
    fn = condition(ImpulseRule(), "w135_a")

    assert fn(wave(gross_price_movement=10), wave(gross_price_movement=10), wave(gross_price_movement=11)) is True
    assert fn(wave(gross_price_movement=10), wave(gross_price_movement=9), wave(gross_price_movement=11)) is False


def test_impulse_wave4_must_not_overlap_wave1_or_wave2():
    fn = condition(ImpulseRule(), "w124_a")

    assert fn(wave(low=10, high=20), wave(low=22, high=25), wave(low=30, high=35)) is True
    assert fn(wave(low=10, high=20), wave(low=22, high=25), wave(low=19, high=23)) is False


def test_impulse_wave5_minimum_movement_against_wave4():
    fn = condition(ImpulseRule(), "w45_a")

    assert fn(wave(gross_price_movement=10), wave(gross_price_movement=7.1)) is True
    assert fn(wave(gross_price_movement=10), wave(gross_price_movement=7.0)) is False
