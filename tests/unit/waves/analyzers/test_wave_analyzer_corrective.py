import numpy as np
import pandas as pd
import pytest
from dnextsutils.enums import DNextsEnumTimeframe

from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from waves.analyzers.wave_analyzer_corrective3 import WaveAnalyzerCorrective3
from waves.analyzers.wave_analyzer_corrective5 import WaveAnalyzerCorrective5
from waves.mono_wave_down import MonoWaveDown
from waves.mono_wave_up import MonoWaveUp


def _df():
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


def _payload(wave_type, pivot_timestamps):
    return JobPayload(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_category=DNextsEnumWaveCategory.CORRECTIVE,
        wave_type=wave_type,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_day,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=1,
        timestamp_start=1690000000000,
        timestamp_end=1690000600000,
        pivot_timestamp_dict={DNextsEnumTimeframe.one_day: pivot_timestamps},
    )


def _downtrend_df():
    timestamps = np.array([1690000000000 + i * 60000 for i in range(11)], dtype=np.int64)
    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "open": np.array([146, 140, 128, 130, 132, 124, 116, 118, 119, 110, 104], dtype=float),
            "high": np.array([150, 145, 130, 132, 135, 126, 118, 119, 120, 112, 110], dtype=float),
            "low": np.array([140, 135, 125, 126, 128, 118, 110, 114, 115, 104, 100], dtype=float),
            "close": np.array([142, 137, 126, 131, 134, 120, 112, 117, 116, 106, 102], dtype=float),
        }
    )


def _downtrend_payload(wave_type, pivot_timestamps):
    payload = _payload(wave_type, pivot_timestamps)
    payload.market_trend = DNextsEnumMarketTrend.DOWNTREND
    return payload


def test_corrective3_uptrend_pivot_path_builds_three_subwaves():
    df = _df()
    pivot_timestamps = [int(df.iloc[i]["timestamp"]) for i in [2, 4, 6]]
    analyzer = WaveAnalyzerCorrective3(job_payload=_payload(DNextsEnumWaveType.ZIGZAG, pivot_timestamps), df=df)

    wave = analyzer.find_corrective3_wave(wave_option_values=[0, 0, 0], wxy_wave=True)

    assert wave is not None
    assert wave.wave_category == DNextsEnumWaveCategory.CORRECTIVE
    assert wave.wave_type == DNextsEnumWaveType.ZIGZAG
    assert [subwave.idx_start for subwave in wave.subwaves] == [0, 2, 4]
    assert [subwave.idx_end for subwave in wave.subwaves] == [2, 4, 6]
    assert [type(subwave) for subwave in wave.subwaves] == [MonoWaveUp, MonoWaveDown, MonoWaveUp]


def test_corrective3_downtrend_pivot_path_builds_three_subwaves():
    df = _downtrend_df()
    pivot_timestamps = [int(df.iloc[i]["timestamp"]) for i in [2, 4, 6]]
    analyzer = WaveAnalyzerCorrective3(job_payload=_downtrend_payload(DNextsEnumWaveType.ZIGZAG, pivot_timestamps), df=df)

    wave = analyzer.find_corrective3_wave(wave_option_values=[0, 0, 0], wxy_wave=False)

    assert wave is not None
    assert wave.market_trend == DNextsEnumMarketTrend.DOWNTREND
    assert [subwave.idx_start for subwave in wave.subwaves] == [0, 2, 4]
    assert [subwave.idx_end for subwave in wave.subwaves] == [2, 4, 6]
    assert [type(subwave) for subwave in wave.subwaves] == [MonoWaveDown, MonoWaveUp, MonoWaveDown]


def test_corrective5_uptrend_pivot_path_builds_five_subwaves():
    df = _df()
    pivot_timestamps = [int(df.iloc[i]["timestamp"]) for i in [2, 4, 6, 8, 10]]
    analyzer = WaveAnalyzerCorrective5(job_payload=_payload(DNextsEnumWaveType.ZIGZAG_TRIPLE, pivot_timestamps), df=df)

    wave = analyzer.find_corrective5_wave(wave_option_values=[0, 0, 0, 0, 0], wxyxxz_wave=True)

    assert wave is not None
    assert wave.wave_category == DNextsEnumWaveCategory.CORRECTIVE
    assert wave.wave_type == DNextsEnumWaveType.ZIGZAG_TRIPLE
    assert [subwave.idx_start for subwave in wave.subwaves] == [0, 2, 4, 6, 8]
    assert [subwave.idx_end for subwave in wave.subwaves] == [2, 4, 6, 8, 10]
    assert [type(subwave) for subwave in wave.subwaves] == [
        MonoWaveUp,
        MonoWaveDown,
        MonoWaveUp,
        MonoWaveDown,
        MonoWaveUp,
    ]


def test_corrective5_downtrend_pivot_path_builds_five_subwaves():
    df = _downtrend_df()
    pivot_timestamps = [int(df.iloc[i]["timestamp"]) for i in [2, 4, 6, 8, 10]]
    analyzer = WaveAnalyzerCorrective5(job_payload=_downtrend_payload(DNextsEnumWaveType.ZIGZAG_TRIPLE, pivot_timestamps), df=df)

    wave = analyzer.find_corrective5_wave(wave_option_values=[0, 0, 0, 0, 0], wxyxxz_wave=False)

    assert wave is not None
    assert wave.market_trend == DNextsEnumMarketTrend.DOWNTREND
    assert [subwave.idx_start for subwave in wave.subwaves] == [0, 2, 4, 6, 8]
    assert [subwave.idx_end for subwave in wave.subwaves] == [2, 4, 6, 8, 10]
    assert [type(subwave) for subwave in wave.subwaves] == [
        MonoWaveDown,
        MonoWaveUp,
        MonoWaveDown,
        MonoWaveUp,
        MonoWaveDown,
    ]


def test_corrective_analyzers_reject_invalid_wave_options():
    df = _df()
    timestamps = [int(df.iloc[i]["timestamp"]) for i in [2, 4, 6, 8, 10]]

    corrective3 = WaveAnalyzerCorrective3(job_payload=_payload(DNextsEnumWaveType.ZIGZAG, timestamps[:3]), df=df)
    corrective5 = WaveAnalyzerCorrective5(job_payload=_payload(DNextsEnumWaveType.ZIGZAG_TRIPLE, timestamps), df=df)

    with pytest.raises(ValueError, match="invalid wave_option_values"):
        corrective3.find_corrective3_wave(wave_option_values=[0, 0])

    with pytest.raises(ValueError, match="invalid wave_option_values"):
        corrective5.find_corrective5_wave(wave_option_values=[0, 0, 0])
