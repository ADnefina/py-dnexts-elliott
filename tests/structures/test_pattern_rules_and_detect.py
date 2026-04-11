import pytest

from enums.enum_wave_type import EnumWaveType
from structures.patterns.diagonal_base_structure import DiagonalBaseStructure
from structures.patterns.diagonal_ending_structure import DiagonalEndingStructure
from structures.patterns.diagonal_leading_structure import DiagonalLeadingStructure
from structures.patterns.flat_structure import FlatStructure
from structures.patterns.impulse_structure import ImpulseStructure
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


class FakeRuleValidator:
    calls = []
    results = []

    def __init__(self, elliott_wave, job_payload):
        self.elliott_wave = elliott_wave
        self.job_payload = job_payload

    def check_rule(self, wave_rule):
        self.calls.append(wave_rule.__class__.__name__)
        if self.results:
            return self.results.pop(0)
        return None, True


@pytest.mark.parametrize(
    ("structure_cls", "wave_type", "module_name", "expected_rule_names"),
    [
        (ImpulseStructure, EnumWaveType.IMPULSE, "structures.patterns.impulse_structure", ["ImpulseRule"]),
        (DiagonalEndingStructure, EnumWaveType.DIAGONAL_ENDING, "structures.patterns.diagonal_ending_structure", ["DiagonalEndingRule"]),
        (DiagonalLeadingStructure, EnumWaveType.DIAGONAL_LEADING, "structures.patterns.diagonal_leading_structure", ["DiagonalLeadingRule"]),
        (FlatStructure, EnumWaveType.FLAT, "structures.patterns.flat_structure", ["FlatRule"]),
        (SidewaysDoubleStructure, EnumWaveType.SIDEWAYS_DOUBLE, "structures.patterns.sideways_double_structure", ["SidewaysDoubleRule"]),
        (
            SidewaysTripleStructure,
            EnumWaveType.SIDEWAYS_TRIPLE,
            "structures.patterns.sideways_triple_structure",
            ["SidewaysDoubleRule", "SidewaysTripleRule"],
        ),
        (
            TriangleContractingStructure,
            EnumWaveType.TRIANGLE_CONTRACTING,
            "structures.patterns.triangle_contracting_structure",
            ["TriangleContractingRule"],
        ),
        (
            TriangleExpandingStructure,
            EnumWaveType.TRIANGLE_EXPANDING,
            "structures.patterns.triangle_expanding_structure",
            ["TriangleExpandingRule"],
        ),
        (ZigzagStructure, EnumWaveType.ZIGZAG, "structures.patterns.zigzag_structure", ["ZigzagRule"]),
        (ZigzagDoubleStructure, EnumWaveType.ZIGZAG_DOUBLE, "structures.patterns.zigzag_double_structure", ["ZigzagDoubleRule"]),
        (
            ZigzagTripleStructure,
            EnumWaveType.ZIGZAG_TRIPLE,
            "structures.patterns.zigzag_triple_structure",
            ["ZigzagDoubleRule", "ZigzagTripleRule"],
        ),
    ],
)
def test_check_rules_delegates_to_expected_rule(monkeypatch, structure_cls, wave_type, module_name, expected_rule_names):
    FakeRuleValidator.calls = []
    FakeRuleValidator.results = [(None, True)] * len(expected_rule_names)
    monkeypatch.setattr(f"{module_name}.RuleValidator", FakeRuleValidator)

    err, valid = structure_cls(job_payload=make_payload(wave_type=wave_type)).check_rules(make_wave(wave_type=wave_type))

    assert err is None
    assert valid is True
    assert FakeRuleValidator.calls == expected_rule_names


@pytest.mark.parametrize(
    ("structure_cls", "wave_type", "module_name", "expected_rule_names"),
    [
        (DiagonalBaseStructure, EnumWaveType.DIAGONAL_LEADING, "structures.patterns.diagonal_base_structure", ["DiagonalBaseRule"]),
        (TriangleBaseStructure, EnumWaveType.TRIANGLE_CONTRACTING, "structures.patterns.triangle_base_structure", ["TriangleBaseRule"]),
    ],
)
def test_base_check_rules_delegates_to_expected_rule(monkeypatch, structure_cls, wave_type, module_name, expected_rule_names):
    FakeRuleValidator.calls = []
    FakeRuleValidator.results = [(None, True)] * len(expected_rule_names)
    monkeypatch.setattr(f"{module_name}.RuleValidator", FakeRuleValidator)

    err, valid = _base_instance(structure_cls, wave_type).check_rules(make_wave(wave_type=wave_type))

    assert err is None
    assert valid is True
    assert FakeRuleValidator.calls == expected_rule_names


@pytest.mark.parametrize(
    ("structure_cls", "wave_type", "builder_method", "builder_kwargs"),
    [
        (ImpulseStructure, EnumWaveType.IMPULSE, "build_motive_waves", {}),
        (FlatStructure, EnumWaveType.FLAT, "build_corrective3_waves", {}),
        (SidewaysDoubleStructure, EnumWaveType.SIDEWAYS_DOUBLE, "build_corrective3_waves", {"wxy_wave": True}),
        (ZigzagStructure, EnumWaveType.ZIGZAG, "build_corrective3_waves", {}),
        (ZigzagDoubleStructure, EnumWaveType.ZIGZAG_DOUBLE, "build_corrective3_waves", {"wxy_wave": True}),
        (ZigzagTripleStructure, EnumWaveType.ZIGZAG_TRIPLE, "build_corrective5_waves", {"wxyxxz_wave": True}),
    ],
)
def test_detect_waves_returns_validated_set(monkeypatch, structure_cls, wave_type, builder_method, builder_kwargs):
    calls = {}
    wave = make_wave(wave_type=wave_type)

    def fake_builder(self, **kwargs):
        calls["builder_kwargs"] = kwargs
        return None, [wave]

    monkeypatch.setattr(structure_cls, builder_method, fake_builder)
    monkeypatch.setattr(structure_cls, "validate_waves", lambda self, waves: (None, set(waves)))

    err, waves = structure_cls(job_payload=make_payload(wave_type=wave_type)).detect_waves()

    assert err is None
    assert waves == {wave}
    assert calls["builder_kwargs"] == builder_kwargs


def test_detect_waves_returns_error_when_builder_fails(monkeypatch):
    monkeypatch.setattr(ImpulseStructure, "build_motive_waves", lambda self: ("builder failed", None))

    err, waves = ImpulseStructure(job_payload=make_payload()).detect_waves()

    assert "builder failed" in err
    assert waves is None
