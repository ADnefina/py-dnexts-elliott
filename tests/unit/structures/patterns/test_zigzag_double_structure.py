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
    make_child_matches,
    patch_detect_allowed_child_structures,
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
    detect_calls = patch_detect_allowed_child_structures(monkeypatch, "structures.patterns.zigzag_double_structure", [])
    calls = patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_double_structure", [])

    err, valid = ZigzagDoubleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE, candidate_id=777, subwave_count=3)
    )

    assert err is None
    assert valid is True
    assert [call[0] for call in detect_calls] == [DNextsEnumSubwaveLabel.WAVEW, DNextsEnumSubwaveLabel.WAVEY]
    assert [call[0] for call in calls] == [DNextsEnumSubwaveLabel.WAVEX]


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([("bad W", [])], "invalid waveW"),
        ([(None, [DNextsEnumWaveType.ZIGZAG]), ("bad X", [])], "invalid waveX"),
        ([(None, [DNextsEnumWaveType.ZIGZAG]), (None, [DNextsEnumWaveType.FLAT]), ("bad Y", [])], "invalid waveY"),
    ],
)
def test_check_children_rejects_invalid_required_children(monkeypatch, responses, expected_text):
    if expected_text == "invalid waveW":
        patch_detect_allowed_child_structures(monkeypatch, "structures.patterns.zigzag_double_structure", [responses[0]])
        patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_double_structure", [])
    elif expected_text == "invalid waveX":
        patch_detect_allowed_child_structures(
            monkeypatch,
            "structures.patterns.zigzag_double_structure",
            [(None, [DNextsEnumWaveType.ZIGZAG], make_child_matches(DNextsEnumWaveType.ZIGZAG))],
        )
        patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_double_structure", [responses[1]])
    else:
        patch_detect_allowed_child_structures(
            monkeypatch,
            "structures.patterns.zigzag_double_structure",
            [
                (None, [DNextsEnumWaveType.ZIGZAG], make_child_matches(DNextsEnumWaveType.ZIGZAG)),
                responses[2],
            ],
        )
        patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_double_structure", [(None, [DNextsEnumWaveType.FLAT])])

    err, valid = ZigzagDoubleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE, candidate_id=555, subwave_count=3)
    )

    assert valid is False
    assert expected_text in err


def test_check_children_rejects_truncated_wave_w(monkeypatch):
    patch_detect_allowed_child_structures(
        monkeypatch,
        "structures.patterns.zigzag_double_structure",
        [(None, [DNextsEnumWaveType.ZIGZAG], make_child_matches(DNextsEnumWaveType.ZIGZAG, truncated=True))],
    )
    patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_double_structure", [])

    err, valid = ZigzagDoubleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE, candidate_id=556, subwave_count=3)
    )

    assert valid is False
    assert "Wave C of W cannot be a failure" in err


def test_check_children_rejects_truncated_wave_y(monkeypatch):
    patch_detect_allowed_child_structures(
        monkeypatch,
        "structures.patterns.zigzag_double_structure",
        [
            (None, [DNextsEnumWaveType.ZIGZAG], make_child_matches(DNextsEnumWaveType.ZIGZAG)),
            (None, [DNextsEnumWaveType.ZIGZAG], make_child_matches(DNextsEnumWaveType.ZIGZAG, truncated=True)),
        ],
    )
    patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_double_structure", [(None, [DNextsEnumWaveType.FLAT])])

    err, valid = ZigzagDoubleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_DOUBLE, candidate_id=557, subwave_count=3)
    )

    assert valid is False
    assert "Wave C of Y cannot be a failure" in err
