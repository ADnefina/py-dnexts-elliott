import numpy as np
import pandas as pd
import pytest
from dnextsutils.enums import DNextsEnumTimeframe

from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from waves.analyzers.wave_analyzer_motive import WaveAnalyzerMotive
from waves.mono_wave_down import MonoWaveDown
from waves.mono_wave_up import MonoWaveUp


def _motive_df():
    timestamps = np.array([1690000000000 + i * 60000 for i in range(11)], dtype=np.int64)
    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "open": np.array([95, 105, 115, 112, 108, 120, 132, 130, 126, 140, 146], dtype=float),
            "high": np.array([100, 112, 120, 115, 112, 128, 135, 132, 130, 145, 150], dtype=float),
            "low": np.array([90, 100, 110, 108, 105, 118, 128, 126, 125, 138, 140], dtype=float),
            "close": np.array([98, 110, 118, 110, 106, 126, 133, 128, 127, 143, 148], dtype=float),
        }
    )


def _payload(pivot_timestamps=None):
    return JobPayload(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_category=DNextsEnumWaveCategory.MOTIVE,
        wave_type=DNextsEnumWaveType.IMPULSE,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_day,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=1,
        timestamp_start=1690000000000,
        timestamp_end=1690000600000,
        pivot_timestamp_dict={DNextsEnumTimeframe.one_day: pivot_timestamps} if pivot_timestamps else None,
    )


def test_find_up_motive_wave_with_pivot_timestamps_builds_five_subwaves():
    df = _motive_df()
    pivot_timestamps = [int(df.iloc[i]["timestamp"]) for i in [2, 4, 6, 8, 10]]
    analyzer = WaveAnalyzerMotive(job_payload=_payload(pivot_timestamps=pivot_timestamps), df=df)

    wave = analyzer.find_up_motive_wave(wave_option_values=[0, 0, 0, 0, 0])

    assert wave is not None
    assert wave.market_trend == DNextsEnumMarketTrend.UPTREND
    assert wave.wave_category == DNextsEnumWaveCategory.MOTIVE
    assert wave.wave_type == DNextsEnumWaveType.IMPULSE
    assert [subwave.idx_start for subwave in wave.subwaves] == [0, 2, 4, 6, 8]
    assert [subwave.idx_end for subwave in wave.subwaves] == [2, 4, 6, 8, 10]
    assert [type(subwave) for subwave in wave.subwaves] == [
        MonoWaveUp,
        MonoWaveDown,
        MonoWaveUp,
        MonoWaveDown,
        MonoWaveUp,
    ]


def test_find_up_motive_wave_rejects_invalid_wave_option_values():
    analyzer = WaveAnalyzerMotive(job_payload=_payload(), df=_motive_df())

    with pytest.raises(ValueError, match="invalid wave_option_values"):
        analyzer.find_up_motive_wave(wave_option_values=[0, 0, 0])


def test_find_motive_wave_returns_none_when_start_index_is_not_usable():
    df = _motive_df()
    analyzer = WaveAnalyzerMotive(job_payload=_payload(), df=df.iloc[-1:].copy())

    assert analyzer.find_motive_wave(wave_option_values=[0, 0, 0, 0, 0]) is None
