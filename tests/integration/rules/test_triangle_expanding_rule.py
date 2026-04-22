from collections.abc import KeysView
from tests.fixtures.generators.trade_data_triangle_expanding_generator import TradeDataTriangleExpandingGenerator
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.geometries.triangle_geometry_base_checker_v2 import TriangleGeometryBaseCheckerV2
from rules.conditions.triangle_expanding_rule import TriangleExpandingRule
from rules.rule_validator import RuleValidator
from dnextsutils.utils import DNextsDatetimeUtil


def test_generator():
    #
    df = TradeDataTriangleExpandingGenerator.generate_downtrend_wave()

    total_len = len(df)
    assert total_len >= 5, "数据太少，无法判断 5 浪"

    # 平均划分为 5 段（尽可能均匀）
    segment_size = total_len // 5
    splits = []
    for i in range(5):
        start = i * segment_size
        end = (i + 1) * segment_size if i < 4 else total_len  # 最后一段包含剩余所有数据
        splits.append(df.iloc[start:end])

    if len(splits) != 5 or any(len(s) < 1 for s in splits):
        assert False, "分段失败"

    def movement(wave):
        _high = max(wave.iloc[0]["high"], wave.iloc[-1]["high"])
        _low = min(wave.iloc[0]["low"], wave.iloc[-1]["low"])
        return _high - _low

    values = [movement(w) for w in splits]
    print("Gross Movements A–E:", values)

    ab_min = min(values[0], values[1])
    cde_min = min(values[2], values[3], values[4])
    result = bool(ab_min < cde_min)
    assert result is True


def test_validate_expanding_triangle_wave():

    #
    df = TradeDataTriangleExpandingGenerator.generate_downtrend_wave()
    total_len = len(df)
    assert total_len >= 22, "数据太少，无法判断 5 浪"

    # 假设每个浪长度固定（与生成器保持一致）
    length = len(df)
    segment_len = length // 5

    segments = [df.iloc[i * segment_len : (i + 1) * segment_len] for i in range(5)]

    def calc_gpm(segment):
        high_max = segment["high"].max()
        low_min = segment["low"].min()
        return high_max - low_min

    _gpA = calc_gpm(segments[0])
    gpB = calc_gpm(segments[1])
    gpC = calc_gpm(segments[2])
    gpD = calc_gpm(segments[3])
    gpE = calc_gpm(segments[4])

    rule1 = gpC < gpD and gpC >= 0.5 * gpD
    rule2 = gpB < gpC and gpB >= 0.5 * gpC
    rule3 = gpE < 1.5 * gpD and gpE > 0.5 * gpC

    result = bool(rule1 and rule2 and rule3)
    assert result is True


#   测试几何验证
def test_geometries():

    for market_trend in [DNextsEnumMarketTrend.UPTREND, DNextsEnumMarketTrend.DOWNTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.TRIANGLE_EXPANDING,
            pair="BTC/USDT",
            exchange="binance",
            timeframe=DNextsEnumTimeframe.one_week,
            timeframe_stop=DNextsEnumTimeframe.one_hour,
            skip=15,
            timestamp_start=DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
            timestamp_end=DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00"),
        )

        #
        # DNextsLogUtil.debug(f"will generate valid elliott wave patterns using the timeframe={timeframe}")
        elliott_waves = TradeDataTriangleExpandingGenerator.generate_valid_elliott_waves_by_market_trend(
            job_payload=job_payload
        )
        assert elliott_waves is not None, "[test_geometries]failed to generate_valid_elliott_waves"
        assert len(elliott_waves) > 0

        #
        geometry_result_v2_all_ok = False
        for wave in elliott_waves:
            #
            #   几何形状检查
            #
            geometry_checker_v2 = TriangleGeometryBaseCheckerV2(elliott_wave=wave)
            geometry_result_v2 = geometry_checker_v2.validate()
            if geometry_result_v2["result"]:
                geometry_result_v2_all_ok = True
                break
            # if True or geometry_result_v2["result"]:
            #     chart_title = (
            #         f"[{wave.wave_timestamp_start} ~ {wave.wave_timestamp_end}] "
            #         f"cat: { to_dnexts_enum_wave_category(wave.wave_category).value } / "
            #         f"type: { to_dnexts_enum_wave_type(wave.wave_type).value } / "
            #         f"tf: { to_dnexts_enum_timeframe(wave.timeframe).value } / "
            #         f"opt: {wave.wave_option}"
            #     )
            #     PlotUtil.plot_ohlc_chart(elliott_wave=wave, timeframe=timeframe, title=chart_title, draw_channels=True)
            #     break

            # assert (
            #     geometry_result["is_valid_channel"] is True
            # ), f"[test_geometries]validation failed in is_valid_channel for timeframe={timeframe}"

            # assert (
            #     geometry_result["is_all_waves_bcd_within_channel_tolerance"] is True
            # ), f"[test_geometries]validation failed in is_all_waves_bcd_within_channel_tolerance for timeframe={timeframe}"

            # assert (
            #     geometry_result["is_wave_e_within_bd_channel_tolerance"] is True
            # ), f"[test_geometries]validation failed in is_wave_e_within_bd_channel_tolerance for timeframe={timeframe}"

            # assert (
            #     geometry_result["et_is_wave_a_within_ac_channel_tolerance"] is True
            # ), f"[test_geometries]validation failed in et_is_wave_a_within_ac_channel_tolerance for timeframe={timeframe}"

            # assert (
            #     geometry_result["is_valid_ct_et_intersections"] is True
            # ), f"[test_geometries]validation failed in is_valid_ct_et_intersections for timeframe={timeframe}"

            # assert (
            #     geometry_result["is_channel_intersection_within_future_limit"] is True
            # ), f"[test_geometries]validation failed in is_channel_intersection_within_future_limit for timeframe={timeframe}"
    #
    assert geometry_result_v2_all_ok


def test_all_rules():
    for market_trend in [DNextsEnumMarketTrend.UPTREND, DNextsEnumMarketTrend.DOWNTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.TRIANGLE_EXPANDING,
            pair="BTC/USDT",
            exchange="binance",
            timeframe=DNextsEnumTimeframe.one_week,
            timeframe_stop=DNextsEnumTimeframe.one_hour,
            skip=15,
            timestamp_start=DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
            timestamp_end=DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00"),
        )

        #
        # DNextsLogUtil.debug(f"will generate valid elliott wave patterns using the timeframe={timeframe}")
        elliott_waves = TradeDataTriangleExpandingGenerator.generate_valid_elliott_waves_by_market_trend(
            job_payload=job_payload
        )
        assert elliott_waves is not None, "[test_geometries]failed to generate_valid_elliott_waves"
        assert len(elliott_waves) > 0

        #
        is_valid_wave = False
        invalid_rule_key = None
        for wave in elliott_waves:
            #
            up_triangle_expanding_rule = TriangleExpandingRule()
            rule_validator = RuleValidator(elliott_wave=wave, job_payload=job_payload)
            rule_keys = up_triangle_expanding_rule.get_rule_keys()

            assert isinstance(rule_keys, KeysView)
            assert len(rule_keys) > 0

            is_valid_wave = True
            for rule_key in rule_keys:
                # DNextsLogUtil.debug(f"will check with rule_key={rule_key}, timeframe={timeframe}")
                if not rule_validator.check_rule_by_key(up_triangle_expanding_rule, rule_key):
                    invalid_rule_key = rule_key
                    is_valid_wave = False
                    break

            if is_valid_wave:
                break

        #
        assert (
            is_valid_wave is True
        ), f"🔺 failed to validate the rule with key={ invalid_rule_key }, job_payload={ job_payload }"


if __name__ == "__main__":
    test_geometries()
