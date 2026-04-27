import pytest
from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveResult, DNextsEnumWaveType, WAVE_RESULT_TRUNCATED_FIFTH_LABEL
from models.job_payload import JobPayload
from tests.unit.structures.helpers import make_wave
from utils.structure_util import StructureUtil


def test_batch_iter_empty_list():
    result = list(StructureUtil.batch_iter([], batch_size=5))
    assert result == [(0, -1, [])]


def test_batch_iter_single_element():
    data = [42]
    result = list(StructureUtil.batch_iter(data, batch_size=5))
    assert result == [(0, 0, [42])]


def test_batch_iter_exact_batch_size():
    data = [1, 2, 3, 4, 5]
    result = list(StructureUtil.batch_iter(data, batch_size=5))
    assert result == [(0, 4, [1, 2, 3, 4, 5])]


def test_batch_iter_less_than_batch_size():
    data = [1, 2, 3]
    result = list(StructureUtil.batch_iter(data, batch_size=5))
    assert result == [(0, 2, [1, 2, 3])]


def test_batch_iter_greater_than_batch_size():
    data = [1, 2, 3, 4, 5, 6, 7]
    result = list(StructureUtil.batch_iter(data, batch_size=3))
    expected = [(0, 2, [1, 2, 3]), (3, 5, [4, 5, 6]), (6, 6, [7])]
    assert result == expected


def test_batch_iter_batch_size_one():
    data = [1, 2, 3]
    result = list(StructureUtil.batch_iter(data, batch_size=1))
    expected = [(0, 0, [1]), (1, 1, [2]), (2, 2, [3])]
    assert result == expected


def test_batch_iter_non_list_raises():
    with pytest.raises(ValueError):
        list(StructureUtil.batch_iter("not a list", batch_size=3))
    with pytest.raises(ValueError):
        list(StructureUtil.batch_iter(123, batch_size=3))


def test_batch_iter_365():
    data = list(range(1, 356))  # 假设有 355 个元素

    loop_count = 0
    for start, end, chunk in StructureUtil.batch_iter(data, batch_size=100):
        loop_count += 1
        assert start >= 0
        assert end > 0
        assert isinstance(chunk, list)
        assert len(chunk) > 0

    assert loop_count >= 3


def test_calc_compute_window_returns_min_and_monotonic_levels():
    expected_min_by_wave_type = {
        DNextsEnumWaveType.IMPULSE: 15,
        DNextsEnumWaveType.DIAGONAL_LEADING: 15,
        DNextsEnumWaveType.DIAGONAL_ENDING: 15,
        DNextsEnumWaveType.TRIANGLE_CONTRACTING: 15,
        DNextsEnumWaveType.TRIANGLE_EXPANDING: 15,
        DNextsEnumWaveType.FLAT: 9,
        DNextsEnumWaveType.ZIGZAG: 9,
        DNextsEnumWaveType.ZIGZAG_DOUBLE: 20,
        DNextsEnumWaveType.ZIGZAG_TRIPLE: 30,
        DNextsEnumWaveType.SIDEWAYS_DOUBLE: 20,
        DNextsEnumWaveType.SIDEWAYS_TRIPLE: 30,
    }

    for wt in DNextsEnumWaveType:
        for tf in DNextsEnumTimeframe:
            compute_window = StructureUtil.calc_compute_window(timeframe=tf, wave_type=wt)

            assert compute_window.min == expected_min_by_wave_type[wt]
            assert compute_window.fast >= compute_window.min
            assert compute_window.normal >= compute_window.fast
            assert compute_window.deep >= compute_window.normal


def test_calc_compute_window_uses_skip_and_min_candles():
    compute_window = StructureUtil.calc_compute_window(
        wave_type=DNextsEnumWaveType.IMPULSE,
        timeframe=DNextsEnumTimeframe.one_hour,
        skip=15,
        min_candles=3,
    )
    larger_skip_window = StructureUtil.calc_compute_window(
        wave_type=DNextsEnumWaveType.IMPULSE,
        timeframe=DNextsEnumTimeframe.one_hour,
        skip=30,
        min_candles=3,
    )
    larger_min_window = StructureUtil.calc_compute_window(
        wave_type=DNextsEnumWaveType.IMPULSE,
        timeframe=DNextsEnumTimeframe.one_hour,
        skip=15,
        min_candles=4,
    )

    assert compute_window.as_dict() == {
        "min": 15,
        "fast": 128,
        "normal": 256,
        "deep": 512,
    }
    assert larger_skip_window.fast > compute_window.fast
    assert larger_skip_window.normal > compute_window.normal
    assert larger_skip_window.deep > compute_window.deep
    assert larger_min_window.min == 20


def test_with_fixed_compute_window_sets_min_and_clears_max():
    payload = JobPayload(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_type=DNextsEnumWaveType.IMPULSE,
        pair="BTC/USDT",
        exchange="binance",
        timeframe=DNextsEnumTimeframe.one_hour,
        timeframe_stop=DNextsEnumTimeframe.fifteen_minutes,
        skip=15,
        timestamp_start=1690000000000,
        timestamp_end=1690086400000,
        compute_window_level="normal",
        compute_window_min=15,
        compute_window_max=256,
    )

    fixed_payload = StructureUtil.with_fixed_compute_window(
        job_payload=payload,
        wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE,
        timeframe=DNextsEnumTimeframe.thirty_minutes,
    )
    expected_window = StructureUtil.calc_compute_window(
        wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE,
        timeframe=DNextsEnumTimeframe.thirty_minutes,
        skip=payload.skip,
        min_candles=3,
    )

    assert fixed_payload is not payload
    assert fixed_payload.compute_window_level == "fixed"
    assert fixed_payload.compute_window_min == expected_window.min
    assert fixed_payload.compute_window_max == 0
    assert payload.compute_window_level == "normal"
    assert payload.compute_window_max == 256


def test_has_non_failure_child_candidate_detects_full_candidate():
    full_wave = make_wave(wave_type=DNextsEnumWaveType.ZIGZAG)
    full_wave.wave_result = DNextsEnumWaveResult.FULL_SUCCESSFUL

    assert StructureUtil.has_non_failure_child_candidate([(DNextsEnumWaveType.ZIGZAG, {full_wave})]) is True


def test_has_non_failure_child_candidate_rejects_truncated_only_matches():
    truncated_wave = make_wave(wave_type=DNextsEnumWaveType.ZIGZAG, err=WAVE_RESULT_TRUNCATED_FIFTH_LABEL)
    truncated_wave.wave_result = DNextsEnumWaveResult.TRUNCATED_SUCCESSFUL

    assert StructureUtil.has_non_failure_child_candidate([(DNextsEnumWaveType.ZIGZAG, {truncated_wave})]) is False


if __name__ == "__main__":
    test_calc_compute_window_returns_min_and_monotonic_levels()
