import pytest

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from structures.patterns.zigzag_structure import ZigzagStructure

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


def test_check_rules_delegates_to_zigzag_rule(monkeypatch):
    assert_rule_delegates(monkeypatch, ZigzagStructure, DNextsEnumWaveType.ZIGZAG, "structures.patterns.zigzag_structure", ["ZigzagRule"])


def test_detect_waves_success_and_errors(monkeypatch):
    assert_detect_success(monkeypatch, ZigzagStructure, DNextsEnumWaveType.ZIGZAG, "build_corrective3_waves")
    assert_detect_builder_error(monkeypatch, ZigzagStructure, DNextsEnumWaveType.ZIGZAG, "build_corrective3_waves")
    assert_detect_validation_empty(monkeypatch, ZigzagStructure, DNextsEnumWaveType.ZIGZAG, "build_corrective3_waves")


def test_check_children_success(monkeypatch):
    detect_calls = patch_detect_allowed_child_structures(monkeypatch, "structures.patterns.zigzag_structure", [])
    calls = patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_structure", [])

    err, valid = ZigzagStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG, candidate_id=888, subwave_count=3)
    )

    assert err is None
    assert valid is True
    assert [call[0] for call in detect_calls] == [DNextsEnumSubwaveLabel.WAVEA, DNextsEnumSubwaveLabel.WAVEC]
    assert [call[0] for call in calls] == [DNextsEnumSubwaveLabel.WAVEB]


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([("bad A", [])], "invalid waveA"),
        ([(None, [DNextsEnumWaveType.IMPULSE]), ("bad B", [])], "invalid waveB"),
        ([(None, [DNextsEnumWaveType.IMPULSE]), (None, [DNextsEnumWaveType.FLAT]), ("bad C", [])], "invalid waveC"),
    ],
)
def test_check_children_rejects_invalid_required_children(monkeypatch, responses, expected_text):
    if expected_text == "invalid waveA":
        patch_detect_allowed_child_structures(monkeypatch, "structures.patterns.zigzag_structure", [responses[0]])
        patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_structure", [])
    elif expected_text == "invalid waveB":
        patch_detect_allowed_child_structures(
            monkeypatch,
            "structures.patterns.zigzag_structure",
            [(None, [DNextsEnumWaveType.IMPULSE], make_child_matches(DNextsEnumWaveType.IMPULSE))],
        )
        patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_structure", [responses[1]])
    else:
        patch_detect_allowed_child_structures(
            monkeypatch,
            "structures.patterns.zigzag_structure",
            [
                (None, [DNextsEnumWaveType.IMPULSE], make_child_matches(DNextsEnumWaveType.IMPULSE)),
                responses[2],
            ],
        )
        patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_structure", [(None, [DNextsEnumWaveType.FLAT])])

    err, valid = ZigzagStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG, candidate_id=889, subwave_count=3)
    )

    assert valid is False
    assert expected_text in err


def test_check_children_rejects_leading_diagonal_a_with_ending_diagonal_c(monkeypatch):
    patch_detect_allowed_child_structures(
        monkeypatch,
        "structures.patterns.zigzag_structure",
        [
            (None, [DNextsEnumWaveType.DIAGONAL_LEADING], make_child_matches(DNextsEnumWaveType.DIAGONAL_LEADING)),
            (None, [DNextsEnumWaveType.DIAGONAL_ENDING], make_child_matches(DNextsEnumWaveType.DIAGONAL_ENDING)),
        ],
    )
    patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_structure", [(None, [DNextsEnumWaveType.FLAT])])

    err, valid = ZigzagStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG, candidate_id=888, subwave_count=3)
    )

    assert valid is False
    assert "invalid waveC" in err


def test_check_children_rejects_when_both_wave_a_and_c_are_truncated(monkeypatch):
    patch_detect_allowed_child_structures(
        monkeypatch,
        "structures.patterns.zigzag_structure",
        [
            (None, [DNextsEnumWaveType.IMPULSE], make_child_matches(DNextsEnumWaveType.IMPULSE, truncated=True)),
            (None, [DNextsEnumWaveType.IMPULSE], make_child_matches(DNextsEnumWaveType.IMPULSE, truncated=True)),
        ],
    )
    patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_structure", [(None, [DNextsEnumWaveType.FLAT])])

    err, valid = ZigzagStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG, candidate_id=890, subwave_count=3)
    )

    assert valid is False
    assert "both Wave 5 of A and Wave 5 of C are failures" in err


def test_check_children_allows_single_truncated_wave_when_other_side_is_full(monkeypatch):
    patch_detect_allowed_child_structures(
        monkeypatch,
        "structures.patterns.zigzag_structure",
        [
            (None, [DNextsEnumWaveType.IMPULSE], make_child_matches(DNextsEnumWaveType.IMPULSE, truncated=True)),
            (None, [DNextsEnumWaveType.IMPULSE], make_child_matches(DNextsEnumWaveType.IMPULSE, truncated=False)),
        ],
    )
    patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_structure", [(None, [DNextsEnumWaveType.FLAT])])

    err, valid = ZigzagStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG, candidate_id=891, subwave_count=3)
    )

    assert err is None
    assert valid is True
