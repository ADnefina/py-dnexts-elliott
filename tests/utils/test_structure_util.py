import pytest
from enums.enum_timeframe import EnumTimeframe
from enums.enum_wave_type import EnumWaveType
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


def test_get_safe_candle_range():

    expected_values = {
        "impulse-tf1m": (15, 60),
        "impulse-tf5m": (15, 60),
        "impulse-tf15m": (15, 54),
        "impulse-tf30m": (15, 45),
        "impulse-tf1h": (15, 39),
        "impulse-tf4h": (15, 36),
        "impulse-tf1d": (15, 33),
        "impulse-tf1w": (15, 30),
        "impulse-tf1n": (15, 30),
        "impulse-tf1y": (15, 30),
        "diagonal_leading-tf1m": (15, 60),
        "diagonal_leading-tf5m": (15, 60),
        "diagonal_leading-tf15m": (15, 54),
        "diagonal_leading-tf30m": (15, 45),
        "diagonal_leading-tf1h": (15, 39),
        "diagonal_leading-tf4h": (15, 36),
        "diagonal_leading-tf1d": (15, 33),
        "diagonal_leading-tf1w": (15, 30),
        "diagonal_leading-tf1n": (15, 30),
        "diagonal_leading-tf1y": (15, 30),
        "diagonal_ending-tf1m": (15, 60),
        "diagonal_ending-tf5m": (15, 60),
        "diagonal_ending-tf15m": (15, 54),
        "diagonal_ending-tf30m": (15, 45),
        "diagonal_ending-tf1h": (15, 39),
        "diagonal_ending-tf4h": (15, 36),
        "diagonal_ending-tf1d": (15, 33),
        "diagonal_ending-tf1w": (15, 30),
        "diagonal_ending-tf1n": (15, 30),
        "diagonal_ending-tf1y": (15, 30),
        "triangle_contracting-tf1m": (15, 60),
        "triangle_contracting-tf5m": (15, 60),
        "triangle_contracting-tf15m": (15, 54),
        "triangle_contracting-tf30m": (15, 45),
        "triangle_contracting-tf1h": (15, 39),
        "triangle_contracting-tf4h": (15, 36),
        "triangle_contracting-tf1d": (15, 33),
        "triangle_contracting-tf1w": (15, 30),
        "triangle_contracting-tf1n": (15, 30),
        "triangle_contracting-tf1y": (15, 30),
        "triangle_expanding-tf1m": (15, 60),
        "triangle_expanding-tf5m": (15, 60),
        "triangle_expanding-tf15m": (15, 54),
        "triangle_expanding-tf30m": (15, 45),
        "triangle_expanding-tf1h": (15, 39),
        "triangle_expanding-tf4h": (15, 36),
        "triangle_expanding-tf1d": (15, 33),
        "triangle_expanding-tf1w": (15, 30),
        "triangle_expanding-tf1n": (15, 30),
        "triangle_expanding-tf1y": (15, 30),
        "flat-tf1m": (9, 36),
        "flat-tf5m": (9, 36),
        "flat-tf15m": (9, 32),
        "flat-tf30m": (9, 27),
        "flat-tf1h": (9, 23),
        "flat-tf4h": (9, 21),
        "flat-tf1d": (9, 19),
        "flat-tf1w": (9, 18),
        "flat-tf1n": (9, 18),
        "flat-tf1y": (9, 18),
        "zigzag-tf1m": (9, 36),
        "zigzag-tf5m": (9, 36),
        "zigzag-tf15m": (9, 32),
        "zigzag-tf30m": (9, 27),
        "zigzag-tf1h": (9, 23),
        "zigzag-tf4h": (9, 21),
        "zigzag-tf1d": (9, 19),
        "zigzag-tf1w": (9, 18),
        "zigzag-tf1n": (9, 18),
        "zigzag-tf1y": (9, 18),
        "zigzag_double-tf1m": (20, 100),
        "zigzag_double-tf5m": (20, 100),
        "zigzag_double-tf15m": (20, 90),
        "zigzag_double-tf30m": (20, 75),
        "zigzag_double-tf1h": (20, 65),
        "zigzag_double-tf4h": (20, 60),
        "zigzag_double-tf1d": (20, 55),
        "zigzag_double-tf1w": (20, 50),
        "zigzag_double-tf1n": (20, 50),
        "zigzag_double-tf1y": (20, 50),
        "zigzag_triple-tf1m": (30, 180),
        "zigzag_triple-tf5m": (30, 180),
        "zigzag_triple-tf15m": (30, 162),
        "zigzag_triple-tf30m": (30, 135),
        "zigzag_triple-tf1h": (30, 117),
        "zigzag_triple-tf4h": (30, 108),
        "zigzag_triple-tf1d": (30, 99),
        "zigzag_triple-tf1w": (30, 90),
        "zigzag_triple-tf1n": (30, 90),
        "zigzag_triple-tf1y": (30, 90),
        "sideways_double-tf1m": (20, 100),
        "sideways_double-tf5m": (20, 100),
        "sideways_double-tf15m": (20, 90),
        "sideways_double-tf30m": (20, 75),
        "sideways_double-tf1h": (20, 65),
        "sideways_double-tf4h": (20, 60),
        "sideways_double-tf1d": (20, 55),
        "sideways_double-tf1w": (20, 50),
        "sideways_double-tf1n": (20, 50),
        "sideways_double-tf1y": (20, 50),
        "sideways_triple-tf1m": (30, 180),
        "sideways_triple-tf5m": (30, 180),
        "sideways_triple-tf15m": (30, 162),
        "sideways_triple-tf30m": (30, 135),
        "sideways_triple-tf1h": (30, 117),
        "sideways_triple-tf4h": (30, 108),
        "sideways_triple-tf1d": (30, 99),
        "sideways_triple-tf1w": (30, 90),
        "sideways_triple-tf1n": (30, 90),
        "sideways_triple-tf1y": (30, 90),
    }
    for wt in EnumWaveType:
        for tf in EnumTimeframe:
            min_candles, max_candles = StructureUtil.get_safe_candle_range(timeframe=tf, wave_type=wt)
            key = f"{ wt.value }-tf{ tf.value }"
            # expected_values.update({key: (min_candles, max_candles)})
            e_values = expected_values.get(key)
            assert min_candles >= 9
            assert max_candles >= 9
            assert min_candles == e_values[0]
            assert max_candles == e_values[1]

    print(expected_values)


if __name__ == "__main__":
    test_get_safe_candle_range()
