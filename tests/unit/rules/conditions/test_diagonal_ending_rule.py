from dnextsutils.enums import DNextsEnumWaveType
from rules.conditions.diagonal_base_rule import DiagonalBaseRule
from rules.conditions.diagonal_ending_rule import DiagonalEndingRule


def test_diagonal_ending_rule_inherits_diagonal_base_rule():
    rule = DiagonalEndingRule()

    assert isinstance(rule, DiagonalBaseRule)
    assert rule.name == DNextsEnumWaveType.DIAGONAL_ENDING.value
    assert list(rule.get_rule_keys()) == list(DiagonalBaseRule().get_rule_keys())
