import pytest

from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveType
from structures.patterns.sideways_double_structure import SidewaysDoubleStructure

from helpers import make_payload, make_wave
from pattern_helpers import (
    assert_detect_builder_error,
    assert_detect_success,
    assert_detect_validation_empty,
    assert_rule_delegates,
    patch_allowed_child_structure,
)


def test_check_rules_delegates_to_sideways_double_rule(monkeypatch):
    assert_rule_delegates(
        monkeypatch,
        SidewaysDoubleStructure,
        DNextsEnumWaveType.SIDEWAYS_DOUBLE,
        "structures.patterns.sideways_double_structure",
        ["SidewaysDoubleRule"],
    )


def test_detect_waves_success_and_errors(monkeypatch):
    assert_detect_success(monkeypatch, SidewaysDoubleStructure, DNextsEnumWaveType.SIDEWAYS_DOUBLE, "build_corrective3_waves", {"wxy_wave": True})
    assert_detect_builder_error(monkeypatch, SidewaysDoubleStructure, DNextsEnumWaveType.SIDEWAYS_DOUBLE, "build_corrective3_waves")
    assert_detect_validation_empty(monkeypatch, SidewaysDoubleStructure, DNextsEnumWaveType.SIDEWAYS_DOUBLE, "build_corrective3_waves")


def test_check_children_success(monkeypatch):
    calls = patch_allowed_child_structure(monkeypatch, "structures.patterns.sideways_double_structure", [])

    err, valid = SidewaysDoubleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE, candidate_id=1000, subwave_count=3)
    )

    assert err is None
    assert valid is True
    assert [call[0] for call in calls] == [DNextsEnumSubwaveLabel.WAVEW, DNextsEnumSubwaveLabel.WAVEX, DNextsEnumSubwaveLabel.WAVEY, DNextsEnumSubwaveLabel.WAVEY]


@pytest.mark.parametrize(
    ("responses", "expected_text"),
    [
        ([("bad W", [])], "invalid waveW"),
        ([(None, [DNextsEnumWaveType.FLAT]), ("bad X", [])], "invalid waveX"),
        ([(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT]), ("bad Y", [])], "invalid waveY"),
    ],
)
def test_check_children_rejects_invalid_required_children(monkeypatch, responses, expected_text):
    patch_allowed_child_structure(monkeypatch, "structures.patterns.sideways_double_structure", responses)

    err, valid = SidewaysDoubleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE)).check_children(
        make_wave(wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE, candidate_id=1000, subwave_count=3)
    )

    assert valid is False
    assert expected_text in err


def test_check_children_rejects_short_non_triangle_wave_y(monkeypatch):
    patch_allowed_child_structure(
        monkeypatch,
        "structures.patterns.sideways_double_structure",
        [(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT]), ("not triangle", [])],
    )
    wave = make_wave(
        wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE,
        candidate_id=999,
        subwave_count=3,
        gross_movements=[10.0, 20.0, 5.0],
    )

    err, valid = SidewaysDoubleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE)).check_children(wave)

    assert valid is False
    assert "waveY_gross_price_movement" in err


def test_check_children_allows_short_triangle_wave_y(monkeypatch):
    patch_allowed_child_structure(
        monkeypatch,
        "structures.patterns.sideways_double_structure",
        [(None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.FLAT]), (None, [DNextsEnumWaveType.TRIANGLE_CONTRACTING])],
    )
    wave = make_wave(
        wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE,
        candidate_id=1001,
        subwave_count=3,
        gross_movements=[10.0, 20.0, 5.0],
    )

    err, valid = SidewaysDoubleStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.SIDEWAYS_DOUBLE)).check_children(wave)

    assert err is None
    assert valid is True
