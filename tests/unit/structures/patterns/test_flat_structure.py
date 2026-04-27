import pytest

from dnextsutils.enums import DNextsEnumSubwaveLabel, DNextsEnumWaveType
from structures.patterns.flat_structure import FlatStructure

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


def test_check_rules_delegates_to_flat_rule(monkeypatch):
    assert_rule_delegates(monkeypatch, FlatStructure, DNextsEnumWaveType.FLAT, "structures.patterns.flat_structure", ["FlatRule"])


def test_detect_waves_success_and_errors(monkeypatch):
    assert_detect_success(monkeypatch, FlatStructure, DNextsEnumWaveType.FLAT, "build_corrective3_waves")
    assert_detect_builder_error(monkeypatch, FlatStructure, DNextsEnumWaveType.FLAT, "build_corrective3_waves")
    assert_detect_validation_empty(monkeypatch, FlatStructure, DNextsEnumWaveType.FLAT, "build_corrective3_waves")


def test_check_children_success(monkeypatch):
    detect_calls = patch_detect_allowed_child_structures(monkeypatch, "structures.patterns.flat_structure", [])
    calls = patch_allowed_child_structure(monkeypatch, "structures.patterns.flat_structure", [])

    err, valid = FlatStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.FLAT)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.FLAT, candidate_id=555, subwave_count=3)
    )

    assert err is None
    assert valid is True
    assert [call[0] for call in detect_calls] == [DNextsEnumSubwaveLabel.WAVEA, DNextsEnumSubwaveLabel.WAVEC]
    assert [call[0] for call in calls] == [DNextsEnumSubwaveLabel.WAVEB]


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([("bad A", [])], "invalid waveA"),
        ([(None, [DNextsEnumWaveType.FLAT]), ("bad B", [])], "invalid waveB"),
        ([(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT]), ("bad C", [])], "invalid waveC"),
    ],
)
def test_check_children_returns_error_on_first_invalid_child(monkeypatch, responses, expected_text):
    if expected_text == "invalid waveA":
        patch_detect_allowed_child_structures(monkeypatch, "structures.patterns.flat_structure", [responses[0]])
        patch_allowed_child_structure(monkeypatch, "structures.patterns.flat_structure", [])
    elif expected_text == "invalid waveB":
        patch_detect_allowed_child_structures(
            monkeypatch,
            "structures.patterns.flat_structure",
            [(None, [DNextsEnumWaveType.FLAT], make_child_matches(DNextsEnumWaveType.FLAT))],
        )
        patch_allowed_child_structure(monkeypatch, "structures.patterns.flat_structure", [responses[1]])
    else:
        patch_detect_allowed_child_structures(
            monkeypatch,
            "structures.patterns.flat_structure",
            [
                (None, [DNextsEnumWaveType.FLAT], make_child_matches(DNextsEnumWaveType.FLAT)),
                responses[2],
            ],
        )
        patch_allowed_child_structure(monkeypatch, "structures.patterns.flat_structure", [(None, [DNextsEnumWaveType.FLAT])])

    err, valid = FlatStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.FLAT)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.FLAT, candidate_id=555, subwave_count=3)
    )

    assert valid is False
    assert expected_text in err


def test_check_children_rejects_back_to_back_failures(monkeypatch):
    patch_detect_allowed_child_structures(
        monkeypatch,
        "structures.patterns.flat_structure",
        [
            (None, [DNextsEnumWaveType.ZIGZAG], make_child_matches(DNextsEnumWaveType.ZIGZAG, truncated=True)),
            (None, [DNextsEnumWaveType.IMPULSE], make_child_matches(DNextsEnumWaveType.IMPULSE, truncated=True)),
        ],
    )
    patch_allowed_child_structure(monkeypatch, "structures.patterns.flat_structure", [(None, [DNextsEnumWaveType.FLAT])])

    err, valid = FlatStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.FLAT)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.FLAT, candidate_id=556, subwave_count=3)
    )

    assert valid is False
    assert "back to back failures are not allowed" in err


def test_check_children_allows_when_only_one_side_is_truncated(monkeypatch):
    patch_detect_allowed_child_structures(
        monkeypatch,
        "structures.patterns.flat_structure",
        [
            (None, [DNextsEnumWaveType.ZIGZAG], make_child_matches(DNextsEnumWaveType.ZIGZAG, truncated=True)),
            (None, [DNextsEnumWaveType.IMPULSE], make_child_matches(DNextsEnumWaveType.IMPULSE, truncated=False)),
        ],
    )
    patch_allowed_child_structure(monkeypatch, "structures.patterns.flat_structure", [(None, [DNextsEnumWaveType.FLAT])])

    err, valid = FlatStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.FLAT)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.FLAT, candidate_id=557, subwave_count=3)
    )

    assert err is None
    assert valid is True
