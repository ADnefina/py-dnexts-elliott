from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.triangle_base_rule import TriangleBaseRule


def test_triangle_base_wave_d_duration_is_limited_by_wave_c():
    fn = condition(TriangleBaseRule(), "wcd_a")

    assert fn(wave(duration=10), wave(duration=40)) is True
    assert fn(wave(duration=10), wave(duration=40.1)) is False

