import pytest

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from structures.patterns.triangle_base_structure import TriangleBaseStructure
from structures.patterns.triangle_expanding_structure import TriangleExpandingStructure

from helpers import make_payload, make_wave
from pattern_helpers import FakeTriangleGeometryChecker, assert_derived_detect_success, assert_derived_detect_super_error, assert_rule_delegates, base_instance, patch_allowed_child_structure, patch_rule_validator


def test_check_rules_delegates_to_triangle_expanding_rule(monkeypatch):
    assert_rule_delegates(
        monkeypatch,
        TriangleExpandingStructure,
        DNextsEnumWaveType.TRIANGLE_EXPANDING,
        "structures.patterns.triangle_expanding_structure",
        ["TriangleBaseRule", "TriangleExpandingRule"],
    )


def test_check_rules_rejects_when_triangle_base_rule_fails(monkeypatch):
    patch_rule_validator(
        monkeypatch,
        "structures.patterns.triangle_expanding_structure",
        [("base failed", False), (None, True)],
    )

    err, valid = TriangleExpandingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.TRIANGLE_EXPANDING)).check_rules(
        make_wave(wave_type=DNextsEnumWaveType.TRIANGLE_EXPANDING)
    )

    assert valid is False
    assert err == "base failed"


def test_detect_waves_revalidates_super_result(monkeypatch):
    assert_derived_detect_success(monkeypatch, TriangleExpandingStructure, TriangleBaseStructure, DNextsEnumWaveType.TRIANGLE_EXPANDING)


def test_detect_waves_returns_super_error(monkeypatch):
    assert_derived_detect_super_error(monkeypatch, TriangleExpandingStructure, TriangleBaseStructure, DNextsEnumWaveType.TRIANGLE_EXPANDING)


def test_check_geometries_rejects_expanding_specific_wave_a_failure(monkeypatch):
    monkeypatch.setattr("structures.patterns.triangle_base_structure.TriangleGeometryBaseCheckerV2", FakeTriangleGeometryChecker)
    FakeTriangleGeometryChecker.response = {
        "is_valid_channel": True,
        "is_all_waves_bcd_within_channel_tolerance": True,
        "is_wave_e_within_bd_channel_tolerance": True,
        "et_is_wave_a_within_ac_channel_tolerance": False,
        "is_valid_ct_et_intersections": True,
        "is_channel_intersection_within_future_limit": True,
    }

    err, valid = base_instance(TriangleBaseStructure, DNextsEnumWaveType.TRIANGLE_EXPANDING).check_geometries(
        make_wave(wave_type=DNextsEnumWaveType.TRIANGLE_EXPANDING)
    )

    assert valid is False
    assert "wave A breaks" in err


def test_check_children_success(monkeypatch):
    calls = patch_allowed_child_structure(monkeypatch, "structures.patterns.triangle_expanding_structure", [])

    err, valid = TriangleExpandingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.TRIANGLE_EXPANDING)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.TRIANGLE_EXPANDING, candidate_id=777)
    )

    assert err is None
    assert valid is True
    assert [call[0] for call in calls] == [DNextsEnumSubwaveLabel.WAVEA, DNextsEnumSubwaveLabel.WAVEC, DNextsEnumSubwaveLabel.WAVED, DNextsEnumSubwaveLabel.WAVEE]


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([(None, [DNextsEnumWaveType.ZIGZAG]), (None, [DNextsEnumWaveType.ZIGZAG]), ("bad D", [])], "invalid waveD"),
        ([(None, [DNextsEnumWaveType.ZIGZAG]), (None, [DNextsEnumWaveType.ZIGZAG]), (None, [DNextsEnumWaveType.FLAT]), ("bad E", [])], "invalid waveE"),
    ],
)
def test_check_children_returns_error_on_first_invalid_child(monkeypatch, responses, expected_text):
    patch_allowed_child_structure(monkeypatch, "structures.patterns.triangle_expanding_structure", responses)

    err, valid = TriangleExpandingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.TRIANGLE_EXPANDING)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.TRIANGLE_EXPANDING, candidate_id=555)
    )

    assert valid is False
    assert expected_text in err
