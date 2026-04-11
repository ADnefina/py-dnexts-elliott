import pytest

from enums.enum_check_type import EnumCheckType
from enums.enum_wave_result import EnumWaveResult
from structures.patterns.impulse_structure import ImpulseStructure
import structures.structure_base as structure_base_module

from helpers import FakeAnalysisService, FakePriceService, make_df, make_payload, make_wave


class DirectRemote:
    def __init__(self, handler):
        self.handler = handler

    def remote(self, **kwargs):
        return self.handler(**kwargs)


def _install_direct_validate_chunks(monkeypatch, child_candidate_ids):
    monkeypatch.setattr(structure_base_module.RayRunCheckpoint, "check", lambda: None)

    def rules_handler(structure_ins, index_start, index_end, elliott_waves):
        for wave in elliott_waves:
            if wave.err is None and getattr(wave, "rule_error", None):
                wave.err = f"{EnumCheckType.rules.value}::{wave.rule_error}"
        return elliott_waves

    def geometries_handler(structure_ins, index_start, index_end, elliott_waves):
        for wave in elliott_waves:
            if wave.err is None and getattr(wave, "geometry_error", None):
                wave.err = f"{EnumCheckType.geometries.value}::{wave.geometry_error}"
        return elliott_waves

    def children_handler(structure_ins, index_start, index_end, elliott_waves):
        for wave in elliott_waves:
            child_candidate_ids.append(wave.candidate_id)
            if wave.err is None and getattr(wave, "child_error", None):
                wave.err = f"{EnumCheckType.children.value}::{wave.child_error}"
        return elliott_waves

    monkeypatch.setattr(structure_base_module, "check_rules_chunk", DirectRemote(rules_handler))
    monkeypatch.setattr(structure_base_module, "check_geometries_chunk", DirectRemote(geometries_handler))
    monkeypatch.setattr(structure_base_module, "check_children_chunk", DirectRemote(children_handler))
    monkeypatch.setattr(structure_base_module.ray, "get", lambda futures: futures)


def test_validate_waves_bulk_creates_candidates_before_children(monkeypatch):
    child_candidate_ids = []
    _install_direct_validate_chunks(monkeypatch, child_candidate_ids)
    monkeypatch.setattr(ImpulseStructure, "config_check_geometries", True)

    structure = ImpulseStructure(job_payload=make_payload())
    structure.pg_analysis_service = FakeAnalysisService()

    valid_wave = make_wave(option_values=(1, 0, 0, 0, 0))
    invalid_precheck_wave = make_wave(option_values=(2, 0, 0, 0, 0), subwave_count=3)
    child_error_wave = make_wave(option_values=(3, 0, 0, 0, 0), gross_movements=[11.0, 12.0, 13.0, 14.0, 15.0])
    child_error_wave.child_error = "child rejected"

    err, verified_wave_set = structure.validate_waves([valid_wave, invalid_precheck_wave, child_error_wave])

    assert err is None
    assert verified_wave_set == {valid_wave}
    assert valid_wave.candidate_id > 0
    assert child_error_wave.candidate_id > 0
    assert valid_wave.candidate_id != child_error_wave.candidate_id
    assert set(child_candidate_ids) == {valid_wave.candidate_id, child_error_wave.candidate_id}
    assert valid_wave.wave_result == EnumWaveResult.SUCCESSFUL
    assert child_error_wave.wave_result is None
    assert sorted(wave_option.string_values for wave_option in structure.pg_analysis_service.created_wave_options) == [
        "1,0,0,0,0",
        "3,0,0,0,0",
    ]
    error_type_by_option = {
        item["elliott_wave"].wave_option.string_values: item["error_type"]
        for item in structure.pg_analysis_service.updated_items
    }
    assert error_type_by_option == {
        "1,0,0,0,0": None,
        "3,0,0,0,0": EnumCheckType.children,
    }


def test_validate_waves_returns_error_when_all_candidates_fail(monkeypatch):
    child_candidate_ids = []
    _install_direct_validate_chunks(monkeypatch, child_candidate_ids)

    structure = ImpulseStructure(job_payload=make_payload())
    structure.pg_analysis_service = FakeAnalysisService()
    wave = make_wave(option_values=(1, 0, 0, 0, 0))
    wave.rule_error = "rule rejected"

    err, verified_wave_set = structure.validate_waves([wave])

    assert verified_wave_set is None
    assert "violated_rule_key_set=rules::rule rejected" in err
    assert structure.pg_analysis_service.updated_items[0]["error_type"] == EnumCheckType.rules


def test_validate_waves_raises_when_candidate_id_is_missing(monkeypatch):
    child_candidate_ids = []
    _install_direct_validate_chunks(monkeypatch, child_candidate_ids)

    class MissingIdService(FakeAnalysisService):
        def bulk_create_candidate_placeholders(self, ana_job_id, wave_options):
            return None, {}

    structure = ImpulseStructure(job_payload=make_payload())
    structure.pg_analysis_service = MissingIdService()

    with pytest.raises(RuntimeError, match="failed to resolve candidate_id"):
        structure.validate_waves([make_wave(option_values=(1, 0, 0, 0, 0))])


def test_safe_query_dataframe_uses_expected_query_modes():
    payload = make_payload()
    structure = ImpulseStructure(job_payload=payload)
    df = make_df(row_count=40)
    structure.price_service = FakePriceService(df=df)

    err, result = structure.safe_query_dataframe()

    assert err is None
    assert result is df
    assert structure.price_service.calls[0]["timestamp_start"] == payload.timestamp_start
    assert structure.price_service.calls[0]["timestamp_end"] == payload.timestamp_end
    assert structure.price_service.calls[0]["limit"] == 1024


def test_auto_fix_timestamps_queries_when_start_is_zero():
    payload = make_payload()
    payload.timestamp_start = 0
    payload.timestamp_end = 0
    structure = ImpulseStructure(job_payload=payload)
    structure.price_service = FakePriceService(df=make_df(row_count=40))

    assert structure.auto_fix_timestamps() is True
    assert structure.job_payload.timestamp_start == 1690000000000
