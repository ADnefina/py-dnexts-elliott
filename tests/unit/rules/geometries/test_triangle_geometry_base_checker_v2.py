from types import SimpleNamespace

from dnextsutils.enums import DNextsEnumWaveType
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
