import copy
from dataclasses import dataclass

import pandas as pd
from dnextsutils.enums import DNextsEnumTimeframe

from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveType
from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload
from options.wave_option import WaveOption
from utils.structure_util import StructureUtil


@dataclass(frozen=True)
class DummySubwave:
    timestamp_start: int
    timestamp_end: int
    gross_price_movement: float = 10.0
    high: float = 100.0
    low: float = 90.0


def make_payload(wave_type=DNextsEnumWaveType.IMPULSE, timeframe=DNextsEnumTimeframe.one_day):
    skip = 15
    compute_window = StructureUtil.calc_compute_window(
        wave_type=wave_type,
        timeframe=timeframe,
        skip=skip,
        min_candles=3,
    )

    return JobPayload(
        compute_window_level="normal",
        compute_window_min=compute_window.min,
        compute_window_max=compute_window.normal,
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_category=DNextsEnumWaveCategory.MOTIVE,
        wave_type=wave_type,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=timeframe,
        timeframe_stop=DNextsEnumTimeframe.one_hour,
        skip=skip,
        timestamp_start=1690000000000,
        timestamp_end=1690086400000,
        child_timeframe=DNextsEnumTimeframe.four_hours,
        job_id=101,
    )


def make_subwaves(count=5, gross_movements=None, highs=None):
    gross_movements = gross_movements or [10.0] * count
    highs = highs or [100.0 + i for i in range(count)]
    return [
        DummySubwave(
            timestamp_start=1690000000000 + i * 1000,
            timestamp_end=1690000000000 + (i + 1) * 1000,
            gross_price_movement=gross_movements[i],
            high=highs[i],
            low=90.0 - i,
        )
        for i in range(count)
    ]


def make_wave(
    option_values=(1, 0, 0, 0, 0),
    wave_type=DNextsEnumWaveType.IMPULSE,
    subwave_count=5,
    err=None,
    candidate_id=None,
    gross_movements=None,
    highs=None,
):
    subwaves = make_subwaves(count=subwave_count, gross_movements=gross_movements, highs=highs)
    return ElliottWave(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_category=DNextsEnumWaveCategory.MOTIVE,
        wave_type=wave_type,
        wave_result=None,
        wave_option=WaveOption(*option_values),
        timeframe=DNextsEnumTimeframe.one_day,
        wave_timestamp_start=subwaves[0].timestamp_start,
        wave_timestamp_end=subwaves[-1].timestamp_end,
        subwaves=subwaves,
        candidate_id=candidate_id,
        err=err,
    )


def make_df(row_count=40):
    return pd.DataFrame(
        {
            "timestamp": [1690000000000 + i * 1000 for i in range(row_count)],
            "open": [100.0 + i for i in range(row_count)],
            "high": [101.0 + i for i in range(row_count)],
            "low": [99.0 + i for i in range(row_count)],
            "close": [100.5 + i for i in range(row_count)],
        }
    )


class FakeAnalysisService:
    def __init__(self):
        self.created_wave_options = []
        self.updated_items = []
        self.jobs = []
        self.updated_current_states = []

    def create_job_placeholder(self, payload):
        self.jobs.append(payload)
        return None, 101

    def update_job_result(self, id, result):
        return None, 1

    def update_job_error(self, id, error):
        return None, 1

    def update_job_current_state(self, id, current_result=None, current_passed=None):
        self.updated_current_states.append(
            {
                "id": id,
                "current_result": copy.deepcopy(current_result),
                "current_passed": list(current_passed or []),
            }
        )
        return None, 1

    def bulk_create_candidate_placeholders(self, ana_job_id, wave_options):
        self.created_wave_options = list(wave_options)
        return None, {wave_option.string_values: index + 1000 for index, wave_option in enumerate(wave_options)}

    def bulk_upsert_candidate_results(self, ana_job_id, candidate_items):
        self.updated_items = list(candidate_items)
        return None, {
            item["elliott_wave"].wave_option.string_values: item["elliott_wave"].candidate_id
            for item in candidate_items
        }


class FakePriceService:
    def __init__(self, df=None):
        self.df = df
        self.calls = []

    def query_dataframe(self, **kwargs):
        self.calls.append(kwargs)
        return self.df
