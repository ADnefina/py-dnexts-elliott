from dnextsutils.enums import DNextsEnumWaveType
from structures.patterns.flat_structure import FlatStructure
from structures.patterns.impulse_structure import ImpulseStructure
from structures.patterns.triangle_contracting_structure import TriangleContractingStructure

from helpers import make_df, make_payload, make_wave


class FakeBuilder:
    def __init__(self, job_payload, win_size_min):
        self.job_payload = job_payload
        self.win_size_min = win_size_min

    def build_waves(self, **kwargs):
        self.kwargs = kwargs
        return None, [make_wave()]


class EmptyBuilder(FakeBuilder):
    def build_waves(self, **kwargs):
        return None, []


class ErrorNoneBuilder(FakeBuilder):
    def build_waves(self, **kwargs):
        return "pivot wave not found", None


def test_build_motive_waves_uses_motive_builder(monkeypatch):
    monkeypatch.setattr(ImpulseStructure, "safe_query_dataframe", lambda self: (None, make_df()))
    monkeypatch.setattr("structures.structure_builder.WaveBuilderMotive", FakeBuilder)

    err, waves = ImpulseStructure(job_payload=make_payload()).build_motive_waves()

    assert err is None
    assert len(waves) == 1


def test_build_corrective3_waves_passes_wxy_flag(monkeypatch):
    monkeypatch.setattr(FlatStructure, "safe_query_dataframe", lambda self: (None, make_df()))
    monkeypatch.setattr("structures.structure_builder.WaveBuilderCorrective3", FakeBuilder)

    err, waves = FlatStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.FLAT)).build_corrective3_waves(wxy_wave=True)

    assert err is None
    assert len(waves) == 1


def test_build_corrective5_waves_passes_wxyxxz_flag(monkeypatch):
    monkeypatch.setattr(TriangleContractingStructure, "safe_query_dataframe", lambda self: (None, make_df()))
    monkeypatch.setattr("structures.structure_builder.WaveBuilderCorrective5", FakeBuilder)

    err, waves = TriangleContractingStructure(
        job_payload=make_payload(wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING)
    ).build_corrective5_waves(wxyxxz_wave=True)

    assert err is None
    assert len(waves) == 1


def test_build_waves_returns_error_when_query_fails(monkeypatch):
    monkeypatch.setattr(ImpulseStructure, "safe_query_dataframe", lambda self: ("db error", None))

    err, waves = ImpulseStructure(job_payload=make_payload()).build_motive_waves()

    assert "failed to query data" in err
    assert waves is None


def test_build_waves_returns_error_when_builder_finds_no_waves(monkeypatch):
    monkeypatch.setattr(ImpulseStructure, "safe_query_dataframe", lambda self: (None, make_df()))
    monkeypatch.setattr("structures.structure_builder.WaveBuilderMotive", EmptyBuilder)

    err, waves = ImpulseStructure(job_payload=make_payload()).build_motive_waves()

    assert "no motive waves were found" in err
    assert waves is None


def test_build_motive_waves_returns_builder_error_when_builder_returns_none(monkeypatch):
    monkeypatch.setattr(ImpulseStructure, "safe_query_dataframe", lambda self: (None, make_df()))
    monkeypatch.setattr("structures.structure_builder.WaveBuilderMotive", ErrorNoneBuilder)

    err, waves = ImpulseStructure(job_payload=make_payload()).build_motive_waves()

    assert err == "pivot wave not found"
    assert waves is None


def test_build_corrective3_waves_returns_builder_error_when_builder_returns_none(monkeypatch):
    monkeypatch.setattr(FlatStructure, "safe_query_dataframe", lambda self: (None, make_df()))
    monkeypatch.setattr("structures.structure_builder.WaveBuilderCorrective3", ErrorNoneBuilder)

    err, waves = FlatStructure(job_payload=make_payload(wave_type=DNextsEnumWaveType.FLAT)).build_corrective3_waves()

    assert err == "pivot wave not found"
    assert waves is None


def test_build_corrective5_waves_returns_builder_error_when_builder_returns_none(monkeypatch):
    monkeypatch.setattr(TriangleContractingStructure, "safe_query_dataframe", lambda self: (None, make_df()))
    monkeypatch.setattr("structures.structure_builder.WaveBuilderCorrective5", ErrorNoneBuilder)

    err, waves = TriangleContractingStructure(
        job_payload=make_payload(wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING)
    ).build_corrective5_waves()

    assert err == "pivot wave not found"
    assert waves is None
