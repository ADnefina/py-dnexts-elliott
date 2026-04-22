from collections.abc import KeysView
from typing import Set
from dnextsutils.enums import DNextsEnumMarketTrend
from models.elliott_wave import ElliottWave
from dnextsutils.enums import DNextsEnumTimeframe, to_dnexts_enum_timeframe
from dnextsutils.enums import to_dnexts_enum_wave_category
from dnextsutils.enums import DNextsEnumWaveType, to_dnexts_enum_wave_type
from models.job_payload import JobPayload
from rules.conditions.impulse_rule import ImpulseRule
from rules.rule_validator import RuleValidator
from tests.fixtures.generators.trade_data_impulse_generator import TradeDataImpulseGenerator
from dnextsutils.utils import DNextsDatetimeUtil
from utils.plot_util import PlotUtil


def test_draw_impulse_chart():
    for market_trend in [DNextsEnumMarketTrend.UPTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.IMPULSE,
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
        elliott_waves = TradeDataImpulseGenerator.generate_valid_elliott_waves(job_payload=job_payload)
        assert elliott_waves is not None, f"failed to generate_valid_elliott_waves for timeframe={timeframe}"
        assert len(elliott_waves) > 0

        #
        elliott_wave_set: Set[ElliottWave] = set()
        for wave in elliott_waves:
            #
            up_impulse_rule = ImpulseRule()
            rule_validator = RuleValidator(elliott_wave=wave, job_payload=job_payload)

            err, valid_rules = rule_validator.check_rule(wave_rule=up_impulse_rule)
            if valid_rules:
                if wave not in elliott_wave_set:
                    elliott_wave_set.add(wave)

        assert len(elliott_wave_set) > 0
        for wave in elliott_wave_set:
            chart_title = (
                f"[{wave.wave_timestamp_start} ~ {wave.wave_timestamp_end}] "
                f"cat: { to_dnexts_enum_wave_category(wave.wave_category).value } / "
                f"type: { to_dnexts_enum_wave_type(wave.wave_type).value } / "
                f"tf: { to_dnexts_enum_timeframe(wave.timeframe).value } / "
                f"opt: {wave.wave_option}"
            )
            PlotUtil.plot_ohlc_chart(
                elliott_wave=wave,
                timeframe=timeframe,
                title=chart_title,
                draw_channels=True,
            )


def test_all_rules():
    for market_trend in [DNextsEnumMarketTrend.UPTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.IMPULSE,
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
        elliott_waves = TradeDataImpulseGenerator.generate_valid_elliott_waves(job_payload=job_payload)
        assert elliott_waves is not None, f"failed to generate_valid_elliott_waves for timeframe={timeframe}"
        assert len(elliott_waves) > 0

        #
        is_valid_wave = False
        invalid_rule_key = None
        for wave in elliott_waves:
            #
            up_impulse_rule = ImpulseRule()
            rule_validator = RuleValidator(elliott_wave=wave, job_payload=job_payload)
            rule_keys = up_impulse_rule.get_rule_keys()

            assert isinstance(rule_keys, KeysView)
            assert len(rule_keys) > 0

            is_valid_wave = True
            for rule_key in rule_keys:
                # DNextsLogUtil.debug(f"will check with rule_key={rule_key}, timeframe={timeframe}")
                if not rule_validator.check_rule_by_key(up_impulse_rule, rule_key):
                    invalid_rule_key = rule_key
                    is_valid_wave = False
                    break

            if is_valid_wave:
                break

        #
        assert is_valid_wave is True, f"🔺timeframe={timeframe}, failed to validate the rule with key={invalid_rule_key}"


if __name__ == "__main__":
    test_draw_impulse_chart()
