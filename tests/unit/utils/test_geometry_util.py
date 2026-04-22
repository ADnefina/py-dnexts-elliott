from types import SimpleNamespace

import pytest

from dnextsutils.enums import DNextsEnumMarketTrend
from utils import geometry_util
from utils.geometry_util import GeometryUtil


def _subwave(high_time, high, low_time, low):
    return SimpleNamespace(high_time=high_time, high=high, low_time=low_time, low=low)


def _elliott_wave(market_trend):
    return SimpleNamespace(
        market_trend=market_trend,
        subwaves=[
            _subwave(10, 110.0, 11, 90.0),
            _subwave(20, 105.0, 21, 95.0),
            _subwave(30, 120.0, 31, 100.0),
            _subwave(40, 115.0, 41, 102.0),
            _subwave(50, 125.0, 51, 108.0),
        ],
    )


def test_get_channel_points_uses_1_3_upper_and_2_4_lower_for_uptrend(monkeypatch):
    monkeypatch.setattr(geometry_util, "is_valid_elliott_wave", lambda _: True)

    points = GeometryUtil.get_channel_points(_elliott_wave(DNextsEnumMarketTrend.UPTREND))

    assert points.upper_p1 == (10, 110.0)
    assert points.upper_p2 == (30, 120.0)
    assert points.lower_p1 == (21, 95.0)
    assert points.lower_p2 == (41, 102.0)


def test_get_channel_points_uses_2_4_upper_and_1_3_lower_for_downtrend(monkeypatch):
    monkeypatch.setattr(geometry_util, "is_valid_elliott_wave", lambda _: True)

    points = GeometryUtil.get_channel_points(_elliott_wave(DNextsEnumMarketTrend.DOWNTREND))

    assert points.upper_p1 == (20, 105.0)
    assert points.upper_p2 == (40, 115.0)
    assert points.lower_p1 == (11, 90.0)
    assert points.lower_p2 == (31, 100.0)


def test_get_channel_points_rejects_invalid_wave(monkeypatch):
    monkeypatch.setattr(geometry_util, "is_valid_elliott_wave", lambda _: False)

    assert GeometryUtil.get_channel_points(object()) is None


def test_line_helpers_cover_slope_vertical_line_y_lookup_and_intersection():
    assert GeometryUtil.get_line_params((1, 2), (3, 6)) == (2.0, 0.0)
    assert GeometryUtil.get_line_params((2, 10), (2, 20)) == (None, 2.0)
    assert GeometryUtil.get_y_by_2points((1, 2), (3, 6), 4) == 8.0
    assert GeometryUtil.get_y_by_2points((2, 10), (2, 20), 4) is None
    assert GeometryUtil.get_line_intersection(1, 0, -1, 10) == (5.0, 5.0)
    assert GeometryUtil.get_line_intersection(1, 0, 1, 2) is None


def test_line_params_rejects_non_numeric_points():
    with pytest.raises(TypeError):
        GeometryUtil.get_line_params(("bad", 1), (2, 3))
