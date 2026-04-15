from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.zigzag_double_rule import ZigzagDoubleRule


def test_zigzag_double_x_wave_retrace_is_between_20_percent_and_three_times_w():
    rule = ZigzagDoubleRule()

    assert condition(rule, "wwx_b")(wave(gross_price_movement=10), wave(gross_price_movement=2)) is True
    assert condition(rule, "wwx_b")(wave(gross_price_movement=10), wave(gross_price_movement=1.9)) is False
    assert condition(rule, "wwx_c")(wave(gross_price_movement=10), wave(gross_price_movement=29.9)) is True
    assert condition(rule, "wwx_c")(wave(gross_price_movement=10), wave(gross_price_movement=30)) is False

