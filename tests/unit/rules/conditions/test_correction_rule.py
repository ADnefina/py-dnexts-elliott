import pytest

from tests.unit.rules.conditions.condition_helpers import condition, wave
from rules.conditions.correction_rule import CorrectionRule
from rules.conditions.diagonal_ending_rule import DiagonalEndingRule
from rules.conditions.diagonal_leading_rule import DiagonalLeadingRule


def test_diagonal_leading_and_ending_have_no_subtype_specific_conditions():
    assert DiagonalLeadingRule().conditions == {}
    assert DiagonalEndingRule().conditions == {}


@pytest.mark.parametrize(
    ("key", "waves"),
    [
        ("w2_1", [wave(high=20, low=10), wave(high=18, low=12)]),
        ("w2_2", [wave(high=20, low=10), wave(high=18, low=9)]),
        ("w2_3", [wave(high=20, low=10), wave(high=15, low=10)]),
        ("w2_4", [wave(duration=10), wave(duration=99)]),
        ("w2_5", [wave(gross_price_movement=10), wave(gross_price_movement=7)]),
        ("w2_6", [wave(gross_price_movement=10), wave(gross_price_movement=26)]),
        ("w2_7", [wave(low=10, high=20), wave(low=10, high=16)]),
        ("w3_1", [wave(duration=10), wave(duration=99)]),
        ("w3_2", [wave(gross_price_movement=10), wave(gross_price_movement=4)]),
    ],
)
def test_correction_rule_conditions_pass_for_valid_abc_correction(key, waves):
    assert condition(CorrectionRule(), key)(*waves) is True


def test_correction_rule_wave_b_has_retrace_bounds_against_wave_a():
    rule = CorrectionRule()

    assert condition(rule, "w2_7")(wave(low=10, high=20), wave(low=10, high=16.17)) is True
    assert condition(rule, "w2_7")(wave(low=10, high=20), wave(low=10, high=16.18)) is False
    assert condition(rule, "w3_2")(wave(low=10, high=20), wave(low=10, high=13.51)) is True
    assert condition(rule, "w3_2")(wave(low=10, high=20), wave(low=10, high=13.5)) is False
