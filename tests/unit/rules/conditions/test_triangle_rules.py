import pytest

from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.triangle_base_rule import TriangleBaseRule
from rules.conditions.triangle_contracting_rule import TriangleContractingRule
from rules.conditions.triangle_expanding_rule import TriangleExpandingRule


def valid_contracting_triangle_waves():
    return {
        "waveA": wave(low=10, high=30, gross_price_movement=20, duration=10),
        "waveB": wave(low=12, high=31, gross_price_movement=19, duration=10),
        "waveC": wave(low=14, high=30, gross_price_movement=16, duration=10),
        "waveD": wave(low=16, high=28, gross_price_movement=12, duration=10),
        "waveE": wave(low=18, high=26, gross_price_movement=8, duration=10, candle_end_high=25, candle_end_low=20, candle_end_close=22),
    }


def valid_expanding_triangle_waves():
    return {
        "waveA": wave(gross_price_movement=10, duration=10),
        "waveB": wave(gross_price_movement=12, duration=10),
        "waveC": wave(gross_price_movement=20, duration=10),
        "waveD": wave(gross_price_movement=30, duration=10),
        "waveE": wave(gross_price_movement=40, duration=10),
    }


def test_triangle_base_duration_limit_for_wave_d_against_wave_c():
    fn = condition(TriangleBaseRule(), "wcd_a")

    assert fn(wave(duration=10), wave(duration=40)) is True
    assert fn(wave(duration=10), wave(duration=40.1)) is False


@pytest.mark.parametrize(
    ("key", "names"),
    [
        ("wab_a", ["waveA", "waveB"]),
        ("wab_b", ["waveA", "waveB"]),
        ("wabcde_a", ["waveA", "waveB", "waveC", "waveD", "waveE"]),
        ("wade_a", ["waveA", "waveD", "waveE"]),
        ("wae_a", ["waveA", "waveE"]),
        ("wbc_a", ["waveB", "waveC"]),
        ("wbc_b", ["waveB", "waveC"]),
        ("wcd_a", ["waveC", "waveD"]),
        ("wcd_b", ["waveC", "waveD"]),
        ("wce_a", ["waveC", "waveE"]),
        ("wde_a", ["waveD", "waveE"]),
    ],
)
def test_contracting_triangle_conditions_pass_for_valid_contracting_triangle(key, names):
    waves = valid_contracting_triangle_waves()
    fn = condition(TriangleContractingRule(), key, trend="up" if key == "wade_a" else None)

    assert fn(*(waves[name] for name in names)) is True


def test_contracting_triangle_e_wave_must_be_between_25_and_100_percent_of_wave_d():
    fn = condition(TriangleContractingRule(), "wde_a")

    assert fn(wave(gross_price_movement=100), wave(gross_price_movement=25)) is True
    assert fn(wave(gross_price_movement=100), wave(gross_price_movement=24.9)) is False
    assert fn(wave(gross_price_movement=100), wave(gross_price_movement=100)) is False


def test_contracting_triangle_e_wave_must_end_inside_wave_a_price_territory():
    fn = condition(TriangleContractingRule(), "wae_a")
    wave_a = wave(low=10, high=20)

    assert fn(wave_a, wave(candle_end_high=25, candle_end_low=8, candle_end_close=15)) is True
    assert fn(wave_a, wave(candle_end_high=25, candle_end_low=21, candle_end_close=22)) is False


@pytest.mark.parametrize(
    ("key", "names"),
    [
        ("wabcde_a", ["waveA", "waveB", "waveC", "waveD", "waveE"]),
        ("wbc_a", ["waveB", "waveC"]),
        ("wcd_a", ["waveC", "waveD"]),
        ("wde_a", ["waveD", "waveE"]),
    ],
)
def test_expanding_triangle_conditions_pass_for_valid_expanding_triangle(key, names):
    waves = valid_expanding_triangle_waves()

    assert condition(TriangleExpandingRule(), key)(*(waves[name] for name in names)) is True


def test_expanding_triangle_b_c_d_e_expand_with_minimum_50_percent_relationships():
    rule = TriangleExpandingRule()

    assert condition(rule, "wbc_a")(wave(gross_price_movement=10), wave(gross_price_movement=20)) is True
    assert condition(rule, "wbc_a")(wave(gross_price_movement=9.9), wave(gross_price_movement=20)) is False
    assert condition(rule, "wcd_a")(wave(gross_price_movement=15), wave(gross_price_movement=30)) is True
    assert condition(rule, "wcd_a")(wave(gross_price_movement=14.9), wave(gross_price_movement=30)) is False
    assert condition(rule, "wde_a")(wave(gross_price_movement=30), wave(gross_price_movement=40)) is True
    assert condition(rule, "wde_a")(wave(gross_price_movement=30), wave(gross_price_movement=61)) is False
