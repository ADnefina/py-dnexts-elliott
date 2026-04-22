from collections.abc import KeysView
from types import SimpleNamespace

from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveType
from tests.fixtures.generators.trade_data_sideways_double_generator import TradeDataSidewaysDoubleGenerator
from dnextsutils.enums import DNextsEnumTimeframe
from models.job_payload import JobPayload
from rules.conditions.sideways_double_rule import SidewaysDoubleRule
from rules.rule_validator import RuleValidator
from dnextsutils.utils import DNextsDatetimeUtil


def test_wwxy_b_uses_larger_duration_between_wave_w_and_wave_x():
    condition = SidewaysDoubleRule().conditions["wwxy_b"]["function"]

    wave_w = SimpleNamespace(gross_price_movement=10.0, duration=1)
    wave_x = SimpleNamespace(gross_price_movement=10.0, duration=10)
    wave_y_at_limit = SimpleNamespace(gross_price_movement=50.0, duration=50)
    wave_y_over_limit = SimpleNamespace(gross_price_movement=50.0, duration=51)

    assert condition(wave_w, wave_x, wave_y_at_limit) is True
    assert condition(wave_w, wave_x, wave_y_over_limit) is False


def test_all_rules():
    for market_trend in [DNextsEnumMarketTrend.DOWNTREND]:
        #
        job_payload = JobPayload(
            market_trend=market_trend,
            wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE,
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
        elliott_waves = TradeDataSidewaysDoubleGenerator.generate_valid_elliott_waves(job_payload=job_payload)
        assert elliott_waves is not None, f"failed to generate_valid_elliott_waves for timeframe={timeframe}"
        assert len(elliott_waves) > 0

        #
        is_valid_wave = False
        invalid_rule_key = None
        for wave in elliott_waves:
            #
            up_zigzag_double_rule = SidewaysDoubleRule()
            rule_validator = RuleValidator(elliott_wave=wave, job_payload=job_payload)
            rule_keys = up_zigzag_double_rule.get_rule_keys()

            assert isinstance(rule_keys, KeysView)
            assert len(rule_keys) > 0

            is_valid_wave = True
            for rule_key in rule_keys:
                # DNextsLogUtil.debug(f"will check with rule_key={rule_key}, timeframe={timeframe}")
                if not rule_validator.check_rule_by_key(up_zigzag_double_rule, rule_key):
                    invalid_rule_key = rule_key
                    is_valid_wave = False
                    break

            if is_valid_wave:
                break

        #
        assert is_valid_wave is True, f"🔺timeframe={timeframe}, failed to validate the rule with key={invalid_rule_key}"


if __name__ == "__main__":
    test_all_rules()
