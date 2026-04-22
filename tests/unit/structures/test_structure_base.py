import pytest
from contextlib import contextmanager
from types import SimpleNamespace

from dnextsutils.enums import DNextsEnumCheckType
from dnextsutils.enums import DNextsEnumWaveResult
from models.detect_result import DetectResult
from structures.patterns.impulse_structure import ImpulseStructure
import structures.structure_base as structure_base_module
from utils.job_cache_key_util import JobCacheKeyUtil

from helpers import FakeAnalysisService, FakePriceService, make_df, make_payload, make_wave


class DirectRemote:
    def __init__(self, handler):
        self.handler = handler

    def remote(self, **kwargs):
        return self.handler(**kwargs)


class DetectBranchFakeAnalysisService(FakeAnalysisService):
    def __init__(self, cached_job=None):
        super().__init__()
        self.cached_job = cached_job
        self.get_job_ids = []
        self.updated_results = []
        self.updated_errors = []

    def get_job_by_id(self, id):
        self.get_job_ids.append(id)
        return self.cached_job

    def update_job_result(self, id, result):
        self.updated_results.append((id, result))
        return None, 1

    def update_job_error(self, id, error):
        self.updated_errors.append((id, error))
        return None, 1


@contextmanager
def noop_pg_advisory_lock(lock_key):
    yield


def _install_direct_validate_chunks(monkeypatch, child_candidate_ids):
    monkeypatch.setattr(structure_base_module.RayRunCheckpoint, "check", lambda: None)

    def rules_handler(structure_ins, index_start, index_end, elliott_waves):
        for wave in elliott_waves:
            if wave.err is None and getattr(wave, "rule_error", None):
                wave.err = f"{DNextsEnumCheckType.rules.value}::{wave.rule_error}"
        return elliott_waves

    def geometries_handler(structure_ins, index_start, index_end, elliott_waves):
        for wave in elliott_waves:
            if wave.err is None and getattr(wave, "geometry_error", None):
                wave.err = f"{DNextsEnumCheckType.geometries.value}::{wave.geometry_error}"
        return elliott_waves

    def children_handler(structure_ins, index_start, index_end, elliott_waves):
        for wave in elliott_waves:
            child_candidate_ids.append(wave.candidate_id)
            if wave.err is None and getattr(wave, "child_error", None):
                wave.err = f"{DNextsEnumCheckType.children.value}::{wave.child_error}"
        return elliott_waves

    monkeypatch.setattr(structure_base_module, "check_rules_chunk", DirectRemote(rules_handler))
    monkeypatch.setattr(structure_base_module, "check_geometries_chunk", DirectRemote(geometries_handler))
    monkeypatch.setattr(structure_base_module, "check_children_chunk", DirectRemote(children_handler))
    monkeypatch.setattr(structure_base_module.ray, "get", lambda futures: futures)


def _install_direct_detect_dependencies(monkeypatch):
    monkeypatch.setattr(structure_base_module.RayRunCheckpoint, "check", lambda: None)
    monkeypatch.setattr(structure_base_module, "pg_advisory_lock", noop_pg_advisory_lock)
    monkeypatch.setattr(
        structure_base_module.StructureUtil,
        "is_valid_termination_timeframe",
        lambda payload: (None, False),
    )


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
    assert valid_wave.wave_result == DNextsEnumWaveResult.FULL_SUCCESSFUL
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
        "3,0,0,0,0": DNextsEnumCheckType.children,
    }


def test_validate_waves_stage_summaries_count_unerrored_waves(monkeypatch):
    child_candidate_ids = []
    emitted_events = []
    _install_direct_validate_chunks(monkeypatch, child_candidate_ids)
    monkeypatch.setattr(ImpulseStructure, "config_check_geometries", True)
    monkeypatch.setattr(
        structure_base_module.AnalysisEventLogger,
        "emit",
        lambda event_name, context, level=None: emitted_events.append((event_name, context, level)),
    )

    structure = ImpulseStructure(job_payload=make_payload())
    structure.pg_analysis_service = FakeAnalysisService()

    valid_wave = make_wave(option_values=(1, 0, 0, 0, 0))
    rule_error_wave = make_wave(
        option_values=(2, 0, 0, 0, 0),
        gross_movements=[11.0, 10.0, 10.0, 10.0, 10.0],
    )
    geometry_error_wave = make_wave(
        option_values=(3, 0, 0, 0, 0),
        gross_movements=[12.0, 10.0, 10.0, 10.0, 10.0],
    )
    child_error_wave = make_wave(
        option_values=(4, 0, 0, 0, 0),
        gross_movements=[13.0, 10.0, 10.0, 10.0, 10.0],
    )
    rule_error_wave.rule_error = "rule rejected"
    geometry_error_wave.geometry_error = "geometry rejected"
    child_error_wave.child_error = "child rejected"

    err, verified_wave_set = structure.validate_waves(
        [valid_wave, rule_error_wave, geometry_error_wave, child_error_wave]
    )

    assert err is None
    assert verified_wave_set == {valid_wave}
    summaries = [
        context
        for event_name, context, _level in emitted_events
        if event_name == "VALIDATION_STAGE_SUMMARY"
    ]
    summary_by_stage = {summary["stage"]: summary for summary in summaries}
    assert summary_by_stage["rules"]["remaining_checkable_count"] == 4
    assert summary_by_stage["rules"]["passed_count"] == 3
    assert summary_by_stage["rules"]["failed_count"] == 1
    assert summary_by_stage["rules"]["top_errors"] == [{"error": "rules::rule rejected", "count": 1}]
    assert summary_by_stage["geometries"]["remaining_checkable_count"] == 3
    assert summary_by_stage["geometries"]["passed_count"] == 2
    assert summary_by_stage["geometries"]["failed_count"] == 1
    assert summary_by_stage["geometries"]["top_errors"] == [
        {"error": "geometries::geometry rejected", "count": 1}
    ]
    assert summary_by_stage["children"]["remaining_checkable_count"] == 2
    assert summary_by_stage["children"]["passed_count"] == 1
    assert summary_by_stage["children"]["failed_count"] == 1
    assert summary_by_stage["children"]["top_errors"] == [
        {"error": "children::child rejected", "count": 1}
    ]


def test_validate_waves_saves_current_state_before_children_mutate_waves(monkeypatch):
    child_candidate_ids = []
    _install_direct_validate_chunks(monkeypatch, child_candidate_ids)
    monkeypatch.setattr(ImpulseStructure, "config_check_geometries", True)

    structure = ImpulseStructure(job_payload=make_payload())
    structure.pg_analysis_service = FakeAnalysisService()

    valid_wave = make_wave(option_values=(1, 0, 0, 0, 0))
    child_error_wave = make_wave(
        option_values=(2, 0, 0, 0, 0),
        gross_movements=[11.0, 10.0, 10.0, 10.0, 10.0],
    )
    child_error_wave.child_error = "child rejected"

    err, verified_wave_set = structure.validate_waves([valid_wave, child_error_wave])

    assert err is None
    assert verified_wave_set == {valid_wave}
    assert len(structure.pg_analysis_service.updated_current_states) == 1
    current_state = structure.pg_analysis_service.updated_current_states[0]
    assert current_state["id"] == structure.job_payload.job_id
    assert current_state["current_passed"] == [DNextsEnumCheckType.rules, DNextsEnumCheckType.geometries]

    current_err, current_wave_set = current_state["current_result"].to_tuple()
    assert current_err is None
    assert {wave.wave_option.string_values for wave in current_wave_set} == {
        valid_wave.wave_option.string_values,
        child_error_wave.wave_option.string_values,
    }
    assert child_error_wave.err == "children::child rejected"

    current_child_error_wave = next(
        wave for wave in current_wave_set if wave.wave_option.string_values == child_error_wave.wave_option.string_values
    )
    assert current_child_error_wave.err is None
    assert current_child_error_wave.wave_result is None


def test_validate_waves_current_passed_omits_geometries_when_geometry_check_disabled(monkeypatch):
    child_candidate_ids = []
    _install_direct_validate_chunks(monkeypatch, child_candidate_ids)
    monkeypatch.setattr(ImpulseStructure, "config_check_geometries", False)

    structure = ImpulseStructure(job_payload=make_payload())
    structure.pg_analysis_service = FakeAnalysisService()

    valid_wave = make_wave(option_values=(1, 0, 0, 0, 0))
    child_error_wave = make_wave(
        option_values=(2, 0, 0, 0, 0),
        gross_movements=[11.0, 10.0, 10.0, 10.0, 10.0],
    )
    child_error_wave.child_error = "child rejected"

    err, verified_wave_set = structure.validate_waves([valid_wave, child_error_wave])

    assert err is None
    assert verified_wave_set == {valid_wave}
    assert len(structure.pg_analysis_service.updated_current_states) == 1
    current_state = structure.pg_analysis_service.updated_current_states[0]
    assert current_state["current_passed"] == [DNextsEnumCheckType.rules]

    current_err, current_wave_set = current_state["current_result"].to_tuple()
    assert current_err is None
    assert {wave.wave_option.string_values for wave in current_wave_set} == {
        valid_wave.wave_option.string_values,
        child_error_wave.wave_option.string_values,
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
    assert structure.pg_analysis_service.updated_items[0]["error_type"] == DNextsEnumCheckType.rules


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


def test_safe_query_dataframe_fixed_range_queries_without_limit():
    payload = make_payload()
    structure = ImpulseStructure(job_payload=payload)
    df = make_df(row_count=1)
    structure.price_service = FakePriceService(df=df)

    err, result = structure.safe_query_dataframe()

    assert err is None
    assert result is df
    assert structure.price_service.calls[0]["timestamp_start"] == payload.timestamp_start
    assert structure.price_service.calls[0]["timestamp_end"] == payload.timestamp_end
    assert structure.price_service.calls[0]["limit"] is None


def test_safe_query_dataframe_timestamp_start_only_uses_compute_window_max():
    payload = make_payload()
    payload.timestamp_end = 0
    structure = ImpulseStructure(job_payload=payload)
    df = make_df(row_count=payload.compute_window_min)
    structure.price_service = FakePriceService(df=df)

    err, result = structure.safe_query_dataframe()

    assert err is None
    assert result is df
    assert structure.price_service.calls[0]["timestamp_start"] == payload.timestamp_start
    assert structure.price_service.calls[0]["timestamp_end"] == 0
    assert structure.price_service.calls[0]["limit"] == payload.compute_window_max


def test_safe_query_dataframe_timestamp_end_only_uses_compute_window_max():
    payload = make_payload()
    payload.timestamp_start = 0
    structure = ImpulseStructure(job_payload=payload)
    df = make_df(row_count=payload.compute_window_min)
    structure.price_service = FakePriceService(df=df)

    err, result = structure.safe_query_dataframe()

    assert err is None
    assert result is df
    assert structure.price_service.calls[0]["timestamp_start"] == 0
    assert structure.price_service.calls[0]["timestamp_end"] == payload.timestamp_end
    assert structure.price_service.calls[0]["limit"] == payload.compute_window_max


def test_safe_query_dataframe_latest_uses_compute_window_max():
    payload = make_payload()
    payload.timestamp_start = 0
    payload.timestamp_end = 0
    structure = ImpulseStructure(job_payload=payload)
    df = make_df(row_count=payload.compute_window_min)
    structure.price_service = FakePriceService(df=df)

    err, result = structure.safe_query_dataframe()

    assert err is None
    assert result is df
    assert structure.price_service.calls[0]["timestamp_start"] == 0
    assert structure.price_service.calls[0]["timestamp_end"] == 0
    assert structure.price_service.calls[0]["limit"] == payload.compute_window_max


def test_safe_query_dataframe_non_fixed_requires_compute_window_max():
    payload = make_payload()
    payload.timestamp_start = 0
    payload.compute_window_max = 0
    structure = ImpulseStructure(job_payload=payload)
    structure.price_service = FakePriceService(df=make_df(row_count=payload.compute_window_min))

    err, result = structure.safe_query_dataframe()

    assert result is None
    assert "invalid win_size_max=0 for non-fixed range" in err
    assert structure.price_service.calls == []


def test_safe_query_dataframe_non_fixed_requires_minimum_dataframe_length():
    payload = make_payload()
    payload.timestamp_start = 0
    structure = ImpulseStructure(job_payload=payload)
    structure.price_service = FakePriceService(df=make_df(row_count=payload.compute_window_min - 1))

    err, result = structure.safe_query_dataframe()

    assert result is None
    assert f"less than win_size_min={payload.compute_window_min}" in err


def test_auto_fix_timestamps_queries_when_start_is_zero():
    payload = make_payload()
    payload.timestamp_start = 0
    payload.timestamp_end = 0
    structure = ImpulseStructure(job_payload=payload)
    structure.price_service = FakePriceService(df=make_df(row_count=40))

    assert structure.auto_fix_timestamps() is True
    assert structure.job_payload.timestamp_start == 1690000000000


def test_detect_with_completed_job_cache_true_returns_cached_result_without_recompute(monkeypatch):
    _install_direct_detect_dependencies(monkeypatch)
    monkeypatch.setattr(ImpulseStructure, "config_completed_job_cache", True)

    payload = make_payload()
    cached_result = DetectResult(err="cached result", elliott_wave_set=set())
    cached_job = SimpleNamespace(
        job_cache_key=JobCacheKeyUtil.build(payload),
        result=cached_result,
    )
    service = DetectBranchFakeAnalysisService(cached_job=cached_job)
    structure = ImpulseStructure(job_payload=payload)
    structure.pg_analysis_service = service
    monkeypatch.setattr(
        structure,
        "detect_waves",
        lambda: pytest.fail("detect_waves should not run when completed job cache hits"),
    )

    err, wave_set = structure.detect()

    assert err == "cached result"
    assert wave_set == set()
    assert service.get_job_ids == [101]
    assert service.updated_results == []
    assert service.updated_errors == []


def test_detect_with_completed_job_cache_true_computes_and_saves_on_cache_miss(monkeypatch):
    _install_direct_detect_dependencies(monkeypatch)
    monkeypatch.setattr(ImpulseStructure, "config_completed_job_cache", True)

    payload = make_payload()
    cached_job = SimpleNamespace(
        job_cache_key=JobCacheKeyUtil.build(payload),
        result=None,
    )
    service = DetectBranchFakeAnalysisService(cached_job=cached_job)
    structure = ImpulseStructure(job_payload=payload)
    structure.pg_analysis_service = service
    expected_wave = make_wave(option_values=(9, 0, 0, 0, 0))
    detect_waves_calls = []
    monkeypatch.setattr(
        structure,
        "detect_waves",
        lambda: (detect_waves_calls.append(True) or (None, {expected_wave})),
    )

    err, wave_set = structure.detect()

    assert err is None
    assert wave_set == {expected_wave}
    assert detect_waves_calls == [True]
    assert service.get_job_ids == [101]
    assert service.updated_results[0][0] == 101
    assert service.updated_results[0][1] == DetectResult(err=None, elliott_wave_set={expected_wave})
    assert service.updated_errors == [(101, None)]


def test_detect_with_completed_job_cache_false_ignores_cached_result_and_recomputes(monkeypatch):
    _install_direct_detect_dependencies(monkeypatch)
    monkeypatch.setattr(ImpulseStructure, "config_completed_job_cache", False)

    payload = make_payload()
    cached_job = SimpleNamespace(
        job_cache_key=JobCacheKeyUtil.build(payload),
        result=DetectResult(err="cached result", elliott_wave_set=set()),
    )
    service = DetectBranchFakeAnalysisService(cached_job=cached_job)
    structure = ImpulseStructure(job_payload=payload)
    structure.pg_analysis_service = service
    expected_wave = make_wave(option_values=(10, 0, 0, 0, 0))
    detect_waves_calls = []
    monkeypatch.setattr(
        structure,
        "detect_waves",
        lambda: (detect_waves_calls.append(True) or (None, {expected_wave})),
    )

    err, wave_set = structure.detect()

    assert err is None
    assert wave_set == {expected_wave}
    assert detect_waves_calls == [True]
    assert service.get_job_ids == []
    assert service.updated_results[0][1] == DetectResult(err=None, elliott_wave_set={expected_wave})
    assert service.updated_errors == [(101, None)]
