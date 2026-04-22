from collections.abc import KeysView
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveType
from tests.fixtures.generators.trade_data_flat_generator import TradeDataFlatGenerator
from dnextsutils.enums import DNextsEnumTimeframe
from models.job_payload import JobPayload
from rules.conditions.flat_rule import FlatRule
from rules.rule_validator import RuleValidator
from dnextsutils.utils import DNextsDatetimeUtil


def test_all_rules():

    job_payload = JobPayload(
        market_trend=DNextsEnumMarketTrend.DOWNTREND,
        wave_type=DNextsEnumWaveType.FLAT,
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
    elliott_waves = TradeDataFlatGenerator.generate_downtrend_elliott_waves(job_payload=job_payload)
    assert elliott_waves is not None, f"failed to generate_valid_elliott_waves for timeframe={job_payload.timeframe}"
    assert len(elliott_waves) > 0

    #
    is_valid_wave = False
    invalid_rule_key = None
    for wave in elliott_waves:
        #
        up_flat_rule = FlatRule()
        rule_validator = RuleValidator(elliott_wave=wave, job_payload=job_payload)
        rule_keys = up_flat_rule.get_rule_keys()

        assert isinstance(rule_keys, KeysView)
        assert len(rule_keys) > 0

        is_valid_wave = True
        for rule_key in rule_keys:
            # DNextsLogUtil.debug(f"will check with rule_key={rule_key}, timeframe={timeframe}")
            if not rule_validator.check_rule_by_key(up_flat_rule, rule_key):
                invalid_rule_key = rule_key
                is_valid_wave = False
                break

        if is_valid_wave:
            break

    #
    assert (
        is_valid_wave is True
    ), f"🔺timeframe={job_payload.timeframe}, failed to validate the rule with key={invalid_rule_key}"


#   TODO
def test_is_valid_retracement():
    pass


if __name__ == "__main__":
    test_all_rules()
