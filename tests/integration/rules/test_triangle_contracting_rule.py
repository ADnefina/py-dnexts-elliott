from collections.abc import KeysView
from types import SimpleNamespace

from tests.fixtures.generators.trade_data_triangle_contracting_generator import TradeDataTriangleContractingGenerator
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.geometries.triangle_geometry_base_checker_v2 import TriangleGeometryBaseCheckerV2
from rules.conditions.triangle_contracting_rule import TriangleContractingRule
from rules.rule_validator import RuleValidator
from dnextsutils.utils import DNextsDatetimeUtil


def test_wde_a_uses_25_percent_lower_bound_and_matching_message():
    rule = TriangleContractingRule()
    condition = rule.conditions["wde_a"]["function"]
    message = rule.conditions["wde_a"]["message"]

    wave_d = SimpleNamespace(gross_price_movement=100.0)
    wave_e_at_lower_bound = SimpleNamespace(gross_price_movement=25.0)
    wave_e_below_lower_bound = SimpleNamespace(gross_price_movement=24.9)
    wave_e_equal_to_wave_d = SimpleNamespace(gross_price_movement=100.0)

    assert condition(wave_d, wave_e_at_lower_bound) is True
    assert condition(wave_d, wave_e_below_lower_bound) is False
    assert condition(wave_d, wave_e_equal_to_wave_d) is False
    assert "25%" in message


#   测试几何验证
def test_geometries():

    for market_trend in [DNextsEnumMarketTrend.UPTREND, DNextsEnumMarketTrend.DOWNTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING,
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
        elliott_waves = TradeDataTriangleContractingGenerator.generate_valid_elliott_waves_by_market_trend(
            job_payload=job_payload
        )
        assert (
            elliott_waves is not None
        ), f"[test_geometries]failed to generate_valid_elliott_waves for job_payload={job_payload}"
        assert len(elliott_waves) > 0

        #
        geometry_result_v2_all_ok = False
        for wave in elliott_waves:

            # wave.timeframe = timeframe
            # wave.market_trend = DNextsEnumMarketTrend.UPTREND
            # wave.wave_type = DNextsEnumWaveType.TRIANGLE_CONTRACTING

            # chart_title = (
            #     f"cat: { to_dnexts_enum_wave_category(wave.wave_category).value } / "
            #     f"type: { to_dnexts_enum_wave_type(wave.wave_type).value } / "
            #     f"opt: {wave.wave_option} / "
            #     f"tf: { to_dnexts_enum_timeframe(wave.timeframe).value } / "
            #     f"[{wave.wave_timestamp_start} ~ {wave.wave_timestamp_end}]"
            # )
            # PlotUtil.plot_ohlc_chart(elliott_wave=wave, timeframe=timeframe, title=chart_title, draw_channels=True)

            #
            #   几何形状检查
            #
            # geometry_checker = TriangleGeometryBaseCheckerV2(elliott_wave=wave)
            # result = geometry_checker.validate()
            # if result["result"]:
            #     pass

            geometry_checker_v2 = TriangleGeometryBaseCheckerV2(elliott_wave=wave)
            geometry_result_v2 = geometry_checker_v2.validate()
            if geometry_result_v2["result"]:
                geometry_result_v2_all_ok = True
                break

            # if geometry_result_v2["result"]:
            #     chart_title = (
            #         f"[{wave.wave_timestamp_start} ~ {wave.wave_timestamp_end}] "
            #         f"cat: { to_dnexts_enum_wave_category(wave.wave_category).value } / "
            #         f"type: { to_dnexts_enum_wave_type(wave.wave_type).value } / "
            #         f"tf: { to_dnexts_enum_timeframe(wave.timeframe).value } / "
            #         f"opt: {wave.wave_option}"
            #     )
            #     PlotUtil.plot_ohlc_chart(elliott_wave=wave, timeframe=timeframe, title=chart_title, draw_channels=True)

            # assert (
            #     geometry_result_v2["is_valid_channel"] is True
            # ), f"[test_geometries]validation failed in is_valid_channel for timeframe={timeframe}"

            # assert (
            #     geometry_result_v2["is_all_waves_bcd_within_channel_tolerance"] is True
            # ), f"[test_geometries]validation failed in is_all_waves_bcd_within_channel_tolerance for timeframe={timeframe}"

            # assert (
            #     geometry_result_v2["is_wave_e_within_bd_channel_tolerance"] is True
            # ), f"[test_geometries]validation failed in is_wave_e_within_bd_channel_tolerance for timeframe={timeframe}"

            # # assert (
            # #     geometry_result["et_is_wave_a_within_ac_channel_tolerance"] is True
            # # ), f"[test_geometries]validation failed in et_is_wave_a_within_ac_channel_tolerance for timeframe={timeframe}"

            # assert (
            #     geometry_result_v2["is_valid_ct_et_intersections"] is True
            # ), f"[test_geometries]validation failed in is_valid_ct_et_intersections for timeframe={timeframe}"

            # assert (
            #     geometry_result_v2["is_channel_intersection_within_future_limit"] is True
            # ), f"[test_geometries]validation failed in is_channel_intersection_within_future_limit for timeframe={timeframe}"

        #
        assert geometry_result_v2_all_ok


def test_all_rules():

    for market_trend in [DNextsEnumMarketTrend.UPTREND, DNextsEnumMarketTrend.DOWNTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING,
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
        elliott_waves = TradeDataTriangleContractingGenerator.generate_valid_elliott_waves_by_market_trend(
            job_payload=job_payload
        )
        assert (
            elliott_waves is not None
        ), f"[test_geometries]failed to generate_valid_elliott_waves for job_payload={job_payload}"
        assert len(elliott_waves) > 0

        #
        is_valid_wave = False
        invalid_rule_key = None
        for wave in elliott_waves:
            #
            up_triangle_contracting_rule = TriangleContractingRule()
            rule_validator = RuleValidator(elliott_wave=wave, job_payload=job_payload)
            rule_keys = up_triangle_contracting_rule.get_rule_keys()

            assert isinstance(rule_keys, KeysView)
            assert len(rule_keys) > 0

            is_valid_wave = True
            for rule_key in rule_keys:
                # DNextsLogUtil.debug(f"will check with rule_key={rule_key}, timeframe={timeframe}")
                if not rule_validator.check_rule_by_key(up_triangle_contracting_rule, rule_key):
                    invalid_rule_key = rule_key
                    is_valid_wave = False
                    break

            if is_valid_wave:
                break

        #
        assert is_valid_wave is True, f"🔺 failed to validate the rule with key={invalid_rule_key}"


def test_bcd_channel_tolerance_uses_wave_c_range_on_real_contracting_triangle(monkeypatch):
    job_payload = JobPayload(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_week,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=15,
        timestamp_start=DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
        timestamp_end=DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00"),
    )

    elliott_waves = TradeDataTriangleContractingGenerator.generate_valid_elliott_waves_by_market_trend(
        job_payload=job_payload
    )
    assert elliott_waves

    checker = TriangleGeometryBaseCheckerV2(elliott_wave=elliott_waves[0])
    point_a, point_c, point_b, point_d = checker._TriangleGeometryBaseCheckerV2__get_ac_bd_points()
    target = checker.candles["B"][0]
    c_range = abs(checker.highs["C"][0] - checker.lows["C"][0])
    c_tolerance = 0.1 * c_range
    assert c_tolerance > 0

    def fake_get_y_by_2points(p1, p2, ts_x):
        if ts_x == target.timestamp and (p1, p2) == (point_a, point_c):
            return target.high - (c_tolerance - 1)
        if ts_x == target.timestamp and (p1, p2) == (point_b, point_d):
            return target.high - (c_tolerance - 1) - 20.0

        if (p1, p2) == (point_a, point_c):
            return target.high + 1000.0
        return target.low - 1000.0

    monkeypatch.setattr(
        "rules.geometries.triangle_geometry_base_checker_v2.GeometryUtil.get_y_by_2points",
        fake_get_y_by_2points,
    )

    # Target candle exceeds the upper channel by less than 10% of Wave C's range.
    # The old implementation would have used the local channel height (20 -> tolerance 2)
    # and rejected this same candle.
    assert checker.is_waves_bcd_within_channel_tolerance()["B"] is True

    def fake_get_y_by_2points_reject(p1, p2, ts_x):
        if ts_x == target.timestamp and (p1, p2) == (point_a, point_c):
            return target.high - (c_tolerance + 1)
        if ts_x == target.timestamp and (p1, p2) == (point_b, point_d):
            return target.high - (c_tolerance + 1) - 20.0

        if (p1, p2) == (point_a, point_c):
            return target.high + 1000.0
        return target.low - 1000.0

    monkeypatch.setattr(
        "rules.geometries.triangle_geometry_base_checker_v2.GeometryUtil.get_y_by_2points",
        fake_get_y_by_2points_reject,
    )

    assert checker.is_waves_bcd_within_channel_tolerance()["B"] is False


def test_parallel_triangle_channel_lines_fail_intersection_rules_on_real_wave(monkeypatch):
    job_payload = JobPayload(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_week,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=15,
        timestamp_start=DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
        timestamp_end=DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00"),
    )

    elliott_waves = TradeDataTriangleContractingGenerator.generate_valid_elliott_waves_by_market_trend(
        job_payload=job_payload
    )
    assert elliott_waves

    checker = TriangleGeometryBaseCheckerV2(elliott_wave=elliott_waves[0])
    wave_start = checker.candles["A"][0].timestamp
    wave_end = checker.candles["E"][-1].timestamp

    parallel_points = (
        (wave_start, 100.0),
        (wave_start + 10, 90.0),
        (wave_start + 5, 80.0),
        (wave_start + 15, 70.0),
    )

    monkeypatch.setattr(
        checker,
        "_TriangleGeometryBaseCheckerV2__get_ac_bd_points",
        lambda: parallel_points,
    )

    assert checker.is_valid_ct_et_intersections() is False
    assert checker.is_channel_intersection_within_future_limit() is False


if __name__ == "__main__":
    test_geometries()
