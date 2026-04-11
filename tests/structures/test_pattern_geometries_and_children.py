import pytest

from enums.enum_subwave_label import EnumSubwaveLabel
from enums.enum_wave_type import EnumWaveType
from structures.patterns.diagonal_base_structure import DiagonalBaseStructure
from structures.patterns.diagonal_ending_structure import DiagonalEndingStructure
from structures.patterns.flat_structure import FlatStructure
from structures.patterns.sideways_double_structure import SidewaysDoubleStructure
from structures.patterns.sideways_triple_structure import SidewaysTripleStructure
from structures.patterns.triangle_base_structure import TriangleBaseStructure
from structures.patterns.triangle_contracting_structure import TriangleContractingStructure
from structures.patterns.triangle_expanding_structure import TriangleExpandingStructure
from structures.patterns.zigzag_double_structure import ZigzagDoubleStructure
from structures.patterns.zigzag_structure import ZigzagStructure
from structures.patterns.zigzag_triple_structure import ZigzagTripleStructure

from helpers import make_payload, make_wave


def _base_instance(structure_cls, wave_type):
    structure = object.__new__(structure_cls)
    structure.job_payload = make_payload(wave_type=wave_type)
    return structure


class FakeDiagonalGeometryChecker:
    responses = {
        "check_diagonals_within_channel": True,
        "check_channel_lines_converge": True,
        "check_intersection_beyond_pattern": True,
    }

    def __init__(self, elliott_wave):
        self.elliott_wave = elliott_wave

    def check_diagonals_within_channel(self):
        return self.responses["check_diagonals_within_channel"]

    def check_channel_lines_converge(self):
        return self.responses["check_channel_lines_converge"]

    def check_intersection_beyond_pattern(self):
        return self.responses["check_intersection_beyond_pattern"]


class FakeTriangleGeometryChecker:
    response = {
        "is_valid_channel": True,
        "is_all_waves_bcd_within_channel_tolerance": True,
        "is_wave_e_within_bd_channel_tolerance": True,
        "et_is_wave_a_within_ac_channel_tolerance": True,
        "is_valid_ct_et_intersections": True,
        "is_channel_intersection_within_future_limit": True,
    }

    def __init__(self, elliott_wave):
        self.elliott_wave = elliott_wave

    def validate(self):
        return dict(self.response)


def test_diagonal_geometry_success_and_each_failure(monkeypatch):
    monkeypatch.setattr(
        "structures.patterns.diagonal_base_structure.DiagonalGeometryChecker",
        FakeDiagonalGeometryChecker,
    )
    structure = _base_instance(DiagonalBaseStructure, EnumWaveType.DIAGONAL_LEADING)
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


def test_triangle_geometry_success_and_expanding_specific_failure(monkeypatch):
    monkeypatch.setattr(
        "structures.patterns.triangle_base_structure.TriangleGeometryBaseCheckerV2",
        FakeTriangleGeometryChecker,
    )
    structure = _base_instance(TriangleBaseStructure, EnumWaveType.TRIANGLE_EXPANDING)
    wave = make_wave(wave_type=EnumWaveType.TRIANGLE_EXPANDING)

    FakeTriangleGeometryChecker.response = {
        "is_valid_channel": True,
        "is_all_waves_bcd_within_channel_tolerance": True,
        "is_wave_e_within_bd_channel_tolerance": True,
        "et_is_wave_a_within_ac_channel_tolerance": True,
        "is_valid_ct_et_intersections": True,
        "is_channel_intersection_within_future_limit": True,
    }
    assert structure.check_geometries(wave) == (None, True)

    FakeTriangleGeometryChecker.response["et_is_wave_a_within_ac_channel_tolerance"] = False
    err, valid = structure.check_geometries(wave)

    assert valid is False
    assert "wave A breaks" in err


def _patch_allowed_child_structure(monkeypatch, module_name, responses):
    calls = []

    def fake_any_allowed_child_structure(elliott_wave, job_payload, allowed_structures):
        calls.append((job_payload.child_label, job_payload.parent_candidate_id, list(allowed_structures)))
        response = responses.pop(0) if responses else (None, list(allowed_structures[:1]))
        return response

    monkeypatch.setattr(f"{module_name}.StructureUtil.any_allowed_child_structure", fake_any_allowed_child_structure)
    return calls


@pytest.mark.parametrize(
    ("structure_cls", "wave_type", "module_name", "expected_labels"),
    [
        (FlatStructure, EnumWaveType.FLAT, "structures.patterns.flat_structure", [EnumSubwaveLabel.WAVEA, EnumSubwaveLabel.WAVEB, EnumSubwaveLabel.WAVEC]),
        (DiagonalEndingStructure, EnumWaveType.DIAGONAL_ENDING, "structures.patterns.diagonal_ending_structure", [EnumSubwaveLabel.WAVE1, EnumSubwaveLabel.WAVE3, EnumSubwaveLabel.WAVE5]),
        (TriangleBaseStructure, EnumWaveType.TRIANGLE_CONTRACTING, "structures.patterns.triangle_base_structure", [EnumSubwaveLabel.WAVEB]),
        (
            TriangleContractingStructure,
            EnumWaveType.TRIANGLE_CONTRACTING,
            "structures.patterns.triangle_contracting_structure",
            [EnumSubwaveLabel.WAVEA, EnumSubwaveLabel.WAVEC, EnumSubwaveLabel.WAVED, EnumSubwaveLabel.WAVEE],
        ),
        (
            TriangleExpandingStructure,
            EnumWaveType.TRIANGLE_EXPANDING,
            "structures.patterns.triangle_expanding_structure",
            [EnumSubwaveLabel.WAVEA, EnumSubwaveLabel.WAVEC, EnumSubwaveLabel.WAVED, EnumSubwaveLabel.WAVEE],
        ),
        (
            ZigzagDoubleStructure,
            EnumWaveType.ZIGZAG_DOUBLE,
            "structures.patterns.zigzag_double_structure",
            [EnumSubwaveLabel.WAVEW, EnumSubwaveLabel.WAVEX, EnumSubwaveLabel.WAVEY],
        ),
    ],
)
def test_child_checks_pass_expected_labels_and_parent_candidate_id(
    monkeypatch, structure_cls, wave_type, module_name, expected_labels
):
    calls = _patch_allowed_child_structure(monkeypatch, module_name, [])
    wave = make_wave(wave_type=wave_type, candidate_id=777)

    if structure_cls in {DiagonalBaseStructure, TriangleBaseStructure}:
        structure = _base_instance(structure_cls, wave_type)
    else:
        structure = structure_cls(job_payload=make_payload(wave_type=wave_type))
    err, valid = structure.check_children(wave)

    assert err is None
    assert valid is True
    assert [call[0] for call in calls] == expected_labels
    assert {call[1] for call in calls} == {777}


def test_zigzag_rejects_leading_diagonal_a_with_ending_diagonal_c(monkeypatch):
    calls = _patch_allowed_child_structure(
        monkeypatch,
        "structures.patterns.zigzag_structure",
        [
            (None, [EnumWaveType.DIAGONAL_LEADING]),
            (None, [EnumWaveType.FLAT]),
            (None, [EnumWaveType.DIAGONAL_ENDING]),
        ],
    )

    err, valid = ZigzagStructure(job_payload=make_payload(wave_type=EnumWaveType.ZIGZAG)).check_children(
        make_wave(wave_type=EnumWaveType.ZIGZAG, candidate_id=888, subwave_count=3)
    )

    assert valid is False
    assert "invalid waveC" in err
    assert [call[0] for call in calls] == [EnumSubwaveLabel.WAVEA, EnumSubwaveLabel.WAVEB, EnumSubwaveLabel.WAVEC]


def test_sideways_double_rejects_short_non_triangle_wave_y(monkeypatch):
    calls = _patch_allowed_child_structure(
        monkeypatch,
        "structures.patterns.sideways_double_structure",
        [
            (None, [EnumWaveType.FLAT]),
            (None, [EnumWaveType.FLAT]),
            (None, [EnumWaveType.FLAT]),
            ("not triangle", []),
        ],
    )
    wave = make_wave(
        wave_type=EnumWaveType.SIDEWAYS_DOUBLE,
        candidate_id=999,
        subwave_count=3,
        gross_movements=[10.0, 20.0, 5.0],
    )

    err, valid = SidewaysDoubleStructure(job_payload=make_payload(wave_type=EnumWaveType.SIDEWAYS_DOUBLE)).check_children(wave)

    assert valid is False
    assert "waveY_gross_price_movement" in err
    assert [call[0] for call in calls] == [
        EnumSubwaveLabel.WAVEW,
        EnumSubwaveLabel.WAVEX,
        EnumSubwaveLabel.WAVEY,
        EnumSubwaveLabel.WAVEY,
    ]


def test_diagonal_base_rejects_leading_diagonal_wave1_with_ending_diagonal_wave5(monkeypatch):
    calls = _patch_allowed_child_structure(
        monkeypatch,
        "structures.patterns.diagonal_base_structure",
        [
            (None, [EnumWaveType.FLAT]),
            (None, [EnumWaveType.FLAT]),
            (None, [EnumWaveType.DIAGONAL_LEADING]),
            (None, [EnumWaveType.DIAGONAL_ENDING]),
        ],
    )

    err, valid = _base_instance(DiagonalBaseStructure, EnumWaveType.DIAGONAL_LEADING).check_children(
        make_wave(wave_type=EnumWaveType.DIAGONAL_LEADING, candidate_id=123)
    )

    assert valid is False
    assert "invalid wave5" in err
    assert [call[0] for call in calls] == [
        EnumSubwaveLabel.WAVE2,
        EnumSubwaveLabel.WAVE4,
        EnumSubwaveLabel.WAVE1,
        EnumSubwaveLabel.WAVE5,
    ]


def test_triple_structures_delegate_first_three_children(monkeypatch):
    sideways_calls = []
    zigzag_calls = []

    monkeypatch.setattr(
        "structures.patterns.sideways_triple_structure.SidewaysDoubleStructure.check_children",
        lambda self, elliott_wave: sideways_calls.append(elliott_wave.candidate_id) or (None, True),
    )
    _patch_allowed_child_structure(
        monkeypatch,
        "structures.patterns.sideways_triple_structure",
        [(None, [EnumWaveType.FLAT]), (None, [EnumWaveType.FLAT]), (None, [EnumWaveType.FLAT])],
    )
    assert SidewaysTripleStructure(job_payload=make_payload(wave_type=EnumWaveType.SIDEWAYS_TRIPLE)).check_children(
        make_wave(wave_type=EnumWaveType.SIDEWAYS_TRIPLE, candidate_id=321)
    ) == (None, True)
    assert sideways_calls == [321]

    monkeypatch.setattr(
        "structures.patterns.zigzag_triple_structure.ZigzagDoubleStructure.check_children",
        lambda self, elliott_wave: zigzag_calls.append(elliott_wave.candidate_id) or (None, True),
    )
    _patch_allowed_child_structure(
        monkeypatch,
        "structures.patterns.zigzag_triple_structure",
        [(None, [EnumWaveType.FLAT]), (None, [EnumWaveType.ZIGZAG])],
    )
    assert ZigzagTripleStructure(job_payload=make_payload(wave_type=EnumWaveType.ZIGZAG_TRIPLE)).check_children(
        make_wave(wave_type=EnumWaveType.ZIGZAG_TRIPLE, candidate_id=654)
    ) == (None, True)
    assert zigzag_calls == [654]
