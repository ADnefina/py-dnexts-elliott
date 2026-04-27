import pytest

from dnextsutils.enums import DNextsEnumWaveType
from structures.patterns.zigzag_triple_structure import ZigzagTripleStructure

from helpers import make_payload, make_wave
from pattern_helpers import (
    assert_detect_builder_error,
    assert_detect_success,
    assert_detect_validation_empty,
    assert_rule_delegates,
    patch_allowed_child_structure,
    patch_rule_validator,
)


def test_check_rules_delegates_to_zigzag_double_and_triple_rules(monkeypatch):
    assert_rule_delegates(
        monkeypatch,
        ZigzagTripleStructure,
        DNextsEnumWaveType.ZIGZAG_TRIPLE,
        "structures.patterns.zigzag_triple_structure",
        ["ZigzagDoubleRule", "ZigzagTripleRule"],
    )


@pytest.mark.parametrize(
    ("rule_results", "expected_text"),
    [
        ([("double failed", False), (None, True)], "up_zigzag_double_valid_rules=False"),
        ([(None, True), ("triple failed", False)], "up_zigzag_triple_valid_rules=False"),
    ],
)
def test_check_rules_returns_error_when_any_rule_fails(monkeypatch, rule_results, expected_text):
    patch_rule_validator(monkeypatch, "structures.patterns.zigzag_triple_structure", rule_results)

    err, valid = ZigzagTripleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_TRIPLE)).check_rules(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_TRIPLE)
    )

    assert valid is False
    assert expected_text in err


def test_detect_waves_success_and_errors(monkeypatch):
    assert_detect_success(monkeypatch, ZigzagTripleStructure, DNextsEnumWaveType.ZIGZAG_TRIPLE, "build_corrective5_waves", {"wxyxxz_wave": True})
    assert_detect_builder_error(monkeypatch, ZigzagTripleStructure, DNextsEnumWaveType.ZIGZAG_TRIPLE, "build_corrective5_waves")
    assert_detect_validation_empty(monkeypatch, ZigzagTripleStructure, DNextsEnumWaveType.ZIGZAG_TRIPLE, "build_corrective5_waves")


def test_check_children_delegates_first_three_children(monkeypatch):
    calls = []
    monkeypatch.setattr(
        "structures.patterns.zigzag_triple_structure.ZigzagDoubleStructure.check_children",
        lambda self, elliott_wave: calls.append(elliott_wave.candidate_id) or (None, True),
    )
    patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_triple_structure", [(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.ZIGZAG])])

    assert ZigzagTripleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_TRIPLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_TRIPLE, candidate_id=654)
    ) == (None, True)
    assert calls == [654]


def test_check_children_rejects_invalid_first_three_children(monkeypatch):
    monkeypatch.setattr(
        "structures.patterns.zigzag_triple_structure.ZigzagDoubleStructure.check_children",
        lambda self, elliott_wave: ("delegate failed", False),
    )

    err, valid = ZigzagTripleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_TRIPLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_TRIPLE, candidate_id=656)
    )

    assert valid is False
    assert "invalid w-x-y" in err
    assert "delegate failed" in err


def test_check_children_preserves_truncated_failure_from_wxy_delegate(monkeypatch):
    monkeypatch.setattr(
        "structures.patterns.zigzag_triple_structure.ZigzagDoubleStructure.check_children",
        lambda self, elliott_wave: ("Wave C of Y cannot be a failure, truncated fifth wave", False),
    )

    err, valid = ZigzagTripleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_TRIPLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_TRIPLE, candidate_id=657)
    )

    assert valid is False
    assert "truncated fifth wave" in err


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([("bad XX", [])], "invalid waveXX"),
        ([(None, [DNextsEnumWaveType.FLAT]), ("bad Z", [])], "invalid waveZ"),
    ],
)
def test_check_children_rejects_invalid_late_children(monkeypatch, responses, expected_text):
    monkeypatch.setattr("structures.patterns.zigzag_triple_structure.ZigzagDoubleStructure.check_children", lambda self, elliott_wave: (None, True))
    patch_allowed_child_structure(monkeypatch, "structures.patterns.zigzag_triple_structure", responses)

    err, valid = ZigzagTripleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.ZIGZAG_TRIPLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.ZIGZAG_TRIPLE, candidate_id=655)
    )

    assert valid is False
    assert expected_text in err
