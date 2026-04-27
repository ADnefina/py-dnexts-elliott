from dnextsutils.enums import DNextsEnumWaveType
from rules.conditions.diagonal_base_rule import DiagonalBaseRule
from rules.conditions.diagonal_leading_rule import DiagonalLeadingRule


def test_diagonal_leading_rule_inherits_diagonal_base_rule():
    rule = DiagonalLeadingRule()

    assert isinstance(rule, DiagonalBaseRule)
    assert rule.name == DNextsEnumWaveType.DIAGONAL_LEADING.value
    assert list(rule.get_rule_keys()) == list(DiagonalBaseRule().get_rule_keys())
