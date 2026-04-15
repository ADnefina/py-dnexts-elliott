from rules.conditions.diagonal_ending_rule import DiagonalEndingRule


def test_diagonal_ending_rule_has_no_subtype_specific_conditions():
    assert DiagonalEndingRule().conditions == {}

