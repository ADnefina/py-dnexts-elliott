import pytest

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from structures.patterns.triangle_base_structure import TriangleBaseStructure

from helpers import make_wave
from pattern_helpers import (
    FakeTriangleGeometryChecker,
    assert_detect_builder_error,
    assert_detect_success,
    assert_detect_validation_empty,
    assert_rule_delegates,
    base_instance,
    patch_allowed_child_structure,
)


def _reset_geometry_response():
    FakeTriangleGeometryChecker.response = {
        "is_valid_channel": True,
        "is_all_waves_bcd_within_channel_tolerance": True,
        "is_wave_e_within_bd_channel_tolerance": True,
        "et_is_wave_a_within_ac_channel_tolerance": True,
        "is_valid_ct_et_intersections": True,
        "is_channel_intersection_within_future_limit": True,
    }


def test_check_rules_delegates_to_triangle_base_rule(monkeypatch):
    assert_rule_delegates(
        monkeypatch,
        TriangleBaseStructure,
        DNextsEnumWaveType.TRIANGLE_CONTRACTING,
        "structures.patterns.triangle_base_structure",
        ["TriangleBaseRule"],
        instance_factory=base_instance,
    )


def test_detect_waves_success_and_errors(monkeypatch):
    assert_detect_success(
        monkeypatch,
        TriangleBaseStructure,
        DNextsEnumWaveType.TRIANGLE_CONTRACTING,
        "build_corrective5_waves",
        instance_factory=base_instance,
    )
    assert_detect_builder_error(
        monkeypatch,
        TriangleBaseStructure,
        DNextsEnumWaveType.TRIANGLE_CONTRACTING,
        "build_corrective5_waves",
        instance_factory=base_instance,
    )
    assert_detect_validation_empty(
        monkeypatch,
        TriangleBaseStructure,
        DNextsEnumWaveType.TRIANGLE_CONTRACTING,
        "build_corrective5_waves",
        instance_factory=base_instance,
    )


def test_check_geometries_success(monkeypatch):
    monkeypatch.setattr("structures.patterns.triangle_base_structure.TriangleGeometryBaseCheckerV2", FakeTriangleGeometryChecker)
    _reset_geometry_response()

    assert base_instance(TriangleBaseStructure, DNextsEnumWaveType.TRIANGLE_CONTRACTING).check_geometries(
        make_wave(wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING)
    ) == (None, True)


@pytest.mark.parametrize(
    ("failure_key", "expected_text"),
    [
        ("is_valid_channel", "do not show convergence"),
        ("is_all_waves_bcd_within_channel_tolerance", "waves B, C, and D"),
        ("is_wave_e_within_bd_channel_tolerance", "wave E breaks"),
        ("is_valid_ct_et_intersections", "intersection"),
        ("is_channel_intersection_within_future_limit", "exceeds six"),
    ],
)
def test_check_geometries_returns_common_failures(monkeypatch, failure_key, expected_text):
    monkeypatch.setattr("structures.patterns.triangle_base_structure.TriangleGeometryBaseCheckerV2", FakeTriangleGeometryChecker)
    _reset_geometry_response()
    FakeTriangleGeometryChecker.response[failure_key] = False

    err, valid = base_instance(TriangleBaseStructure, DNextsEnumWaveType.TRIANGLE_CONTRACTING).check_geometries(
        make_wave(wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING)
    )

    assert valid is False
    assert expected_text in err


def test_check_children_success(monkeypatch):
    calls = patch_allowed_child_structure(monkeypatch, "structures.patterns.triangle_base_structure", [])

    err, valid = base_instance(TriangleBaseStructure, DNextsEnumWaveType.TRIANGLE_CONTRACTING).check_children(
        make_wave(wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING, candidate_id=777)
    )

    assert err is None
    assert valid is True
    assert [call[0] for call in calls] == [DNextsEnumSubwaveLabel.WAVEB]
    assert {call[1] for call in calls} == {777}
