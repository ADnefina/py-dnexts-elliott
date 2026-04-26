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


def test_check_intersection_beyond_pattern_accepts_exactly_four_pattern_lengths(monkeypatch):
    checker = make_checker(
        [
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[0]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[10]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[20]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[30]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[100]),
        ]
    )

    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_channel_points",
        lambda elliott_wave: SimpleNamespace(upper_p1=(0, 10), upper_p2=(1, 9), lower_p1=(0, 0), lower_p2=(1, 1)),
    )
    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_params",
        lambda p1, p2: (1.0, 0.0),
    )
    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_intersection",
        lambda k1, b1, k2, b2: (500, 0.0),
    )

    # pattern_length = 100 - 0 = 100
    # extension_length = 500 - 100 = 400 = 4 * pattern_length
    assert checker.check_intersection_beyond_pattern() is True


def test_check_intersection_beyond_pattern_rejects_more_than_four_pattern_lengths_even_when_wave_durations_vary(monkeypatch):
    checker = make_checker(
        [
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[0, 1]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[10, 50]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[60, 61]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[70, 170]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[200, 300]),
        ]
    )

    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_channel_points",
        lambda elliott_wave: SimpleNamespace(upper_p1=(0, 10), upper_p2=(1, 9), lower_p1=(0, 0), lower_p2=(1, 1)),
    )
    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_params",
        lambda p1, p2: (1.0, 0.0),
    )
    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_intersection",
        lambda k1, b1, k2, b2: (1501, 0.0),
    )

    # pattern_length = 300 - 0 = 300
    # extension_length = 1501 - 300 = 1201 > 4 * 300
    # 这里故意让各子浪 duration 差异很大，防止以后又引入“高方差时放宽上限”的逻辑。
    assert checker.check_intersection_beyond_pattern() is False


def test_check_intersection_beyond_pattern_accepts_float_boundary_with_rounding_noise(monkeypatch):
    checker = make_checker(
        [
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[20674.41]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[21693.743793103447]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[22713.077586206895]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[23732.411379310346]),
            make_subwave(gross_price_movement=10.0, length=2.0, timestamps_arr=[25601.19]),
        ]
    )

    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_channel_points",
        lambda elliott_wave: SimpleNamespace(upper_p1=(0, 10), upper_p2=(1, 9), lower_p1=(0, 0), lower_p2=(1, 1)),
    )
    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_params",
        lambda p1, p2: (1.0, 0.0),
    )

    pattern_start = checker.elliott_wave.subwaves[0].timestamps_arr[0]
    pattern_end = checker.elliott_wave.subwaves[4].timestamps_arr[-1]
    pattern_length = pattern_end - pattern_start
    exact_boundary = pattern_end + 4 * pattern_length
    materially_beyond_boundary = exact_boundary + 1e-4

    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_intersection",
        lambda k1, b1, k2, b2: (exact_boundary, 0.0),
    )
    assert checker.check_intersection_beyond_pattern() is True

    monkeypatch.setattr(
        "rules.geometries.diagonal_geometry_checker.GeometryUtil.get_line_intersection",
        lambda k1, b1, k2, b2: (materially_beyond_boundary, 0.0),
    )
    assert checker.check_intersection_beyond_pattern() is False
