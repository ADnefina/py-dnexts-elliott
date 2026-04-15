from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.zigzag_triple_rule import ZigzagTripleRule


def test_zigzag_triple_z_wave_is_limited_by_w_and_y():
    fn = condition(ZigzagTripleRule(), "wwyz_a")

    assert fn(wave(gross_price_movement=10), wave(gross_price_movement=12), wave(gross_price_movement=49.9)) is True
    assert fn(wave(gross_price_movement=10), wave(gross_price_movement=12), wave(gross_price_movement=50)) is False

