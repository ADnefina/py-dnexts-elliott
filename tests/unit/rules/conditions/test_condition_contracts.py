import pytest

from rules.conditions.diagonal_base_rule import DiagonalBaseRule
from rules.conditions.diagonal_ending_rule import DiagonalEndingRule
from rules.conditions.diagonal_leading_rule import DiagonalLeadingRule
from rules.conditions.flat_rule import FlatRule
from rules.conditions.impulse_rule import ImpulseRule
from rules.conditions.sideways_double_rule import SidewaysDoubleRule
from rules.conditions.sideways_triple_rule import SidewaysTripleRule
from rules.conditions.triangle_base_rule import TriangleBaseRule
from rules.conditions.triangle_contracting_rule import TriangleContractingRule
from rules.conditions.triangle_expanding_rule import TriangleExpandingRule
from rules.conditions.zigzag_double_rule import ZigzagDoubleRule
from rules.conditions.zigzag_rule import ZigzagRule
from rules.conditions.zigzag_triple_rule import ZigzagTripleRule

from tests.unit.rules.conditions.condition_helpers import assert_condition_contract


@pytest.mark.parametrize(
    ("rule_cls", "expected_keys"),
    [
        (DiagonalBaseRule, ["w12_a", "w135_a", "w135_b", "w14_a", "w23_a", "w234_a", "w24_a", "w345_a", "w35_a", "w45_a"]),
        (DiagonalEndingRule, ["w12_a", "w135_a", "w135_b", "w14_a", "w23_a", "w234_a", "w24_a", "w345_a", "w35_a", "w45_a"]),
        (DiagonalLeadingRule, ["w12_a", "w135_a", "w135_b", "w14_a", "w23_a", "w234_a", "w24_a", "w345_a", "w35_a", "w45_a"]),
        (FlatRule, ["wab_a", "wab_b", "wab_c", "wabc_a", "wabc_b", "wabc_c", "wac_a", "wac_b"]),
        (ImpulseRule, ["w12_a", "w12_b", "w12_c", "w124_a", "w13_a", "w13_b", "w13_c", "w135_a", "w135_b", "w23_a", "w24_a", "w24_b", "w24_c", "w24_d", "w34_a", "w35_a", "w35_b", "w45_a"]),
        (SidewaysDoubleRule, ["wwx_a", "wwx_b", "wwxy_a", "wwxy_b"]),
        (SidewaysTripleRule, ["wwxyxxz_a", "wwyz_a", "wyxx_a", "wyxxz_a", "wxxz_a"]),
        (TriangleBaseRule, ["wcd_a"]),
        (TriangleContractingRule, ["wab_a", "wab_b", "wabcde_a", "wade_a", "wae_a", "wbc_a", "wbc_b", "wcd_a", "wcd_b", "wce_a", "wde_a"]),
        (TriangleExpandingRule, ["wabcde_a", "wbc_a", "wcd_a", "wde_a"]),
        (ZigzagRule, ["wab_a", "wab_b", "wab_c", "wac_a", "wac_b", "wbc_a", "wbc_b", "wbc_c", "wbc_d"]),
        (ZigzagDoubleRule, ["wwx_a", "wwx_b", "wwx_c", "wwx_d", "wwxy_a", "wwy_a", "wxy_a"]),
        (ZigzagTripleRule, ["wwxyxxz_a", "wwyz_a", "wyxx_a", "wyxx_b", "wxxz_a"]),
    ],
)
def test_condition_rule_contracts_match_current_business_rules(rule_cls, expected_keys):
    assert_condition_contract(rule_cls(), expected_keys)
