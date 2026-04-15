from rules.conditions.diagonal_leading_rule import DiagonalLeadingRule


def test_diagonal_leading_rule_has_no_subtype_specific_conditions():
    assert DiagonalLeadingRule().conditions == {}

