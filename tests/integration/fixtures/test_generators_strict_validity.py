from __future__ import annotations

import pytest

from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.utils import DNextsDatetimeUtil
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.conditions.diagonal_base_rule import DiagonalBaseRule
from rules.conditions.flat_rule import FlatRule
from rules.conditions.impulse_rule import ImpulseRule
from rules.conditions.sideways_double_rule import SidewaysDoubleRule
from rules.conditions.sideways_triple_rule import SidewaysTripleRule
from rules.conditions.triangle_contracting_rule import TriangleContractingRule
from rules.conditions.triangle_expanding_rule import TriangleExpandingRule
from rules.conditions.zigzag_double_rule import ZigzagDoubleRule
from rules.conditions.zigzag_rule import ZigzagRule
from rules.conditions.zigzag_triple_rule import ZigzagTripleRule
from rules.geometries.diagonal_geometry_checker import DiagonalGeometryChecker
from rules.geometries.triangle_geometry_base_checker_v2 import TriangleGeometryBaseCheckerV2
from rules.rule_validator import RuleValidator
from tests.fixtures.generators.trade_data_diagonal_ending_generator import TradeDataDiagonalEndingGenerator
from tests.fixtures.generators.trade_data_diagonal_leading_generator import TradeDataDiagonalLeadingGenerator
from tests.fixtures.generators.trade_data_flat_generator import TradeDataFlatGenerator
from tests.fixtures.generators.trade_data_impulse_generator import TradeDataImpulseGenerator
from tests.fixtures.generators.trade_data_sideways_double_generator import TradeDataSidewaysDoubleGenerator
from tests.fixtures.generators.trade_data_sideways_triple_generator import TradeDataSidewaysTripleGenerator
from tests.fixtures.generators.trade_data_triangle_contracting_generator import TradeDataTriangleContractingGenerator
from tests.fixtures.generators.trade_data_triangle_expanding_generator import TradeDataTriangleExpandingGenerator
from tests.fixtures.generators.trade_data_zigzag_double_generator import TradeDataZigzagDoubleGenerator
from tests.fixtures.generators.trade_data_zigzag_generator import TradeDataZigzagGenerator
from tests.fixtures.generators.trade_data_zigzag_triple_generator import TradeDataZigzagTripleGenerator


def build_payload(wave_type: DNextsEnumWaveType, market_trend: DNextsEnumMarketTrend) -> JobPayload:
    return JobPayload(
        market_trend=market_trend,
        wave_type=wave_type,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_week,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=15,
        timestamp_start=DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
        timestamp_end=DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00"),
    )


CASES = [
    (
        "impulse",
        DNextsEnumWaveType.IMPULSE,
        DNextsEnumMarketTrend.UPTREND,
        TradeDataImpulseGenerator.generate_valid_elliott_waves,
        ImpulseRule,
        None,
    ),
    (
        "diagonal_leading",
        DNextsEnumWaveType.DIAGONAL_LEADING,
        DNextsEnumMarketTrend.UPTREND,
        TradeDataDiagonalLeadingGenerator.generate_valid_elliott_waves,
        DiagonalBaseRule,
        DiagonalGeometryChecker,
    ),
    (
        "diagonal_ending",
        DNextsEnumWaveType.DIAGONAL_ENDING,
        DNextsEnumMarketTrend.UPTREND,
        TradeDataDiagonalEndingGenerator.generate_valid_elliott_waves,
        DiagonalBaseRule,
        DiagonalGeometryChecker,
    ),
    (
        "flat",
        DNextsEnumWaveType.FLAT,
        DNextsEnumMarketTrend.DOWNTREND,
        TradeDataFlatGenerator.generate_downtrend_elliott_waves,
        FlatRule,
        None,
    ),
    (
        "zigzag",
        DNextsEnumWaveType.ZIGZAG,
        DNextsEnumMarketTrend.DOWNTREND,
        TradeDataZigzagGenerator.generate_valid_elliott_waves,
        ZigzagRule,
        None,
    ),
    (
        "zigzag_double",
        DNextsEnumWaveType.ZIGZAG_DOUBLE,
        DNextsEnumMarketTrend.DOWNTREND,
        TradeDataZigzagDoubleGenerator.generate_valid_elliott_waves,
        ZigzagDoubleRule,
        None,
    ),
    (
        "zigzag_triple",
        DNextsEnumWaveType.ZIGZAG_TRIPLE,
        DNextsEnumMarketTrend.DOWNTREND,
        TradeDataZigzagTripleGenerator.generate_valid_elliott_waves,
        ZigzagTripleRule,
        None,
    ),
    (
        "sideways_double",
        DNextsEnumWaveType.SIDEWAYS_DOUBLE,
        DNextsEnumMarketTrend.DOWNTREND,
        TradeDataSidewaysDoubleGenerator.generate_valid_elliott_waves,
        SidewaysDoubleRule,
        None,
    ),
    (
        "sideways_triple",
        DNextsEnumWaveType.SIDEWAYS_TRIPLE,
        DNextsEnumMarketTrend.DOWNTREND,
        TradeDataSidewaysTripleGenerator.generate_valid_elliott_waves,
        SidewaysTripleRule,
        None,
    ),
    (
        "triangle_contracting_up",
        DNextsEnumWaveType.TRIANGLE_CONTRACTING,
        DNextsEnumMarketTrend.UPTREND,
        TradeDataTriangleContractingGenerator.generate_valid_elliott_waves_by_market_trend,
        TriangleContractingRule,
        TriangleGeometryBaseCheckerV2,
    ),
    (
        "triangle_contracting_down",
        DNextsEnumWaveType.TRIANGLE_CONTRACTING,
        DNextsEnumMarketTrend.DOWNTREND,
        TradeDataTriangleContractingGenerator.generate_valid_elliott_waves_by_market_trend,
        TriangleContractingRule,
        TriangleGeometryBaseCheckerV2,
    ),
    (
        "triangle_expanding_up",
        DNextsEnumWaveType.TRIANGLE_EXPANDING,
        DNextsEnumMarketTrend.UPTREND,
        TradeDataTriangleExpandingGenerator.generate_valid_elliott_waves_by_market_trend,
        TriangleExpandingRule,
        TriangleGeometryBaseCheckerV2,
    ),
    (
        "triangle_expanding_down",
        DNextsEnumWaveType.TRIANGLE_EXPANDING,
        DNextsEnumMarketTrend.DOWNTREND,
        TradeDataTriangleExpandingGenerator.generate_valid_elliott_waves_by_market_trend,
        TriangleExpandingRule,
        TriangleGeometryBaseCheckerV2,
    ),
]


@pytest.mark.parametrize(
    "case_name,wave_type,market_trend,generator,rule_class,geometry_checker",
    CASES,
    ids=[case[0] for case in CASES],
)
def test_generator_returns_only_strictly_valid_waves(
    case_name,
    wave_type,
    market_trend,
    generator,
    rule_class,
    geometry_checker,
):
    job_payload = build_payload(wave_type=wave_type, market_trend=market_trend)
    waves = generator(job_payload=job_payload)

    assert waves, f"{case_name} did not generate any waves"
    for wave in waves:
        err, rules_ok = RuleValidator(elliott_wave=wave, job_payload=job_payload).check_rule(rule_class())
        assert err is None
        assert rules_ok is True

        if geometry_checker is TriangleGeometryBaseCheckerV2:
            geometry_result = geometry_checker(elliott_wave=wave).validate()
        elif geometry_checker is not None:
            geometry_result = geometry_checker(elliott_wave=wave).check_all_rules()
        else:
            geometry_result = {"result": True}

        assert geometry_result["result"] is True
