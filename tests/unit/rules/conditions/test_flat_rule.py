import pytest

from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.flat_rule import FlatRule


def valid_flat_waves():
    return {
        "waveA": wave(low=10, high=20, gross_price_movement=10, duration=10),
        "waveB": wave(low=12, high=20, gross_price_movement=8, duration=10),
        "waveC": wave(low=11, high=23, gross_price_movement=12, duration=10),
    }


@pytest.mark.parametrize(
    ("key", "names"),
    [
        ("wab_a", ["waveA", "waveB"]),
        ("wab_b", ["waveA", "waveB"]),
        ("wab_c", ["waveA", "waveB"]),
        ("wabc_a", ["waveA", "waveB", "waveC"]),
        ("wabc_b", ["waveA", "waveB", "waveC"]),
        ("wabc_c", ["waveA", "waveB", "waveC"]),
        ("wac_a", ["waveA", "waveC"]),
        ("wac_b", ["waveA", "waveC"]),
    ],
)
def test_flat_conditions_pass_for_valid_flat(key, names):
    waves = valid_flat_waves()
    fn = condition(FlatRule(), key, trend="up" if key == "wab_a" else None)

    assert fn(*(waves[name] for name in names)) is True


def test_flat_wave_b_must_retrace_at_least_70_percent_of_wave_a():
    up_fn = condition(FlatRule(), "wab_a", trend="up")
    down_fn = condition(FlatRule(), "wab_a", trend="down")

    assert up_fn(wave(gross_price_movement=10), wave(gross_price_movement=7)) is True
    assert up_fn(wave(gross_price_movement=10), wave(gross_price_movement=6.9)) is False
    assert down_fn(wave(gross_price_movement=10), wave(gross_price_movement=7)) is True
    assert down_fn(wave(gross_price_movement=10), wave(gross_price_movement=6.9)) is False


def test_flat_wave_c_must_overlap_wave_a_price_territory():
    fn = condition(FlatRule(), "wac_a")

    assert fn(wave(low=10, high=20), wave(low=15, high=25)) is True
    assert fn(wave(low=10, high=20), wave(low=21, high=25)) is False
