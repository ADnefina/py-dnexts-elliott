from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.triangle_expanding_rule import TriangleExpandingRule


def test_triangle_expanding_wave_e_must_expand_beyond_d_but_keep_d_at_least_half_of_e():
    fn = condition(TriangleExpandingRule(), "wde_a")

    assert fn(wave(gross_price_movement=30), wave(gross_price_movement=40)) is True
    assert fn(wave(gross_price_movement=30), wave(gross_price_movement=30)) is False
    assert fn(wave(gross_price_movement=30), wave(gross_price_movement=61)) is False

