import numpy as np

from waves.core import (
    batch_find_next_higher_peaks,
    batch_find_next_lower_valleys,
    batch_find_peaks,
    batch_find_valleys,
    find_next_higher_peak,
    find_next_lower_valley,
    find_peak,
    find_valley,
    prepare_batch_data,
)


def _arrays():
    lows = np.array([9.5, 10.5, 11.5, 10.2, 9.8, 11.8, 12.8], dtype=np.float64)
    highs = np.array([10.5, 11.5, 12.5, 11.5, 10.5, 12.5, 13.5], dtype=np.float64)
    return lows, highs


def test_find_peak_and_valley_cover_success_and_invalid_starts():
    lows, highs = _arrays()

    assert find_peak(lows, highs, 0) == (12.5, 2)
    assert find_peak(lows, highs, -1) == (0.0, -1)
    assert find_peak(lows, highs, len(highs)) == (0.0, -1)

    assert find_valley(lows, highs, 2) == (9.8, 4)
    assert find_valley(lows, highs, -1) == (0.0, -1)
    assert find_valley(lows, highs, len(lows)) == (0.0, -1)


def test_find_next_higher_peak_and_lower_valley_cover_found_and_not_found():
    lows, highs = _arrays()

    assert find_next_higher_peak(lows, highs, 2, 12.5) == (13.5, 6)
    assert find_next_higher_peak(lows, highs, 6, 13.5) == (0.0, -1)

    assert find_next_lower_valley(lows, highs, 2, 10.0) == (9.8, 4)
    assert find_next_lower_valley(lows, highs, 4, 9.8) == (0.0, -1)


def test_batch_peak_helpers_match_scalar_helpers():
    lows, highs = _arrays()
    starts = np.array([0, 2, 6], dtype=np.int64)

    peaks = batch_find_peaks(lows, highs, starts)
    expected_peaks = np.array([find_peak(lows, highs, int(s)) for s in starts], dtype=np.float64)
    np.testing.assert_array_equal(peaks, expected_peaks)

    valleys = batch_find_valleys(lows, highs, starts)
    expected_valleys = np.array([find_valley(lows, highs, int(s)) for s in starts], dtype=np.float64)
    np.testing.assert_array_equal(valleys, expected_valleys)


def test_batch_breakout_helpers_match_scalar_helpers():
    lows, highs = _arrays()
    starts = np.array([2, 6], dtype=np.int64)
    prev_highs = np.array([12.5, 13.5], dtype=np.float64)
    prev_lows = np.array([10.0, 9.8], dtype=np.float64)

    higher_peaks = batch_find_next_higher_peaks(lows, highs, starts, prev_highs)
    expected_higher_peaks = np.array(
        [find_next_higher_peak(lows, highs, int(s), float(ph)) for s, ph in zip(starts, prev_highs)],
        dtype=np.float64,
    )
    np.testing.assert_array_equal(higher_peaks, expected_higher_peaks)

    lower_valleys = batch_find_next_lower_valleys(lows, highs, starts, prev_lows)
    expected_lower_valleys = np.array(
        [find_next_lower_valley(lows, highs, int(s), float(pl)) for s, pl in zip(starts, prev_lows)],
        dtype=np.float64,
    )
    np.testing.assert_array_equal(lower_valleys, expected_lower_valleys)


def test_prepare_batch_data_returns_contiguous_array_with_requested_dtype():
    arr = np.array([[1, 2], [3, 4]], dtype=np.int64).T

    result = prepare_batch_data(arr, dtype=np.float64)

    assert result.dtype == np.float64
    assert result.flags["C_CONTIGUOUS"]
    np.testing.assert_array_equal(result, arr.astype(np.float64))
