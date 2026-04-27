from collections.abc import KeysView
from typing import Set

import pandas as pd
import ray
from dnextsutils.enums import DNextsEnumMarketTrend
from models.elliott_wave import ElliottWave
from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.geometries.diagonal_geometry_checker import DiagonalGeometryChecker
from rules.conditions.diagonal_base_rule import DiagonalBaseRule
from rules.conditions.diagonal_ending_rule import DiagonalEndingRule
from rules.rule_validator import RuleValidator
from tests.fixtures.generators.trade_data_diagonal_ending_generator import TradeDataDiagonalEndingGenerator
from dnextsutils.utils import DNextsDatetimeUtil


ray.init(local_mode=True)


def test_generator():
    df: pd.DataFrame = TradeDataDiagonalEndingGenerator.generate_valid_wave_df()
    waves = [df[df.wave_id == i] for i in range(1, 6)]

    def wave_length(wave):
        return abs(wave["high"].max() - wave["low"].min())

    def gross_price_movement(wave):
        h1, h2 = wave.iloc[0]["high"], wave.iloc[-1]["high"]
        l1, l2 = wave.iloc[0]["low"], wave.iloc[-1]["low"]
        return abs(max(h1, h2) - min(l1, l2))

    wave1_len = wave_length(waves[0])
    wave3_len = wave_length(waves[2])
    wave5_len = wave_length(waves[4])

    wave4_gross = gross_price_movement(waves[3])
    wave5_gross = gross_price_movement(waves[4])

    print(f"Wave 3 Length: {wave3_len:.2f}")
    print(f"Wave 1 Length: {wave1_len:.2f}")
    print(f"Wave 5 Length: {wave5_len:.2f}")
    print("✅ Rule 1 (Wave 3 longer than 1 or 5):", wave3_len > wave1_len or wave3_len > wave5_len)
    result = bool(wave3_len > wave1_len or wave3_len > wave5_len)
    assert result is True, "Wave 3 is shorter than both Wave 1 and Wave 5"

    print(f"Wave 4 Gross: {wave4_gross:.2f}")
    print(f"Wave 5 Gross: {wave5_gross:.2f}")
    print("✅ Rule 2 (Wave 5 ≥ 80% of Wave 4):", wave5_gross >= 0.8 * wave4_gross)
    result = bool(wave5_gross >= 0.8 * wave4_gross)
    assert result is True, "The gross price movement of Wave 5 did not reach 80% of Wave 4"


def test_geometries():

    for market_trend in [DNextsEnumMarketTrend.UPTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.DIAGONAL_ENDING,
            pair="BTC/USDT",
            exchange="binance",
            timeframe=DNextsEnumTimeframe.one_week,
            timeframe_stop=DNextsEnumTimeframe.one_hour,
            skip=15,
            timestamp_start=DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
            timestamp_end=DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00"),
        )

        elliott_waves = TradeDataDiagonalEndingGenerator.generate_valid_elliott_waves_with_cache(job_payload=job_payload)
        _timeframe = DNextsEnumTimeframe.one_day

        verified_wave_set: Set[ElliottWave] = set()
        wave: ElliottWave
        for wave in elliott_waves:

            #
            #   几何检查
            #
            geometry_checker = DiagonalGeometryChecker(elliott_wave=wave)

            #   检测所有规则
            check_all_rules = geometry_checker.check_all_rules()
            if check_all_rules:
                if wave not in verified_wave_set:
                    verified_wave_set.add(wave)

        #
        assert len(verified_wave_set) > 0

        # for wave in verified_wave_set:
        #     chart_title = (
        #         f"[{wave.wave_timestamp_start} ~ {wave.wave_timestamp_end}] "
        #         f"cat: { to_dnexts_enum_wave_category(wave.wave_category).value } / "
        #         f"type: { to_dnexts_enum_wave_type(wave.wave_type).value } / "
        #         f"tf: { to_dnexts_enum_timeframe(wave.timeframe).value } / "
        #         f"opt: {wave.wave_option}"
        #     )
        #     PlotUtil.plot_ohlc_chart(
        #         elliott_wave=wave,
        #         timeframe=timeframe,
        #         title=chart_title,
        #         draw_channels=True,
        #     )
        #     #   打印一个就好了，太慢了
        #     # break


def test_all_rules():

    for market_trend in [DNextsEnumMarketTrend.UPTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.DIAGONAL_ENDING,
            pair="BTC/USDT",
            exchange="binance",
            timeframe=DNextsEnumTimeframe.one_week,
            timeframe_stop=DNextsEnumTimeframe.one_hour,
            skip=15,
            timestamp_start=DNextsDatetimeUtil.iso_to_timestamp("2022-11-07 00:00:00"),
            timestamp_end=DNextsDatetimeUtil.iso_to_timestamp("2025-09-01 00:00:00"),
        )

        elliott_waves = TradeDataDiagonalEndingGenerator.generate_valid_elliott_waves_with_cache(job_payload=job_payload)
        timeframe = DNextsEnumTimeframe.one_day

        assert elliott_waves is not None, f"[test_all_rules]failed to generate_valid_elliott_waves for timeframe={timeframe}"
        assert len(elliott_waves) > 0

        #
        is_valid_wave = False
        invalid_rule_key = None
        for wave in elliott_waves:
            #
            up_diagonal_base_rule = DiagonalEndingRule()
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


def test_ending_rule_inherits_exact_base_numeric_contract():
    assert list(DiagonalEndingRule().get_rule_keys()) == list(DiagonalBaseRule().get_rule_keys())


if __name__ == "__main__":
    test_geometries()
