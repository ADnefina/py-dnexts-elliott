from typing import Optional, Tuple

import pandas as pd
from dnextsutils.enums import DNextsEnumTimeframe

from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveType
from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload
import waves.builders.wave_builder as wave_builder_module
from waves.builders.wave_builder import WaveBuilder


def _payload(pivot_timestamp_dict=None):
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
        pivot_timestamp_dict=pivot_timestamp_dict,
    )


class _TestWaveBuilder(WaveBuilder):
    class batch_build_waves_with_options:
        @staticmethod
        def remote(
            job_payload: JobPayload,
            df: pd.DataFrame,
            wxy_wave: bool,
            loop_index: int,
            loop_count: int,
        ) -> Tuple[int, list[ElliottWave]]:
            return loop_index, [f"rows={len(df)} wxy={wxy_wave}"]

    def build_wave_with_pivot_timestamps(
        self,
        df: pd.DataFrame,
        wxy_wave: bool = False,
    ) -> Tuple[Optional[str], Optional[list[ElliottWave]]]:
        return None, [f"pivot rows={len(df)} wxy={wxy_wave}"]


def test_wave_builder_returns_error_for_insufficient_data():
    builder = _TestWaveBuilder(job_payload=_payload(), win_size_min=3)

    err, waves = builder.build_waves(df=pd.DataFrame({"timestamp": [1690000000000]}))

    assert "not enough data" in err[0]
    assert waves == []


def test_wave_builder_dispatches_to_pivot_timestamp_path():
    pivot_timestamp_dict = {DNextsEnumTimeframe.one_day: [1690000000000, 1690000060000, 1690000120000, 1690000180000, 1690000240000]}
    builder = _TestWaveBuilder(job_payload=_payload(pivot_timestamp_dict=pivot_timestamp_dict), win_size_min=1)

    err, waves = builder.build_waves(df=pd.DataFrame({"timestamp": [1690000000000]}), wxy_wave=True)

    assert err is None
    assert waves == ["pivot rows=1 wxy=True"]


def test_wave_builder_remote_options_path_returns_remote_results(monkeypatch):
    monkeypatch.setattr(_TestWaveBuilder, "config_head_trimming_search", False)
    monkeypatch.setattr(wave_builder_module.ray, "get", lambda refs: refs)
    builder = _TestWaveBuilder(job_payload=_payload(), win_size_min=1)

    err, waves = builder.build_waves(df=pd.DataFrame({"timestamp": [1690000000000, 1690000060000]}), wxy_wave=False)

    assert err is None
    assert waves == ["rows=2 wxy=False"]
