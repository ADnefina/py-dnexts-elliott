from collections.abc import KeysView
from types import SimpleNamespace

from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.geometries.diagonal_geometry_checker import DiagonalGeometryChecker
from rules.conditions.diagonal_base_rule import DiagonalBaseRule
from rules.conditions.diagonal_leading_rule import DiagonalLeadingRule
from rules.rule_validator import RuleValidator
from tests.fixtures.generators.trade_data_diagonal_leading_generator import TradeDataDiagonalLeadingGenerator
from dnextsutils.utils import DNextsDatetimeUtil


def test_diagonal_base_w135_a_allows_wave3_tied_with_one_of_wave1_or_wave5():
    condition = DiagonalBaseRule().conditions["w135_a"]["function"]

    wave1 = SimpleNamespace(length=10.0)
    wave3_equal_to_wave1 = SimpleNamespace(length=10.0)
    wave5 = SimpleNamespace(length=11.0)
    wave3_shorter_than_both = SimpleNamespace(length=9.0)
    wave1_shorter_than_wave3 = SimpleNamespace(length=8.0)

    assert condition(wave1, wave3_equal_to_wave1, wave5) is True
    assert condition(wave1, wave3_shorter_than_both, wave5) is False
    assert condition(wave1_shorter_than_wave3, wave3_shorter_than_both, wave5) is True


def test_geometries():
    for market_trend in [DNextsEnumMarketTrend.UPTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.DIAGONAL_LEADING,
            pair="BTC/USDT",
            exchange="binance",
            timeframe=DNextsEnumTimeframe.one_week,
            timeframe_stop=DNextsEnumTimeframe.one_hour,
            skip=15,
            timestamp_start=DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
            timestamp_end=DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00"),
        )
        timeframe = job_payload.timeframe

        #
        # DNextsLogUtil.debug(f"will generate valid elliott wave patterns using the timeframe={timeframe}")
        elliott_waves = TradeDataDiagonalLeadingGenerator.generate_valid_elliott_waves(job_payload=job_payload)
        assert elliott_waves is not None, f"[test_geometries]failed to generate_valid_elliott_waves for timeframe={timeframe}"
        assert len(elliott_waves) > 0

        #
        all_ok = False
        for wave in elliott_waves:

            #
            #   几何检查
            #
            geometry_checker = DiagonalGeometryChecker(elliott_wave=wave)
            results = geometry_checker.check_all_rules()
            if results["result"]:
                all_ok = True
                break

                #
        assert all_ok

        # #   规则1 -
        # #   💎 楔形结构必须运行在两条通道线之间，或其偏离不得超过整体价格运动幅度的10%
        # #   每个浪的 high/low 必须落在通道线之间或距离上下轨不超过 gross movement 的10%
        # assert (
        #     results["check_diagonals_within_channel_v2"] is True
        # ), f"[test_geometries]failed to check_diagonals_within_channel_v2 for timeframe={timeframe}"

        # #   规则2 -
        # #   💎 楔形结构的通道线必须收敛，且须朝同一方向倾斜，且不得为水平线
        # #   通道线是否收敛且斜率同向且非水平
        # #   通道上下轨是否斜率方向相同；是否相交（收敛）；斜率不能为0（排除水平线）
        # #
        # assert (
        #     results["check_channel_lines_converge"] is True
        # ), f"[test_geometries]failed to check_channel_lines_converge for timeframe={timeframe}"

        # #   规则2 -
        # #   💎 楔形结构的通道线必须收敛，且须朝同一方向倾斜，且不得为水平线
        # #   通道交点是否在浪5之后且不超过4个浪长度
        # #   通道上下轨延长线交点是否出现在浪5之后，且不超过4个浪单位的距离
        # #
        # assert (
        #     results["check_intersection_beyond_pattern"] is True
        # ), f"[test_geometries]failed to check_intersection_beyond_pattern for timeframe={timeframe}"


def test_all_rules():
    for market_trend in [DNextsEnumMarketTrend.UPTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.DIAGONAL_LEADING,
            pair="BTC/USDT",
            exchange="binance",
            timeframe=DNextsEnumTimeframe.one_week,
            timeframe_stop=DNextsEnumTimeframe.one_hour,
            skip=15,
            timestamp_start=DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
            timestamp_end=DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00"),
        )
        timeframe = job_payload.timeframe

        #
        # DNextsLogUtil.debug(f"will generate valid elliott wave patterns using the timeframe={timeframe}")
        elliott_waves = TradeDataDiagonalLeadingGenerator.generate_valid_elliott_waves(job_payload=job_payload)
        assert elliott_waves is not None, f"failed to generate_valid_elliott_waves for timeframe={timeframe}"
        assert len(elliott_waves) > 0

        #
        is_valid_wave = False
        invalid_rule_key = None
        for wave in elliott_waves:
            #
            up_diagonal_base_rule = DiagonalLeadingRule()
            rule_validator = RuleValidator(elliott_wave=wave, job_payload=job_payload)
            rule_keys = up_diagonal_base_rule.get_rule_keys()

            assert isinstance(rule_keys, KeysView)
            assert len(rule_keys) > 0

            is_valid_wave = True
            for rule_key in rule_keys:
                # DNextsLogUtil.debug(f"will check with rule_key={rule_key}, timeframe={timeframe}")
                if not rule_validator.check_rule_by_key(up_diagonal_base_rule, rule_key):
                    invalid_rule_key = rule_key
                    is_valid_wave = False
                    break

            if is_valid_wave:
                break

        #
        assert is_valid_wave is True, f"🔺timeframe={timeframe}, failed to validate the rule with key={invalid_rule_key}"


def test_leading_rule_inherits_exact_base_numeric_contract():
    assert list(DiagonalLeadingRule().get_rule_keys()) == list(DiagonalBaseRule().get_rule_keys())


def test_intersection_beyond_pattern_enforces_fixed_four_pattern_lengths(monkeypatch):
    job_payload = JobPayload(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_type=DNextsEnumWaveType.DIAGONAL_LEADING,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_week,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=15,
        timestamp_start=DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
        timestamp_end=DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00"),
    )

    elliott_waves = TradeDataDiagonalLeadingGenerator.generate_valid_elliott_waves(job_payload=job_payload)
    assert elliott_waves

    checker = DiagonalGeometryChecker(elliott_wave=elliott_waves[0])
    pattern_start = checker.elliott_wave.subwaves[0].timestamps_arr[0]
    pattern_end = checker.elliott_wave.subwaves[4].timestamps_arr[-1]
    pattern_length = pattern_end - pattern_start
    assert pattern_length > 0

    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_intersection",
        lambda k1, b1, k2, b2: (pattern_end + 4 * pattern_length, 0.0),
    )
    assert checker.check_intersection_beyond_pattern() is True

    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_intersection",
        lambda k1, b1, k2, b2: (pattern_end + 4 * pattern_length + 1, 0.0),
    )
    assert checker.check_intersection_beyond_pattern() is False


if __name__ == "__main__":
    test_geometries()
