import pytest

from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.zigzag_rule import ZigzagRule


def valid_zigzag_waves():
    return {
        "waveA": wave(low=10, high=20, gross_price_movement=10, duration=10),
        "waveB": wave(low=12, high=15, gross_price_movement=3, duration=10),
        "waveC": wave(low=0, high=12, gross_price_movement=12, duration=10),
    }


@pytest.mark.parametrize(
    ("key", "names"),
    [
        ("wab_a", ["waveA", "waveB"]),
        ("wab_b", ["waveA", "waveB"]),
        ("wab_c", ["waveA", "waveB"]),
        ("wac_a", ["waveA", "waveC"]),
        ("wac_b", ["waveA", "waveC"]),
        ("wbc_a", ["waveB", "waveC"]),
        ("wbc_b", ["waveB", "waveC"]),
        ("wbc_c", ["waveB", "waveC"]),
        ("wbc_d", ["waveB", "waveC"]),
    ],
)
def test_zigzag_conditions_pass_for_valid_zigzag(key, names):
    waves = valid_zigzag_waves()

    assert condition(ZigzagRule(), key)(*(waves[name] for name in names)) is True


def test_zigzag_wave_b_must_be_shorter_but_not_too_small():
    rule = ZigzagRule()

    assert condition(rule, "wab_a")(wave(high=20, low=10), wave(high=15, low=12)) is True
    assert condition(rule, "wab_a")(wave(high=20, low=10), wave(high=25, low=12)) is False
    assert condition(rule, "wab_b")(wave(gross_price_movement=10), wave(gross_price_movement=2)) is True
    assert condition(rule, "wab_b")(wave(gross_price_movement=10), wave(gross_price_movement=1.9)) is False


def test_zigzag_wave_c_must_exceed_ninety_percent_of_wave_b():
    item = ZigzagRule().conditions["wbc_a"]

    assert item.get("enabled", True) is True
    assert item["function"](wave(gross_price_movement=10), wave(gross_price_movement=9.1)) is True
    assert item["function"](wave(gross_price_movement=10), wave(gross_price_movement=9.0)) is False
