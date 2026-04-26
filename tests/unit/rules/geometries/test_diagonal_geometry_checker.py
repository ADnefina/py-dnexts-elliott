from types import SimpleNamespace

from rules.geometries.diagonal_geometry_checker import DiagonalGeometryChecker


def make_subwave(
    *,
    gross_price_movement: float,
    length: float,
    high: float = 11.5,
    low: float = 0.5,
    timestamps_arr=None,
    highs_arr=None,
    lows_arr=None,
):
    timestamps_arr = timestamps_arr or [0]
    highs_arr = highs_arr or [high]
    lows_arr = lows_arr or [low]
    return SimpleNamespace(
        gross_price_movement=gross_price_movement,
        length=length,
        timestamps_arr=timestamps_arr,
        highs_arr=highs_arr,
        lows_arr=lows_arr,
        idx_start=0,
        idx_end=len(timestamps_arr) - 1,
    )


def make_checker(subwaves):
    checker = DiagonalGeometryChecker.__new__(DiagonalGeometryChecker)
    checker.elliott_wave = SimpleNamespace(subwaves=subwaves)
    return checker


def test_pattern_gross_movement_sums_subwave_gross_movements():
    checker = make_checker(
        [
            make_subwave(gross_price_movement=3.0, length=1.0),
            make_subwave(gross_price_movement=5.0, length=1.0),
            make_subwave(gross_price_movement=8.0, length=1.0),
            make_subwave(gross_price_movement=13.0, length=1.0),
            make_subwave(gross_price_movement=21.0, length=1.0),
        ]
    )

    assert checker._pattern_gross_movement() == 50.0


def test_check_diagonals_within_channel_uses_pattern_gross_movement_not_average_length(monkeypatch):
    checker = make_checker(
        [
            make_subwave(gross_price_movement=10.0, length=2.0),
            make_subwave(gross_price_movement=10.0, length=2.0),
            make_subwave(gross_price_movement=10.0, length=2.0),
            make_subwave(gross_price_movement=10.0, length=2.0),
            make_subwave(gross_price_movement=10.0, length=2.0),
        ]
    )

    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_channel_points",
        lambda elliott_wave: SimpleNamespace(upper_p1=(0, 10), upper_p2=(1, 10), lower_p1=(0, 0), lower_p2=(1, 0)),
    )
    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_params",
        lambda p1, p2: (0.0, p1[1]),
    )

    # 当前点高于上轨 1.5 个价格单位。
    # 若错误地使用 avg_length=2.0，则 tolerance=0.2，会失败。
    # 正确使用 gross_movement=sum(...)=50.0，则 tolerance=5.0，应通过。
    assert checker.check_diagonals_within_channel() is True


def test_check_diagonals_within_channel_accepts_points_exactly_on_tolerance_boundary(monkeypatch):
    checker = make_checker(
        [
            make_subwave(gross_price_movement=10.0, length=2.0, high=11.0, low=0.0),
            make_subwave(gross_price_movement=10.0, length=2.0, high=10.0, low=0.0),
            make_subwave(gross_price_movement=10.0, length=2.0, high=10.0, low=0.0),
            make_subwave(gross_price_movement=10.0, length=2.0, high=10.0, low=0.0),
            make_subwave(gross_price_movement=10.0, length=2.0, high=10.0, low=0.0),
        ]
    )

    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_channel_points",
        lambda elliott_wave: SimpleNamespace(upper_p1=(0, 10), upper_p2=(1, 10), lower_p1=(0, 0), lower_p2=(1, 0)),
    )
    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_params",
        lambda p1, p2: (0.0, p1[1]),
    )

    # gross_movement = 50.0 -> tolerance = 5.0
    # 第一个点 high=11.0，距离上轨 1.0；其余点都在线上或边界内，应通过。
    assert checker.check_diagonals_within_channel(tolerance_ratio=0.02) is True


def test_check_diagonals_within_channel_rejects_points_beyond_gross_movement_tolerance(monkeypatch):
    checker = make_checker(
        [
            make_subwave(gross_price_movement=10.0, length=2.0, high=11.1, low=0.0),
            make_subwave(gross_price_movement=10.0, length=2.0, high=10.0, low=0.0),
            make_subwave(gross_price_movement=10.0, length=2.0, high=10.0, low=0.0),
            make_subwave(gross_price_movement=10.0, length=2.0, high=10.0, low=0.0),
            make_subwave(gross_price_movement=10.0, length=2.0, high=10.0, low=0.0),
        ]
    )

    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_channel_points",
        lambda elliott_wave: SimpleNamespace(upper_p1=(0, 10), upper_p2=(1, 10), lower_p1=(0, 0), lower_p2=(1, 0)),
    )
    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_params",
        lambda p1, p2: (0.0, p1[1]),
    )

    # gross_movement = 50.0 -> tolerance = 1.0 when ratio=0.02
    # 第一个点 high=11.1，超出上轨 1.1，应失败。
    assert checker.check_diagonals_within_channel(tolerance_ratio=0.02) is False
