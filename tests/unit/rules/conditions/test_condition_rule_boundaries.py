from types import SimpleNamespace

from rules.conditions.diagonal_base_rule import DiagonalBaseRule
from rules.conditions.sideways_double_rule import SidewaysDoubleRule
from rules.conditions.triangle_contracting_rule import TriangleContractingRule


def test_diagonal_base_w135_a_allows_wave3_tied_with_one_of_wave1_or_wave5():
    condition = DiagonalBaseRule().conditions["w135_a"]["function"]

    wave1 = SimpleNamespace(length=10.0)
    wave3_equal_to_wave1 = SimpleNamespace(length=10.0)
    wave5 = SimpleNamespace(length=11.0)
    wave3_shorter_than_both = SimpleNamespace(length=9.0)
    wave1_shorter_than_wave3 = SimpleNamespace(length=8.0)

    assert condition(wave1, wave3_equal_to_wave1, wave5) is True
    assert condition(wave1, wave3_shorter_than_both, wave5) is False
    assert condition(wave1_shorter_than_wave3, wave3_shorter_than_both, wave5) is True


def test_sideways_double_wwxy_b_uses_larger_duration_between_wave_w_and_wave_x():
    condition = SidewaysDoubleRule().conditions["wwxy_b"]["function"]

    wave_w = SimpleNamespace(gross_price_movement=10.0, duration=1)
    wave_x = SimpleNamespace(gross_price_movement=10.0, duration=10)
    wave_y_at_limit = SimpleNamespace(gross_price_movement=50.0, duration=50)
    wave_y_over_limit = SimpleNamespace(gross_price_movement=50.0, duration=51)

    assert condition(wave_w, wave_x, wave_y_at_limit) is True
    assert condition(wave_w, wave_x, wave_y_over_limit) is False


def test_triangle_contracting_wde_a_uses_25_percent_lower_bound_and_matching_message():
    rule = TriangleContractingRule()
    condition = rule.conditions["wde_a"]["function"]
    message = rule.conditions["wde_a"]["message"]

    wave_d = SimpleNamespace(gross_price_movement=100.0)
    wave_e_at_lower_bound = SimpleNamespace(gross_price_movement=25.0)
    wave_e_below_lower_bound = SimpleNamespace(gross_price_movement=24.9)
    wave_e_equal_to_wave_d = SimpleNamespace(gross_price_movement=100.0)

    assert condition(wave_d, wave_e_at_lower_bound) is True
    assert condition(wave_d, wave_e_below_lower_bound) is False
    assert condition(wave_d, wave_e_equal_to_wave_d) is False
    assert "25%" in message
