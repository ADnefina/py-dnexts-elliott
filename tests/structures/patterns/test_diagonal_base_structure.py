from enums.enum_subwave_label import EnumSubwaveLabel
from enums.enum_wave_type import EnumWaveType
from structures.patterns.diagonal_base_structure import DiagonalBaseStructure

from helpers import make_wave
from pattern_helpers import (
    FakeDiagonalGeometryChecker,
    assert_detect_builder_error,
    assert_detect_success,
    assert_detect_validation_empty,
    assert_rule_delegates,
    base_instance,
    patch_allowed_child_structure,
)


def test_check_rules_delegates_to_diagonal_base_rule(monkeypatch):
    assert_rule_delegates(
        monkeypatch,
        DiagonalBaseStructure,
        EnumWaveType.DIAGONAL_LEADING,
        "structures.patterns.diagonal_base_structure",
        ["DiagonalBaseRule"],
        instance_factory=base_instance,
    )


def test_detect_waves_success_and_errors(monkeypatch):
    assert_detect_success(
        monkeypatch,
        DiagonalBaseStructure,
        EnumWaveType.DIAGONAL_LEADING,
        "build_motive_waves",
        instance_factory=base_instance,
    )
    assert_detect_builder_error(
        monkeypatch,
        DiagonalBaseStructure,
        EnumWaveType.DIAGONAL_LEADING,
        "build_motive_waves",
        instance_factory=base_instance,
    )
    assert_detect_validation_empty(
        monkeypatch,
        DiagonalBaseStructure,
        EnumWaveType.DIAGONAL_LEADING,
        "build_motive_waves",
        instance_factory=base_instance,
    )


def test_check_geometries_success_and_each_failure(monkeypatch):
    monkeypatch.setattr(
        "structures.patterns.diagonal_base_structure.DiagonalGeometryChecker",
        FakeDiagonalGeometryChecker,
    )
    structure = base_instance(DiagonalBaseStructure, EnumWaveType.DIAGONAL_LEADING)
    wave = make_wave(wave_type=EnumWaveType.DIAGONAL_LEADING)

    FakeDiagonalGeometryChecker.responses = {
        "check_diagonals_within_channel": True,
        "check_channel_lines_converge": True,
        "check_intersection_beyond_pattern": True,
    }
    assert structure.check_geometries(wave) == (None, True)

    for key in FakeDiagonalGeometryChecker.responses:
        FakeDiagonalGeometryChecker.responses = {
            "check_diagonals_within_channel": True,
            "check_channel_lines_converge": True,
            "check_intersection_beyond_pattern": True,
        }
        FakeDiagonalGeometryChecker.responses[key] = False

        err, valid = structure.check_geometries(wave)

        assert valid is False
        assert key in err


def test_check_children_passes_expected_labels_and_parent_candidate_id(monkeypatch):
    calls = patch_allowed_child_structure(
        monkeypatch,
        "structures.patterns.diagonal_base_structure",
        [
            (None, [EnumWaveType.FLAT]),
            (None, [EnumWaveType.FLAT]),
            (None, [EnumWaveType.DIAGONAL_LEADING]),
            ("not ending", []),
        ],
    )

    err, valid = base_instance(DiagonalBaseStructure, EnumWaveType.DIAGONAL_LEADING).check_children(
        make_wave(wave_type=EnumWaveType.DIAGONAL_LEADING, candidate_id=123)
    )

    assert err is None
    assert valid is True
    assert [call[0] for call in calls] == [
        EnumSubwaveLabel.WAVE2,
        EnumSubwaveLabel.WAVE4,
        EnumSubwaveLabel.WAVE1,
        EnumSubwaveLabel.WAVE5,
    ]
    assert {call[1] for call in calls} == {123}


def test_check_children_rejects_leading_diagonal_wave1_with_ending_diagonal_wave5(monkeypatch):
    patch_allowed_child_structure(
        monkeypatch,
        "structures.patterns.diagonal_base_structure",
        [
            (None, [EnumWaveType.FLAT]),
            (None, [EnumWaveType.FLAT]),
            (None, [EnumWaveType.DIAGONAL_LEADING]),
            (None, [EnumWaveType.DIAGONAL_ENDING]),
        ],
    )

    err, valid = base_instance(DiagonalBaseStructure, EnumWaveType.DIAGONAL_LEADING).check_children(
        make_wave(wave_type=EnumWaveType.DIAGONAL_LEADING, candidate_id=123)
    )

    assert valid is False
    assert "invalid wave5" in err
