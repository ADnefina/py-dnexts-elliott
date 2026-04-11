import json

import numpy as np
import pytest

from waves.mono_wave_down import MonoWaveDown
from waves.mono_wave_up import MonoWaveUp


def _arrays():
    opens = np.array([10, 11, 12, 11, 10, 12, 13], dtype=float)
    highs = np.array([10.5, 11.5, 12.5, 11.5, 10.5, 12.5, 13.5], dtype=float)
    lows = np.array([9.5, 10.5, 11.5, 10.2, 9.8, 11.8, 12.8], dtype=float)
    closes = np.array([10.2, 11.2, 12.2, 10.8, 10.2, 12.2, 13.2], dtype=float)
    timestamps = np.array([1690000000000 + i * 60000 for i in range(len(opens))], dtype=np.int64)
    return opens, highs, lows, closes, timestamps


def _up(skip=0, **kwargs):
    return MonoWaveUp(*_arrays(), idx_start=0, skip=skip, **kwargs)


def _down(skip=0, **kwargs):
    return MonoWaveDown(*_arrays(), idx_start=2, skip=skip, **kwargs)


def test_mono_wave_up_detects_end_and_skip_extension():
    wave = _up(skip=0)

    assert wave.idx_start == 0
    assert wave.idx_end == 2
    assert wave.high_idx == 2
    assert wave.low_idx == 0
    assert wave.points == (9.5, 12.5)

    extended = _up(skip=1)
    assert extended.idx_end == 6
    assert extended.high == 13.5


def test_mono_wave_down_detects_end():
    wave = _down(skip=0)

    assert wave.idx_start == 2
    assert wave.idx_end == 4
    assert wave.high_idx == 2
    assert wave.low_idx == 4
    assert wave.points == (12.5, 9.8)


def test_mono_wave_pivot_timestamp_uses_requested_end_index():
    opens, highs, lows, closes, timestamps = _arrays()

    up = MonoWaveUp(opens, highs, lows, closes, timestamps, idx_start=0, skip=0, pivot_timestamp=int(timestamps[3]))
    down = MonoWaveDown(opens, highs, lows, closes, timestamps, idx_start=2, skip=0, pivot_timestamp=int(timestamps[4]))

    assert up.idx_end == 3
    assert up.high_idx == 3
    assert up.high == highs[3]
    assert down.idx_end == 4
    assert down.low_idx == 4
    assert down.low == lows[4]


def test_mono_wave_rejects_invalid_short_wave_by_min_candles():
    opens, highs, lows, closes, timestamps = _arrays()

    wave = MonoWaveUp(opens, highs, lows, closes, timestamps, idx_start=5, skip=0)

    assert wave.idx_end is None
    assert wave.high_idx is None


def test_mono_wave_properties_overlap_gap_retracement_and_serialization():
    base = _up(skip=0)
    retrace = _down(skip=0)

    assert base.candle_start.open == 10
    assert base.candle_end.high == 12.5
    assert base.candle(-1) is None
    assert base.start_end_timestamps == [1690000000000, 1690000120000]
    assert base.length == 3.0
    assert base.count == 3
    assert base.duration == 3
    assert base.gross_price_movement == 3.0
    assert base.gross_percentage_movement == pytest.approx((12.5 - 9.5) / 9.5 * 100)

    assert base.is_overlap(target_wave_high=retrace.high, target_wave_low=retrace.low)
    assert base.is_overlap_w(retrace)
    assert base.gap(target_wave_high=20, target_wave_low=19) == pytest.approx(6.5)
    assert base.is_price_in_range(11)
    assert base.is_valid_up_retracement(retrace, threshold=0.7)
    assert base.is_valid_down_retracement(retrace, threshold=0.7)

    data = base.to_dict()
    assert "end_cache" not in data
    assert json.loads(base.to_json())["idx_end"] == 2
    restored = MonoWaveUp.from_dict(data)
    assert restored == base
    assert MonoWaveUp.from_json(base.to_json()) == base


def test_mono_wave_end_cache_matches_uncached_result_and_is_not_retained():
    opens, highs, lows, closes, timestamps = _arrays()
    cache = {}

    uncached = MonoWaveUp(opens, highs, lows, closes, timestamps, idx_start=0, skip=1)
    cached_first = MonoWaveUp(opens, highs, lows, closes, timestamps, idx_start=0, skip=1, end_cache=cache)
    cached_second = MonoWaveUp(opens, highs, lows, closes, timestamps, idx_start=0, skip=1, end_cache=cache)

    assert cached_first == uncached
    assert cached_second == uncached
    assert len(cache) == 1
    assert cached_first.end_cache is None
    assert cached_second.end_cache is None
    assert "end_cache" not in cached_first.to_dict()


def test_mono_wave_invalid_value_checks():
    wave = _up()

    with pytest.raises(ValueError, match="invalid price"):
        wave.is_price_in_range(None)

    with pytest.raises(ValueError, match="invalid target_wave_high"):
        wave.is_overlap(target_wave_high=None, target_wave_low=1)
