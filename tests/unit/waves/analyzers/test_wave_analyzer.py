import numpy as np
import pandas as pd
import pytest
from dnextsutils.enums import DNextsEnumTimeframe

from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from waves.analyzers.wave_analyzer import WaveAnalyzer


def _df():
    return pd.DataFrame(
        {
            "timestamp": np.array([1690000000000 + i * 60000 for i in range(6)], dtype=np.int64),
            "open": np.array([10, 11, 12, 11, 10, 13], dtype=float),
            "high": np.array([10.5, 11.5, 12.5, 11.5, 10.5, 13.5], dtype=float),
            "low": np.array([9.5, 10.5, 11.5, 10.2, 8.8, 12.8], dtype=float),
            "close": np.array([10.2, 11.2, 12.2, 10.8, 10.2, 13.2], dtype=float),
        }
    )


def _payload(market_trend=DNextsEnumMarketTrend.UPTREND, wave_type=DNextsEnumWaveType.IMPULSE):
    return JobPayload(
        market_trend=market_trend,
        wave_category=DNextsEnumWaveCategory.MOTIVE,
        wave_type=wave_type,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_day,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=1,
        timestamp_start=1690000000000,
        timestamp_end=1690000300000,
    )


def test_wave_analyzer_initializes_ohlc_arrays_and_motive_uptrend_start_index():
    analyzer = WaveAnalyzer(job_payload=_payload(), df=_df(), wave_category=DNextsEnumWaveCategory.MOTIVE)

    assert analyzer.size == 6
    assert analyzer.idx_start == 4
    assert analyzer.opens.tolist() == [10, 11, 12, 11, 10, 13]
    assert analyzer.highs.tolist() == [10.5, 11.5, 12.5, 11.5, 10.5, 13.5]
    assert analyzer.lows.tolist() == [9.5, 10.5, 11.5, 10.2, 8.8, 12.8]
    assert analyzer.timestamps.tolist() == [1690000000000 + i * 60000 for i in range(6)]


def test_wave_analyzer_motive_downtrend_uses_highest_price_start_index():
    analyzer = WaveAnalyzer(
        job_payload=_payload(market_trend=DNextsEnumMarketTrend.DOWNTREND),
        df=_df(),
        wave_category=DNextsEnumWaveCategory.MOTIVE,
    )

    assert analyzer.idx_start == 5


def test_wave_analyzer_sideways_wave_type_starts_at_zero():
    analyzer = WaveAnalyzer(
        job_payload=_payload(wave_type=DNextsEnumWaveType.FLAT),
        df=_df(),
        wave_category=DNextsEnumWaveCategory.CORRECTIVE,
    )

    assert analyzer.idx_start == 0


def test_wave_analyzer_finds_first_peak_and_valley():
    analyzer = WaveAnalyzer(job_payload=_payload(), df=_df(), wave_category=DNextsEnumWaveCategory.MOTIVE)

    assert analyzer.find_first_peak_index() == 2
    assert analyzer.find_first_valley_index() == 1


def test_wave_analyzer_rejects_invalid_inputs():
    with pytest.raises(ValueError, match="invalid job_payload"):
        WaveAnalyzer(job_payload=None, df=_df(), wave_category=DNextsEnumWaveCategory.MOTIVE)

    with pytest.raises(ValueError, match="invalid df"):
        WaveAnalyzer(
            job_payload=_payload(),
            df=pd.DataFrame({"timestamp": [1690000000000], "open": [1.0]}),
            wave_category=DNextsEnumWaveCategory.MOTIVE,
        )
