from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.sideways_triple_rule import SidewaysTripleRule


def test_sideways_triple_z_limit_tightens_when_wave_y_exceeds_wave_w():
    fn = condition(SidewaysTripleRule(), "wwyz_a")

    assert fn(wave(gross_price_movement=10), wave(gross_price_movement=12), wave(gross_price_movement=20)) is True
    assert fn(wave(gross_price_movement=10), wave(gross_price_movement=12), wave(gross_price_movement=20.1)) is False
