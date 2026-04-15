import pytest

from enums.enum_subwave_label import EnumSubwaveLabel
from enums.enum_wave_type import EnumWaveType
from structures.patterns.triangle_base_structure import TriangleBaseStructure
from structures.patterns.triangle_contracting_structure import TriangleContractingStructure

from helpers import make_payload, make_wave
from pattern_helpers import assert_derived_detect_success, assert_derived_detect_super_error, assert_rule_delegates, patch_allowed_child_structure, patch_rule_validator


def test_check_rules_delegates_to_triangle_contracting_rule(monkeypatch):
    assert_rule_delegates(
        monkeypatch,
        TriangleContractingStructure,
        EnumWaveType.TRIANGLE_CONTRACTING,
        "structures.patterns.triangle_contracting_structure",
        ["TriangleBaseRule", "TriangleContractingRule"],
    )


def test_check_rules_rejects_when_triangle_base_rule_fails(monkeypatch):
    patch_rule_validator(
        monkeypatch,
        "structures.patterns.triangle_contracting_structure",
        [("base failed", False), (None, True)],
    )

    err, valid = TriangleContractingStructure(job_payload=make_payload(wave_type=EnumWaveType.TRIANGLE_CONTRACTING)).check_rules(
        make_wave(wave_type=EnumWaveType.TRIANGLE_CONTRACTING)
    )

    assert valid is False
    assert err == "base failed"


def test_detect_waves_revalidates_super_result(monkeypatch):
    assert_derived_detect_success(monkeypatch, TriangleContractingStructure, TriangleBaseStructure, EnumWaveType.TRIANGLE_CONTRACTING)


def test_detect_waves_returns_super_error(monkeypatch):
    assert_derived_detect_super_error(monkeypatch, TriangleContractingStructure, TriangleBaseStructure, EnumWaveType.TRIANGLE_CONTRACTING)


def test_check_children_success(monkeypatch):
    calls = patch_allowed_child_structure(monkeypatch, "structures.patterns.triangle_contracting_structure", [])

    err, valid = TriangleContractingStructure(job_payload=make_payload(wave_type=EnumWaveType.TRIANGLE_CONTRACTING)).check_children(
        make_wave(wave_type=EnumWaveType.TRIANGLE_CONTRACTING, candidate_id=777)
    )

    assert err is None
    assert valid is True
    assert [call[0] for call in calls] == [EnumSubwaveLabel.WAVEA, EnumSubwaveLabel.WAVEC, EnumSubwaveLabel.WAVED, EnumSubwaveLabel.WAVEE]


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([(None, [EnumWaveType.FLAT]), ("bad C", [])], "invalid waveC"),
        ([(None, [EnumWaveType.FLAT]), (None, [EnumWaveType.ZIGZAG]), ("bad D", [])], "invalid waveD"),
        ([(None, [EnumWaveType.FLAT]), (None, [EnumWaveType.ZIGZAG]), (None, [EnumWaveType.FLAT]), ("bad E", [])], "invalid waveE"),
    ],
)
def test_check_children_returns_error_on_first_invalid_child(monkeypatch, responses, expected_text):
    patch_allowed_child_structure(monkeypatch, "structures.patterns.triangle_contracting_structure", responses)

    err, valid = TriangleContractingStructure(job_payload=make_payload(wave_type=EnumWaveType.TRIANGLE_CONTRACTING)).check_children(
        make_wave(wave_type=EnumWaveType.TRIANGLE_CONTRACTING, candidate_id=555)
    )

    assert valid is False
    assert expected_text in err
