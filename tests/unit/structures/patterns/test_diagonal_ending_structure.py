import pytest

from dnextsutils.enums import DNextsEnumWaveType
from structures.patterns.diagonal_base_structure import DiagonalBaseStructure
from structures.patterns.diagonal_ending_structure import DiagonalEndingStructure

from helpers import make_payload, make_wave
from pattern_helpers import assert_derived_detect_success, assert_derived_detect_super_error, assert_rule_delegates, patch_allowed_child_structure, patch_rule_validator


def test_check_rules_delegates_to_diagonal_ending_rule(monkeypatch):
    assert_rule_delegates(
        monkeypatch,
        DiagonalEndingStructure,
        DNextsEnumWaveType.DIAGONAL_ENDING,
        "structures.patterns.diagonal_ending_structure",
        ["DiagonalBaseRule", "DiagonalEndingRule"],
    )


def test_check_rules_rejects_when_diagonal_base_rule_fails(monkeypatch):
    patch_rule_validator(
        monkeypatch,
        "structures.patterns.diagonal_ending_structure",
        [("base failed", False), (None, True)],
    )

    err, valid = DiagonalEndingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.DIAGONAL_ENDING)).check_rules(
        make_wave(wave_type=DNextsEnumWaveType.DIAGONAL_ENDING)
    )

    assert valid is False
    assert err == "base failed"


def test_detect_waves_revalidates_super_result(monkeypatch):
    assert_derived_detect_success(monkeypatch, DiagonalEndingStructure, DiagonalBaseStructure, DNextsEnumWaveType.DIAGONAL_ENDING)


def test_detect_waves_returns_super_error(monkeypatch):
    assert_derived_detect_super_error(monkeypatch, DiagonalEndingStructure, DiagonalBaseStructure, DNextsEnumWaveType.DIAGONAL_ENDING)


def test_check_children_success(monkeypatch):
    patch_allowed_child_structure(monkeypatch, "structures.patterns.diagonal_ending_structure", [])

    err, valid = DiagonalEndingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.DIAGONAL_ENDING)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.DIAGONAL_ENDING, candidate_id=555)
    )

    assert err is None
    assert valid is True


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([("bad 1", [])], "invalid wave1"),
        ([(None, [DNextsEnumWaveType.ZIGZAG]), ("bad 3", [])], "invalid wave3"),
        ([(None, [DNextsEnumWaveType.ZIGZAG]), (None, [DNextsEnumWaveType.ZIGZAG]), ("bad 5", [])], "invalid wave5"),
    ],
)
def test_check_children_returns_error_on_first_invalid_child(monkeypatch, responses, expected_text):
    patch_allowed_child_structure(monkeypatch, "structures.patterns.diagonal_ending_structure", responses)

    err, valid = DiagonalEndingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.DIAGONAL_ENDING)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.DIAGONAL_ENDING, candidate_id=555)
    )

    assert valid is False
    assert expected_text in err
