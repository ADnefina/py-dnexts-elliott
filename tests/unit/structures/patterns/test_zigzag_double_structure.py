import pytest

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from structures.patterns.zigzag_double_structure import ZigzagDoubleStructure

from helpers import make_payload, make_wave
from pattern_helpers import (
    assert_detect_builder_error,
    assert_detect_success,
    assert_detect_validation_empty,
    assert_rule_delegates,
    patch_allowed_child_structure,
)


def test_check_rules_delegates_to_zigzag_double_rule(monkeypatch):
    assert_rule_delegates(
        monkeypatch,
        ZigzagDoubleStructure,
        DNextsEnumWaveType.ZIGZAG_DOUBLE,
        "structures.patterns.zigzag_double_structure",
        ["ZigzagDoubleRule"],
    )


def test_detect_waves_success_and_errors(monkeypatch):
    assert_detect_success(monkeypatch, ZigzagDoubleStructure, DNextsEnumWaveType.ZIGZAG_DOUBLE, "build_corrective3_waves", {"wxy_wave": True})
    assert_detect_builder_error(monkeypatch, ZigzagDoubleStructure, DNextsEnumWaveType.ZIGZAG_DOUBLE, "build_corrective3_waves")
    assert_detect_validation_empty(monkeypatch, ZigzagDoubleStructure, DNextsEnumWaveType.ZIGZAG_DOUBLE, "build_corrective3_waves")


def test_check_children_success(monkeypatch):
    calls = patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_double_structure", [])

    err, valid = ZigzagDoubleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE, candidate_id=777, subwave_count=3)
    )

    assert err is None
    assert valid is True
    assert [call[0] for call in calls] == [DNextsEnumSubwaveLabel.WAVEW, DNextsEnumSubwaveLabel.WAVEX, DNextsEnumSubwaveLabel.WAVEY]


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([("bad W", [])], "invalid waveW"),
        ([(None, [DNextsEnumWaveType.ZIGZAG]), ("bad X", [])], "invalid waveX"),
        ([(None, [DNextsEnumWaveType.ZIGZAG]), (None, [DNextsEnumWaveType.FLAT]), ("bad Y", [])], "invalid waveY"),
    ],
)
def test_check_children_rejects_invalid_required_children(monkeypatch, responses, expected_text):
    patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_double_structure", responses)

    err, valid = ZigzagDoubleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE, candidate_id=555, subwave_count=3)
    )

    assert valid is False
    assert expected_text in err
