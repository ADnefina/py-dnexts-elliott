import pytest

from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.sideways_double_rule import SidewaysDoubleRule
from rules.conditions.sideways_triple_rule import SidewaysTripleRule
from rules.conditions.zigzag_double_rule import ZigzagDoubleRule
from rules.conditions.zigzag_triple_rule import ZigzagTripleRule


@pytest.mark.parametrize(
    ("rule_cls", "waves", "cases"),
    [
        (
            ZigzagDoubleRule,
            {
                "waveW": wave(gross_price_movement=10, duration=10),
                "waveX": wave(gross_price_movement=3, duration=10),
                "waveY": wave(gross_price_movement=12, duration=10),
            },
            [
                ("wwx_a", ["waveW", "waveX"]),
                ("wwx_b", ["waveW", "waveX"]),
                ("wwx_c", ["waveW", "waveX"]),
                ("wwx_d", ["waveW", "waveX"]),
                ("wwxy_a", ["waveW", "waveX", "waveY"]),
                ("wwy_a", ["waveW", "waveY"]),
                ("wxy_a", ["waveX", "waveY"]),
            ],
        ),
        (
            SidewaysDoubleRule,
            {
                "waveW": wave(high=20, low=10, gross_price_movement=10, duration=10),
                "waveX": wave(high=18, low=10, gross_price_movement=8, duration=10),
                "waveY": wave(high=24, low=12, gross_price_movement=12, duration=10),
            },
            [
                ("wwx_a", ["waveW", "waveX"]),
                ("wwx_b", ["waveW", "waveX"]),
                ("wwxy_a", ["waveW", "waveX", "waveY"]),
                ("wwxy_b", ["waveW", "waveX", "waveY"]),
            ],
        ),
        (
            ZigzagTripleRule,
            {
                "waveW": wave(gross_price_movement=10, duration=10),
                "waveX": wave(gross_price_movement=3, duration=10),
                "waveY": wave(gross_price_movement=12, duration=10),
                "waveXX": wave(gross_price_movement=4, duration=10),
                "waveZ": wave(gross_price_movement=12, duration=10),
            },
            [
                ("wwxyxxz_a", ["waveW", "waveX", "waveY", "waveXX", "waveZ"]),
                ("wwyz_a", ["waveW", "waveY", "waveZ"]),
                ("wyxx_a", ["waveY", "waveXX"]),
                ("wyxx_b", ["waveY", "waveXX"]),
                ("wxxz_a", ["waveXX", "waveZ"]),
            ],
        ),
        (
            SidewaysTripleRule,
            {
                "waveW": wave(high=20, low=10, gross_price_movement=10, duration=10),
                "waveX": wave(high=18, low=10, gross_price_movement=8, duration=10),
                "waveY": wave(high=24, low=12, gross_price_movement=12, duration=10),
                "waveXX": wave(high=19, low=10, gross_price_movement=9, duration=10),
                "waveZ": wave(high=24, low=12, gross_price_movement=12, duration=10),
            },
            [
                ("wwxyxxz_a", ["waveW", "waveX", "waveY", "waveXX", "waveZ"]),
                ("wwyz_a", ["waveW", "waveY", "waveZ"]),
                ("wyxx_a", ["waveY", "waveXX"]),
                ("wyxxz_a", ["waveY", "waveXX", "waveZ"]),
                ("wxxz_a", ["waveXX", "waveZ"]),
            ],
        ),
    ],
)
def test_double_and_triple_correction_rules_pass_for_valid_composites(rule_cls, waves, cases):
    rule = rule_cls()

    for key, names in cases:
        assert condition(rule, key)(*(waves[name] for name in names)) is True


def test_zigzag_double_x_wave_has_minimum_and_maximum_retrace_bounds():
    rule = ZigzagDoubleRule()

    assert condition(rule, "wwx_b")(wave(gross_price_movement=10), wave(gross_price_movement=2)) is True
    assert condition(rule, "wwx_b")(wave(gross_price_movement=10), wave(gross_price_movement=1.9)) is False
    assert condition(rule, "wwx_c")(wave(gross_price_movement=10), wave(gross_price_movement=29.9)) is True
    assert condition(rule, "wwx_c")(wave(gross_price_movement=10), wave(gross_price_movement=30)) is False


def test_sideways_double_x_wave_requires_70_percent_retrace_and_y_uses_larger_w_or_x_duration():
    rule = SidewaysDoubleRule()

    assert condition(rule, "wwx_a")(wave(gross_price_movement=10), wave(gross_price_movement=7)) is True
    assert condition(rule, "wwx_a")(wave(gross_price_movement=10), wave(gross_price_movement=6.9)) is False
    assert condition(rule, "wwxy_b")(
        wave(gross_price_movement=10, duration=1),
        wave(gross_price_movement=10, duration=10),
        wave(gross_price_movement=50, duration=50),
    ) is True
    assert condition(rule, "wwxy_b")(
        wave(gross_price_movement=10, duration=1),
        wave(gross_price_movement=10, duration=10),
        wave(gross_price_movement=50, duration=51),
    ) is False


def test_triple_z_wave_is_limited_by_previous_composite_waves():
    assert condition(ZigzagTripleRule(), "wwyz_a")(
        wave(gross_price_movement=10),
        wave(gross_price_movement=12),
        wave(gross_price_movement=49.9),
    ) is True
    assert condition(ZigzagTripleRule(), "wwyz_a")(
        wave(gross_price_movement=10),
        wave(gross_price_movement=12),
        wave(gross_price_movement=50),
    ) is False
    assert condition(SidewaysTripleRule(), "wwyz_a")(
        wave(gross_price_movement=10),
        wave(gross_price_movement=12),
        wave(gross_price_movement=20),
    ) is True
    assert condition(SidewaysTripleRule(), "wwyz_a")(
        wave(gross_price_movement=10),
        wave(gross_price_movement=12),
        wave(gross_price_movement=20.1),
    ) is False
