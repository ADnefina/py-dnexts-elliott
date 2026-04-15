from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.sideways_double_rule import SidewaysDoubleRule


def test_sideways_double_x_retraces_70_percent_and_y_uses_larger_w_or_x_duration():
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

