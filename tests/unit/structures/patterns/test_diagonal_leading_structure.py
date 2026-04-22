from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from structures.patterns.diagonal_base_structure import DiagonalBaseStructure
from structures.patterns.diagonal_leading_structure import DiagonalLeadingStructure

from helpers import make_payload, make_wave
from pattern_helpers import assert_derived_detect_success, assert_derived_detect_super_error, assert_rule_delegates, child_wave_set, patch_rule_validator


def test_check_rules_delegates_to_diagonal_leading_rule(monkeypatch):
    assert_rule_delegates(
        monkeypatch,
        DiagonalLeadingStructure,
        DNextsEnumWaveType.DIAGONAL_LEADING,
        "structures.patterns.diagonal_leading_structure",
        ["DiagonalBaseRule", "DiagonalLeadingRule"],
    )


def test_check_rules_rejects_when_diagonal_base_rule_fails(monkeypatch):
    patch_rule_validator(
        monkeypatch,
        "structures.patterns.diagonal_leading_structure",
        [("base failed", False), (None, True)],
    )

    err, valid = DiagonalLeadingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING)).check_rules(
        make_wave(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING)
    )

    assert valid is False
    assert err == "base failed"


def test_detect_waves_revalidates_super_result(monkeypatch):
    assert_derived_detect_success(monkeypatch, DiagonalLeadingStructure, DiagonalBaseStructure, DNextsEnumWaveType.DIAGONAL_LEADING)


def test_detect_waves_returns_super_error(monkeypatch):
    assert_derived_detect_super_error(monkeypatch, DiagonalLeadingStructure, DiagonalBaseStructure, DNextsEnumWaveType.DIAGONAL_LEADING)


def test_check_children_allows_wave1_leading_fallback(monkeypatch):
    calls = []

    def fake_impulse_detect(self):
        calls.append(("impulse", self.job_payload.child_label, self.job_payload.parent_candidate_id))
        if self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVE1:
            return "wave1 not impulse", None
        return None, child_wave_set()

    def fake_leading_detect(self):
        calls.append(("leading", self.job_payload.child_label, self.job_payload.parent_candidate_id))
        return None, child_wave_set()

    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", fake_impulse_detect)
    monkeypatch.setattr("structures.patterns.diagonal_leading_structure.DiagonalLeadingStructure.detect", fake_leading_detect)
    monkeypatch.setattr("structures.patterns.diagonal_leading_structure.DiagonalEndingStructure.detect", lambda self: ("not ending", None))

    err, valid = DiagonalLeadingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING, candidate_id=556)
    )

    assert err is None
    assert valid is True
    assert ("leading", DNextsEnumSubwaveLabel.WAVE1, 556) in calls
    assert ("impulse", DNextsEnumSubwaveLabel.WAVE3, 556) in calls


def test_check_children_rejects_wave1_when_impulse_and_leading_fail(monkeypatch):
    def fake_impulse_detect(self):
        if self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVE1:
            return "wave1 not impulse", None
        return None, child_wave_set()

    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", fake_impulse_detect)
    monkeypatch.setattr("structures.patterns.diagonal_leading_structure.DiagonalLeadingStructure.detect", lambda self: ("wave1 not leading", None))

    err, valid = DiagonalLeadingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING, candidate_id=558)
    )

    assert valid is False
    assert "invalid Wave1" in err


def test_check_children_rejects_wave3_when_not_impulse(monkeypatch):
    def fake_impulse_detect(self):
        if self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVE3:
            return "wave3 not impulse", None
        return None, child_wave_set()

    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", fake_impulse_detect)
    monkeypatch.setattr("structures.patterns.diagonal_leading_structure.DiagonalLeadingStructure.detect", lambda self: (None, child_wave_set()))

    err, valid = DiagonalLeadingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING, candidate_id=557)
    )

    assert valid is False
    assert "invalid Wave3" in err


def test_check_children_rejects_wave5_when_impulse_and_ending_fail(monkeypatch):
    calls = []

    def fake_impulse_detect(self):
        calls.append(("impulse", self.job_payload.child_label, self.job_payload.parent_candidate_id))
        if self.job_payload.child_label == DNextsEnumSubwaveLabel.WAVE5:
            return "wave5 not impulse", None
        return None, child_wave_set()

    def fake_ending_detect(self):
        calls.append(("ending", self.job_payload.child_label, self.job_payload.parent_candidate_id))
        return "wave5 not ending", None

    monkeypatch.setattr("structures.patterns.impulse_structure.ImpulseStructure.detect", fake_impulse_detect)
    monkeypatch.setattr("structures.patterns.diagonal_leading_structure.DiagonalEndingStructure.detect", fake_ending_detect)

    err, valid = DiagonalLeadingStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.DIAGONAL_LEADING, candidate_id=559)
    )

    assert valid is False
    assert "invalid Wave5" in err
    assert ("impulse", DNextsEnumSubwaveLabel.WAVE5, 559) in calls
    assert ("ending", DNextsEnumSubwaveLabel.WAVE5, 559) in calls
