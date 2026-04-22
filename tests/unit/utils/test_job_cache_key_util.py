import numpy as np
from dnextsutils.enums import DNextsEnumTimeframe

from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from utils import job_cache_key_util
from utils.job_cache_key_util import JobCacheKeyUtil


def _patch_config(monkeypatch, *, rule_version="v1"):
    monkeypatch.setattr(job_cache_key_util.DNextsYmlConfigUtil, "load_bool", lambda key, default=False: default)
    monkeypatch.setattr(job_cache_key_util.DNextsYmlConfigUtil, "load_int", lambda key, default=0: default)
    monkeypatch.setattr(
        job_cache_key_util.DNextsYmlConfigUtil,
        "load_string",
        lambda key, default="": rule_version if key == "scan.config.rule_version" else default,
    )


def _payload(**overrides):
    values = {
        "pair": " BTC/USDT ",
        "exchange": " BINANCE ",
        "market_trend": DNextsEnumMarketTrend.UPTREND,
        "wave_type": DNextsEnumWaveType.IMPULSE,
        "timeframe": DNextsEnumTimeframe.one_day,
        "timeframe_stop": DNextsEnumTimeframe.one_hour,
        "skip": 15,
        "timestamp_start": 1690000000000,
        "timestamp_end": 1690100000000,
        "child_label": DNextsEnumSubwaveLabel.WAVEA,
        "pivot_timestamp_dict": {DNextsEnumTimeframe.one_hour: [np.int64(1690000000000), np.int64(1690003600000)]},
    }
    values.update(overrides)
    return JobPayload(**values)


def test_job_cache_key_is_stable_for_enum_and_json_style_equivalent_values(monkeypatch):
    _patch_config(monkeypatch)

    enum_payload = _payload()
    json_style_payload = _payload(
        pair="btc/usdt",
        exchange="binance",
        child_label="A",
        pivot_timestamp_dict={"1h": [1690000000000, 1690003600000]},
    )

    assert JobCacheKeyUtil.build(enum_payload) == JobCacheKeyUtil.build(json_style_payload)


def test_job_cache_key_changes_when_safe_algorithm_version_changes(monkeypatch):
    _patch_config(monkeypatch, rule_version="v1")
    key_v1 = JobCacheKeyUtil.build(_payload())

    _patch_config(monkeypatch, rule_version="v2")
    key_v2 = JobCacheKeyUtil.build(_payload())

    assert key_v1 != key_v2


def test_job_cache_key_changes_for_business_inputs(monkeypatch):
    _patch_config(monkeypatch)

    base_key = JobCacheKeyUtil.build(_payload())
    assert JobCacheKeyUtil.build(_payload(timestamp_end=1690200000000)) != base_key
    assert JobCacheKeyUtil.build(_payload(wave_type=DNextsEnumWaveType.ZIGZAG)) != base_key
    assert JobCacheKeyUtil.build(_payload(skip=16)) != base_key


def test_job_cache_key_tracks_compute_window_but_normalizes_empty_fixed_max(monkeypatch):
    _patch_config(monkeypatch)

    fixed_zero_key = JobCacheKeyUtil.build(
        _payload(
            compute_window_level="fixed",
            compute_window_min=15,
            compute_window_max=0,
        )
    )
    fixed_none_key = JobCacheKeyUtil.build(
        _payload(
            compute_window_level="fixed",
            compute_window_min=15,
            compute_window_max=None,
        )
    )
    normal_key = JobCacheKeyUtil.build(
        _payload(
            compute_window_level="normal",
            compute_window_min=15,
            compute_window_max=256,
        )
    )

    assert fixed_zero_key == fixed_none_key
    assert normal_key != fixed_zero_key


def test_job_cache_key_ignores_structured_log_context(monkeypatch):
    _patch_config(monkeypatch)

    base_key = JobCacheKeyUtil.build(_payload())
    log_context_key = JobCacheKeyUtil.build(
        _payload(
            log_run_id="run-1",
            log_scan_id="scan-1",
            log_attempt_id="attempt-1",
        )
    )

    assert log_context_key == base_key
