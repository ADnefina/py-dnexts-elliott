import pytest

from enums.enum_subwave_label import EnumSubwaveLabel
from enums.enum_wave_type import EnumWaveType
from structures.patterns.zigzag_structure import ZigzagStructure

from helpers import make_payload, make_wave
from pattern_helpers import (
    assert_detect_builder_error,
    assert_detect_success,
    assert_detect_validation_empty,
    assert_rule_delegates,
    patch_allowed_child_structure,
)


def test_check_rules_delegates_to_zigzag_rule(monkeypatch):
    assert_rule_delegates(monkeypatch, ZigzagStructure, EnumWaveType.ZIGZAG, "structures.patterns.zigzag_structure", ["ZigzagRule"])


def test_detect_waves_success_and_errors(monkeypatch):
    assert_detect_success(monkeypatch, ZigzagStructure, EnumWaveType.ZIGZAG, "build_corrective3_waves")
    assert_detect_builder_error(monkeypatch, ZigzagStructure, EnumWaveType.ZIGZAG, "build_corrective3_waves")
    assert_detect_validation_empty(monkeypatch, ZigzagStructure, EnumWaveType.ZIGZAG, "build_corrective3_waves")


def test_check_children_success(monkeypatch):
    calls = patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_structure", [])

    err, valid = ZigzagStructure(job_payload=make_payload(wave_type=EnumWaveType.ZIGZAG)).check_children(
        make_wave(wave_type=EnumWaveType.ZIGZAG, candidate_id=888, subwave_count=3)
    )

    assert err is None
    assert valid is True
    assert [call[0] for call in calls] == [EnumSubwaveLabel.WAVEA, EnumSubwaveLabel.WAVEB, EnumSubwaveLabel.WAVEC]


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([("bad A", [])], "invalid waveA"),
        ([(None, [EnumWaveType.IMPULSE]), ("bad B", [])], "invalid waveB"),
        ([(None, [EnumWaveType.IMPULSE]), (None, [EnumWaveType.FLAT]), ("bad C", [])], "invalid waveC"),
    ],
)
def test_check_children_rejects_invalid_required_children(monkeypatch, responses, expected_text):
    patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_structure", responses)

    err, valid = ZigzagStructure(job_payload=make_payload(wave_type=EnumWaveType.ZIGZAG)).check_children(
        make_wave(wave_type=EnumWaveType.ZIGZAG, candidate_id=889, subwave_count=3)
    )

    assert valid is False
    assert expected_text in err


def test_check_children_rejects_leading_diagonal_a_with_ending_diagonal_c(monkeypatch):
    patch_allowed_child_structure(
        monkeypatch,
        "structures.patterns.zigzag_structure",
        [(None, [EnumWaveType.DIAGONAL_LEADING]), (None, [EnumWaveType.FLAT]), (None, [EnumWaveType.DIAGONAL_ENDING])],
    )

    err, valid = ZigzagStructure(job_payload=make_payload(wave_type=EnumWaveType.ZIGZAG)).check_children(
        make_wave(wave_type=EnumWaveType.ZIGZAG, candidate_id=888, subwave_count=3)
    )

    assert valid is False
    assert "invalid waveC" in err
