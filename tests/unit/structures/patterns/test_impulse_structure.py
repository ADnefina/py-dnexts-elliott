import pytest

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from structures.patterns.impulse_structure import ImpulseStructure

from helpers import make_payload, make_wave
from pattern_helpers import (
    assert_detect_builder_error,
    assert_detect_success,
    assert_detect_validation_empty,
    assert_rule_delegates,
    child_wave_set,
    patch_allowed_child_structure,
)


def test_check_rules_delegates_to_impulse_rule(monkeypatch):
    assert_rule_delegates(monkeypatch, ImpulseStructure, DNextsEnumWaveType.IMPULSE, "structures.patterns.impulse_structure", ["ImpulseRule"])


def test_detect_waves_success_and_errors(monkeypatch):
    assert_detect_success(monkeypatch, ImpulseStructure, DNextsEnumWaveType.IMPULSE, "build_motive_waves")
    assert_detect_builder_error(monkeypatch, ImpulseStructure, DNextsEnumWaveType.IMPULSE, "build_motive_waves")
    assert_detect_validation_empty(monkeypatch, ImpulseStructure, DNextsEnumWaveType.IMPULSE, "build_motive_waves")


def test_check_children_success_preserves_parent_candidate_id(monkeypatch):
    detect_calls = []

    def fake_impulse_detect(self):
        detect_calls.append(("impulse", self.job_payload.child_label, self.job_payload.parent_candidate_id))
        return None, child_wave_set()

    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", fake_impulse_detect)
    monkeypatch.setattr("structures.patterns.impulse_structure.DiagonalLeadingStructure.detect", lambda self: ("not leading", None))
    monkeypatch.setattr("structures.patterns.impulse_structure.DiagonalEndingStructure.detect", lambda self: ("not ending", None))
    monkeypatch.setattr(ImpulseStructure, "is_valid_subwave_relation", lambda self, parent_wave_gross_price_movement, verified_wave_set: True)
    calls = patch_allowed_child_structure(monkeypatch, "structures.patterns.impulse_structure", [(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT])])

    err, valid = ImpulseStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.IMPULSE)).check_children(
        make_wave(
            wave_type=DNextsEnumWaveType.IMPULSE,
            candidate_id=222,
            highs=[100.0, 101.0, 110.0, 103.0, 120.0],
            gross_movements=[10.0, 20.0, 30.0, 25.0, 20.0],
        )
    )

    assert err is None
    assert valid is True
    assert [call[1] for call in detect_calls] == [DNextsEnumSubwaveLabel.WAVE1, DNextsEnumSubwaveLabel.WAVE3, DNextsEnumSubwaveLabel.WAVE5]
    assert {call[2] for call in detect_calls} == {222}
    assert [call[0] for call in calls] == [DNextsEnumSubwaveLabel.WAVE2, DNextsEnumSubwaveLabel.WAVE4]


def test_check_children_rejects_invalid_wave2(monkeypatch):
    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", lambda self: (None, child_wave_set()))
    monkeypatch.setattr(ImpulseStructure, "is_valid_subwave_relation", lambda self, parent_wave_gross_price_movement, verified_wave_set: True)
    patch_allowed_child_structure(monkeypatch, "structures.patterns.impulse_structure", [("bad wave2", [])])

    err, valid = ImpulseStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.IMPULSE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.IMPULSE, candidate_id=333)
    )

    assert valid is False
    assert "invalid wave2" in err


@pytest.mark.parametrize(
    ("relation_results", "expected_text"),
    [
        ([False], "wave2_gross_price_mov_greater_than_wave1_child24=False"),
        ([True, False], "wave2_gross_price_mov_greater_than_wave3_child24=False"),
        ([True, True, False], "wave4_gross_price_mov_greater_than_wave3_child24=False"),
        ([True, True, True, False], "wave4_gross_price_mov_greater_than_wave5_child24=False"),
    ],
)
def test_check_children_rejects_invalid_subwave_relations(monkeypatch, relation_results, expected_text):
    relation_results = list(relation_results)
    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", lambda self: (None, child_wave_set()))
    patch_allowed_child_structure(monkeypatch, "structures.patterns.impulse_structure", [(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT])])
    monkeypatch.setattr(ImpulseStructure, "is_valid_subwave_relation", lambda self, parent_wave_gross_price_movement, verified_wave_set: relation_results.pop(0))

    err, valid = ImpulseStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.IMPULSE)).check_children(
        make_wave(
            wave_type=DNextsEnumWaveType.IMPULSE,
            candidate_id=334,
            highs=[100.0, 101.0, 110.0, 103.0, 120.0],
            gross_movements=[10.0, 20.0, 30.0, 25.0, 20.0],
        )
    )

    assert valid is False
    assert expected_text in err


def test_check_children_rejects_invalid_wave4(monkeypatch):
    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", lambda self: (None, child_wave_set()))
    monkeypatch.setattr(ImpulseStructure, "is_valid_subwave_relation", lambda self, parent_wave_gross_price_movement, verified_wave_set: True)
    patch_allowed_child_structure(monkeypatch, "structures.patterns.impulse_structure", [(None, [DNextsEnumWaveType.FLAT]), ("bad wave4", [])])

    err, valid = ImpulseStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.IMPULSE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.IMPULSE, candidate_id=335)
    )

    assert valid is False
    assert err == "bad wave4"


def test_check_children_marks_truncated_fifth_before_wave5_detection(monkeypatch):
    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", lambda self: (None, child_wave_set()))
    monkeypatch.setattr(ImpulseStructure, "is_valid_subwave_relation", lambda self, parent_wave_gross_price_movement, verified_wave_set: True)
    patch_allowed_child_structure(monkeypatch, "structures.patterns.impulse_structure", [(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT])])

    err, valid = ImpulseStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.IMPULSE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.IMPULSE, candidate_id=444, highs=[100.0, 101.0, 120.0, 103.0, 110.0])
    )

    assert valid is False
    assert "truncated fifth wave" in err


def test_check_children_rejects_wave5_when_it_must_be_impulse(monkeypatch):
    def fake_impulse_detect(self):
        if self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVE5:
            return "wave5 not impulse", None
        return None, child_wave_set()

    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", fake_impulse_detect)
    monkeypatch.setattr(ImpulseStructure, "is_valid_subwave_relation", lambda self, parent_wave_gross_price_movement, verified_wave_set: True)
    patch_allowed_child_structure(monkeypatch, "structures.patterns.impulse_structure", [(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT])])

    err, valid = ImpulseStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.IMPULSE)).check_children(
        make_wave(
            wave_type=DNextsEnumWaveType.IMPULSE,
            candidate_id=445,
            highs=[100.0, 101.0, 110.0, 103.0, 120.0],
            gross_movements=[10.0, 20.0, 30.0, 25.0, 40.0],
        )
    )

    assert valid is False
    assert "invalid Wave5" in err


def test_check_children_allows_wave5_ending_diagonal_fallback(monkeypatch):
    def fake_impulse_detect(self):
        if self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVE5:
            return "wave5 not impulse", None
        return None, child_wave_set()

    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", fake_impulse_detect)
    monkeypatch.setattr("structures.patterns.impulse_structure.DiagonalEndingStructure.detect", lambda self: (None, child_wave_set()))
    monkeypatch.setattr(ImpulseStructure, "is_valid_subwave_relation", lambda self, parent_wave_gross_price_movement, verified_wave_set: True)
    patch_allowed_child_structure(monkeypatch, "structures.patterns.impulse_structure", [(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT])])

    err, valid = ImpulseStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.IMPULSE)).check_children(
        make_wave(
            wave_type=DNextsEnumWaveType.IMPULSE,
            candidate_id=446,
            highs=[100.0, 101.0, 110.0, 103.0, 120.0],
            gross_movements=[10.0, 20.0, 30.0, 25.0, 20.0],
        )
    )

    assert err is None
    assert valid is True


def test_check_children_rejects_wave5_when_ending_fallback_fails(monkeypatch):
    def fake_impulse_detect(self):
        if self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVE5:
            return "wave5 not impulse", None
        return None, child_wave_set()

    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", fake_impulse_detect)
    monkeypatch.setattr("structures.patterns.impulse_structure.DiagonalEndingStructure.detect", lambda self: ("wave5 not ending", None))
    monkeypatch.setattr(ImpulseStructure, "is_valid_subwave_relation", lambda self, parent_wave_gross_price_movement, verified_wave_set: True)
    patch_allowed_child_structure(monkeypatch, "structures.patterns.impulse_structure", [(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT])])

    err, valid = ImpulseStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.IMPULSE)).check_children(
        make_wave(
            wave_type=DNextsEnumWaveType.IMPULSE,
            candidate_id=447,
            highs=[100.0, 101.0, 110.0, 103.0, 120.0],
            gross_movements=[10.0, 20.0, 30.0, 25.0, 20.0],
        )
    )

    assert valid is False
    assert "invalid Wave5" in err
