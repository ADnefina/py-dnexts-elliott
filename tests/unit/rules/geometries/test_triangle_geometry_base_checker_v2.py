from types import SimpleNamespace

from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveType
from models.candle import Candle
from rules.geometries.triangle_geometry_base_checker_v2 import TriangleGeometryBaseCheckerV2


def make_checker(wave_type: DNextsEnumWaveType, *, expanding_specific_result: bool) -> TriangleGeometryBaseCheckerV2:
    checker = TriangleGeometryBaseCheckerV2.__new__(TriangleGeometryBaseCheckerV2)
    checker.elliott_wave = SimpleNamespace(wave_type=wave_type)
    checker.is_valid_channel = lambda: True
    checker.is_all_waves_bcd_within_channel_tolerance = lambda: True
    checker.is_wave_e_within_bd_channel_tolerance = lambda: True
    checker.et_is_wave_a_within_ac_channel_tolerance = lambda: expanding_specific_result
    checker.is_valid_ct_et_intersections = lambda: True
    checker.is_channel_intersection_within_future_limit = lambda: True
    return checker


def test_contracting_triangle_result_ignores_expanding_specific_geometry_failure():
    checker = make_checker(
        DNextsEnumWaveType.TRIANGLE_CONTRACTING,
        expanding_specific_result=False,
    )

    result = checker.validate()

    assert result["et_is_wave_a_within_ac_channel_tolerance"] is False
    assert result["result"] is True


def test_expanding_triangle_result_requires_expanding_specific_geometry():
    checker = make_checker(
        DNextsEnumWaveType.TRIANGLE_EXPANDING,
        expanding_specific_result=False,
    )

    result = checker.validate()

    assert result["et_is_wave_a_within_ac_channel_tolerance"] is False
    assert result["result"] is False


def test_expanding_triangle_result_passes_when_all_geometry_checks_pass():
    checker = make_checker(
        DNextsEnumWaveType.TRIANGLE_EXPANDING,
        expanding_specific_result=True,
    )

    result = checker.validate()

    assert result["result"] is True


def make_channel_tolerance_checker(market_trend: DNextsEnumMarketTrend) -> TriangleGeometryBaseCheckerV2:
    checker = TriangleGeometryBaseCheckerV2.__new__(TriangleGeometryBaseCheckerV2)
    checker.elliott_wave = SimpleNamespace(
        market_trend=market_trend,
        wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING,
    )

    checker.candles = {
        "A": [Candle(open=0, high=100, low=90, close=95, timestamp=0)],
        "B": [Candle(open=0, high=105, low=85, close=95, timestamp=5)],
        "C": [Candle(open=0, high=100, low=0, close=50, timestamp=10)],
        "D": [Candle(open=0, high=95, low=80, close=90, timestamp=15)],
        "E": [Candle(open=0, high=90, low=85, close=88, timestamp=20)],
    }
    checker.highs = {
        "A": (100.0, 0),
        "B": (105.0, 0),
        "C": (100.0, 0),
        "D": (95.0, 0),
        "E": (90.0, 0),
    }
    checker.lows = {
        "A": (90.0, 0),
        "B": (80.0, 0),
        "C": (0.0, 0),
        "D": (80.0, 0),
        "E": (85.0, 0),
    }
    return checker


def make_parallel_intersection_checker(wave_type: DNextsEnumWaveType) -> TriangleGeometryBaseCheckerV2:
    checker = TriangleGeometryBaseCheckerV2.__new__(TriangleGeometryBaseCheckerV2)
    checker.elliott_wave = SimpleNamespace(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_type=wave_type,
    )
    checker.candles = {
        "A": [Candle(open=0, high=100, low=95, close=98, timestamp=0)],
        "B": [Candle(open=0, high=82, low=80, close=81, timestamp=5)],
        "C": [Candle(open=0, high=90, low=85, close=88, timestamp=10)],
        "D": [Candle(open=0, high=72, low=70, close=71, timestamp=15)],
        "E": [Candle(open=0, high=65, low=60, close=62, timestamp=20)],
    }
    checker.highs = {
        "A": (100.0, 0),
        "B": (82.0, 0),
        "C": (90.0, 0),
        "D": (72.0, 0),
        "E": (65.0, 0),
    }
    checker.lows = {
        "A": (95.0, 0),
        "B": (80.0, 0),
        "C": (85.0, 0),
        "D": (70.0, 0),
        "E": (60.0, 0),
    }
    return checker


def test_waves_bcd_channel_tolerance_uses_wave_c_length_in_uptrend(monkeypatch):
    checker = make_channel_tolerance_checker(DNextsEnumMarketTrend.UPTREND)
    point_a, point_c, point_b, point_d = checker._TriangleGeometryBaseCheckerV2__get_ac_bd_points()

    def fake_get_y_by_2points(p1, p2, ts_x):
        if ts_x == 5 and (p1, p2) == (point_a, point_c):
            return 100.0
        if ts_x == 5 and (p1, p2) == (point_b, point_d):
            return 80.0

        if (p1, p2) == (point_a, point_c):
            return 1000.0
        return -1000.0

    monkeypatch.setattr(
        "rules.geometries.triangle_geometry_base_checker_v2.GeometryUtil.get_y_by_2points",
        fake_get_y_by_2points,
    )

    # Wave C range = 100 -> tolerance = 10.
    # Target candle high=105 exceeds the upper channel by 5:
    # - PDF-correct implementation should pass.
    # - Old current-height implementation used height=20 -> tolerance=2 and would fail.
    assert checker.is_waves_bcd_within_channel_tolerance() == {"B": True, "C": True, "D": True}


def test_waves_bcd_channel_tolerance_rejects_when_exceeding_wave_c_length_allowance_in_downtrend(monkeypatch):
    checker = make_channel_tolerance_checker(DNextsEnumMarketTrend.DOWNTREND)
    checker.candles["B"] = [Candle(open=0, high=81, low=75, close=78, timestamp=5)]
    checker.highs["B"] = (80.0, 0)
    checker.lows["C"] = (80.0, 0)
    checker.highs["C"] = (100.0, 0)

    point_a, point_c, point_b, point_d = checker._TriangleGeometryBaseCheckerV2__get_ac_bd_points()

    def fake_get_y_by_2points(p1, p2, ts_x):
        if ts_x == 5 and (p1, p2) == (point_b, point_d):
            return 180.0
        if ts_x == 5 and (p1, p2) == (point_a, point_c):
            return 80.0

        if (p1, p2) == (point_b, point_d):
            return 1000.0
        return -1000.0

    monkeypatch.setattr(
        "rules.geometries.triangle_geometry_base_checker_v2.GeometryUtil.get_y_by_2points",
        fake_get_y_by_2points,
    )

    # Wave C range = 20 -> tolerance = 2.
    # Target candle low=75 breaks below the lower channel by 5:
    # - PDF-correct implementation should fail.
    # - Old current-height implementation used height=100 -> tolerance=10 and would pass.
    assert checker.is_waves_bcd_within_channel_tolerance()["B"] is False


def test_waves_bcd_channel_tolerance_accepts_exact_wave_c_boundary(monkeypatch):
    checker = make_channel_tolerance_checker(DNextsEnumMarketTrend.UPTREND)
    checker.candles["B"] = [Candle(open=0, high=110, low=85, close=95, timestamp=5)]
    point_a, point_c, point_b, point_d = checker._TriangleGeometryBaseCheckerV2__get_ac_bd_points()

    def fake_get_y_by_2points(p1, p2, ts_x):
        if ts_x == 5 and (p1, p2) == (point_a, point_c):
            return 100.0
        if ts_x == 5 and (p1, p2) == (point_b, point_d):
            return 80.0

        if (p1, p2) == (point_a, point_c):
            return 1000.0
        return -1000.0

    monkeypatch.setattr(
        "rules.geometries.triangle_geometry_base_checker_v2.GeometryUtil.get_y_by_2points",
        fake_get_y_by_2points,
    )

    # Wave C range = 100 -> tolerance = 10.
    # High exactly equals upper channel + tolerance, so it should still pass.
    assert checker.is_waves_bcd_within_channel_tolerance()["B"] is True


def test_ct_et_intersections_reject_parallel_channel_lines():
    checker = make_parallel_intersection_checker(DNextsEnumWaveType.TRIANGLE_CONTRACTING)

    # AC: (0,100) -> (10,90), BD: (5,80) -> (15,70), same slope = -1.
    # Parallel lines have no intersection, so the mandatory intersection rule must fail.
    assert checker.is_valid_ct_et_intersections() is False


def test_future_limit_rejects_parallel_channel_lines():
    checker = make_parallel_intersection_checker(DNextsEnumWaveType.TRIANGLE_EXPANDING)

    # Parallel lines have no intersection, so they cannot satisfy the future/past
    # intersection-distance rule either.
    assert checker.is_channel_intersection_within_future_limit() is False
