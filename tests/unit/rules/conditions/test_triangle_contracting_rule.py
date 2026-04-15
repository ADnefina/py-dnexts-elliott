from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.triangle_contracting_rule import TriangleContractingRule


def test_triangle_contracting_wave_e_has_25_percent_lower_bound_and_must_be_shorter_than_wave_d():
    fn = condition(TriangleContractingRule(), "wde_a")

    assert fn(wave(gross_price_movement=100), wave(gross_price_movement=25)) is True
    assert fn(wave(gross_price_movement=100), wave(gross_price_movement=24.9)) is False
    assert fn(wave(gross_price_movement=100), wave(gross_price_movement=100)) is False

