import pytest

from enums.enum_wave_type import EnumWaveType
from structures.patterns.flat_structure import FlatStructure

from helpers import make_payload, make_wave
from pattern_helpers import (
    assert_detect_builder_error,
    assert_detect_success,
    assert_detect_validation_empty,
    assert_rule_delegates,
    patch_allowed_child_structure,
)


def test_check_rules_delegates_to_flat_rule(monkeypatch):
    assert_rule_delegates(monkeypatch, FlatStructure, EnumWaveType.FLAT, "structures.patterns.flat_structure", ["FlatRule"])


def test_detect_waves_success_and_errors(monkeypatch):
    assert_detect_success(monkeypatch, FlatStructure, EnumWaveType.FLAT, "build_corrective3_waves")
    assert_detect_builder_error(monkeypatch, FlatStructure, EnumWaveType.FLAT, "build_corrective3_waves")
    assert_detect_validation_empty(monkeypatch, FlatStructure, EnumWaveType.FLAT, "build_corrective3_waves")


def test_check_children_success(monkeypatch):
    patch_allowed_child_structure(monkeypatch, "structures.patterns.flat_structure", [])

    err, valid = FlatStructure(job_payload=make_payload(wave_type=EnumWaveType.FLAT)).check_children(
        make_wave(wave_type=EnumWaveType.FLAT, candidate_id=555, subwave_count=3)
    )

    assert err is None
    assert valid is True


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([("bad A", [])], "invalid waveA"),
        ([(None, [EnumWaveType.FLAT]), ("bad B", [])], "invalid waveB"),
        ([(None, [EnumWaveType.FLAT]), (None, [EnumWaveType.FLAT]), ("bad C", [])], "invalid waveC"),
    ],
)
def test_check_children_returns_error_on_first_invalid_child(monkeypatch, responses, expected_text):
    patch_allowed_child_structure(monkeypatch, "structures.patterns.flat_structure", responses)

    err, valid = FlatStructure(job_payload=make_payload(wave_type=EnumWaveType.FLAT)).check_children(
        make_wave(wave_type=EnumWaveType.FLAT, candidate_id=555, subwave_count=3)
    )

    assert valid is False
    assert expected_text in err
