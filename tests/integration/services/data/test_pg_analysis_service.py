import json
import numpy as np
from sqlalchemy import text

from database import get_session
from entities.analysis_candidates import AnalysisCandidates
from entities.analysis_jobs import AnalysisJobs
from dnextsutils.enums import DNextsEnumCheckType
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveResult
from dnextsutils.enums import DNextsEnumWaveType
from dnextsutils.enums import DNextsEnumTimeframe
from models.detect_result import DetectResult
from models.elliott_wave import ElliottWave, get_empty_elliott_wave
from models.job_payload import JobPayload
from options.wave_option import WaveOption
from options.wave_option_generator5 import WaveOptionGenerator5
from services.data.pg_analysis_service import PgAnalysisService
from tests.fixtures.generators.mono_wave_generator import MonoWaveGenerator
from waves.mono_wave import MonoWave

pg_analysis_service = PgAnalysisService()
root_payload = JobPayload(
    market_trend=DNextsEnumMarketTrend.UPTREND,
    wave_category=DNextsEnumWaveCategory.MOTIVE,
    wave_type=DNextsEnumWaveType.IMPULSE,
    pair="BTC/USDT",
    exchange="binance",
    timeframe=DNextsEnumTimeframe.one_week,
    timeframe_stop=DNextsEnumTimeframe.one_hour,
    skip=15,
    timestamp_start=1636329600000,
    timestamp_end=1737619200000,
)


def _build_elliott_wave_with_shared_subwave_arrays():
    wave_option = WaveOptionGenerator5(up_to=15).sorted_options[0]
    subwaves = MonoWaveGenerator.generate_valid_mono_waves(count=5, num_candles=46)
    first_wave = subwaves[0]
    for wave in subwaves[1:]:
        for field in MonoWave.NP_ARRAY_FIELDS:
            setattr(wave, field, getattr(first_wave, field))

    return ElliottWave(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_category=DNextsEnumWaveCategory.MOTIVE,
        wave_type=DNextsEnumWaveType.IMPULSE,
        wave_result=DNextsEnumWaveResult.FULL_SUCCESSFUL,
        wave_option=wave_option,
        timeframe=DNextsEnumTimeframe.one_week,
        wave_timestamp_start=1636329600000,
        wave_timestamp_end=1737619200000,
        subwaves=subwaves,
    )


def _assert_elliott_wave_arrays_restored(expected: ElliottWave, actual: ElliottWave):
    assert actual == expected
    for index, mono_wave in enumerate(expected.subwaves):
        actual_mono_wave = actual.subwaves[index]
        for field in MonoWave.NP_ARRAY_FIELDS:
            assert np.array_equal(getattr(actual_mono_wave, field), getattr(mono_wave, field))


def _assert_compact_elliott_wave_payload(payload):
    assert ElliottWave.STORAGE_SUBWAVES_ARRAYS_FIELD in payload
    for subwave in payload["subwaves"]:
        for field in MonoWave.NP_ARRAY_FIELDS:
            assert field not in subwave


def _json_value(value):
    if isinstance(value, str):
        return json.loads(value)
    return value


def test_create_job_placeholder():
    pg_analysis_service.clear_all()

    err, analysis_job_id = pg_analysis_service.create_job_placeholder(
        payload=root_payload,
    )
    assert err is None
    assert analysis_job_id > 0

    ana_job: AnalysisJobs = pg_analysis_service.get_job_by_id(id=analysis_job_id)
    assert ana_job
    assert ana_job.id == analysis_job_id


def test_update_job_result():
    pg_analysis_service.clear_all()

    err, analysis_job_id = pg_analysis_service.create_job_placeholder(
        payload=root_payload,
    )
    assert err is None
    assert analysis_job_id > 0

    elliott_wave_set: set[ElliottWave] = set()
    elliott_wave_set.add(get_empty_elliott_wave())
    result = DetectResult(err=None, elliott_wave_set=elliott_wave_set)
    err, affected_rows = pg_analysis_service.update_job_result(id=analysis_job_id, result=result)
    assert err is None
    assert affected_rows > 0

    ana_job: AnalysisJobs = pg_analysis_service.get_job_by_id(id=analysis_job_id)
    assert ana_job
    assert ana_job.id == analysis_job_id
    assert len(ana_job.result.elliott_wave_set) == 1


def test_update_job_error():
    pg_analysis_service.clear_all()

    err, analysis_job_id = pg_analysis_service.create_job_placeholder(
        payload=root_payload,
    )
    assert err is None
    assert analysis_job_id > 0

    error = "error message"
    err, affected_rows = pg_analysis_service.update_job_error(id=analysis_job_id, error=error)
    assert err is None
    assert affected_rows > 0

    ana_job: AnalysisJobs = pg_analysis_service.get_job_by_id(id=analysis_job_id)
    assert ana_job
    assert ana_job.id == analysis_job_id
    assert ana_job.error == error


def test_create_candidate_placeholder():
    pg_analysis_service.clear_all()

    err, analysis_job_id = pg_analysis_service.create_job_placeholder(
        payload=root_payload,
    )
    assert err is None
    assert analysis_job_id > 0

    error = "error message"
    err, affected_rows = pg_analysis_service.update_job_error(id=analysis_job_id, error=error)
    assert err is None
    assert affected_rows > 0

    ana_job: AnalysisJobs = pg_analysis_service.get_job_by_id(id=analysis_job_id)
    assert ana_job
    assert ana_job.id == analysis_job_id
    assert ana_job.error == error

    wave_option = WaveOption(1, 0, 0, None, None)
    err, analysis_candidate_id = pg_analysis_service.create_candidate_placeholder(
        ana_job_id=analysis_job_id,
        wave_option=wave_option,
    )
    assert err is None
    assert analysis_candidate_id > 0

    analysis_candidate: AnalysisCandidates = pg_analysis_service.get_candidate_by_id(id=analysis_candidate_id)
    assert analysis_candidate
    assert analysis_candidate.id == analysis_candidate_id


def test_update_candidate_results():
    pg_analysis_service.clear_all()

    err, analysis_job_id = pg_analysis_service.create_job_placeholder(
        payload=root_payload,
    )
    assert err is None
    assert analysis_job_id > 0

    error = "error message"
    err, affected_rows = pg_analysis_service.update_job_error(id=analysis_job_id, error=error)
    assert err is None
    assert affected_rows > 0

    ana_job: AnalysisJobs = pg_analysis_service.get_job_by_id(id=analysis_job_id)
    assert ana_job
    assert ana_job.id == analysis_job_id
    assert ana_job.error == error

    wave_option = WaveOption(1, 0, 0, None, None)
    err, analysis_candidate_id = pg_analysis_service.create_candidate_placeholder(
        ana_job_id=analysis_job_id,
        wave_option=wave_option,
    )
    assert err is None
    assert analysis_candidate_id > 0

    analysis_candidate: AnalysisCandidates = pg_analysis_service.get_candidate_by_id(id=analysis_candidate_id)
    assert analysis_candidate
    assert analysis_candidate.id == analysis_candidate_id

    error_desc = "error_desc message"
    err, affected_rows = pg_analysis_service.update_candidate_results(
        id=analysis_candidate_id,
        elliott_wave=get_empty_elliott_wave(),
        error_type=DNextsEnumCheckType.rules,
        error_desc=error_desc,
    )

    analysis_candidate: AnalysisCandidates = pg_analysis_service.get_candidate_by_id(id=analysis_candidate_id)
    assert analysis_candidate
    assert analysis_candidate.id == analysis_candidate_id
    assert analysis_candidate.error_type == DNextsEnumCheckType.rules
    assert analysis_candidate.error_desc == error_desc


def test_save_candidate_item():
    pg_analysis_service.clear_all()

    err, analysis_job_id = pg_analysis_service.create_job_placeholder(
        payload=root_payload,
    )
    assert err is None
    assert analysis_job_id > 0

    error = "error message"
    err, affected_rows = pg_analysis_service.update_job_error(id=analysis_job_id, error=error)
    assert err is None
    assert affected_rows > 0

    ana_job: AnalysisJobs = pg_analysis_service.get_job_by_id(id=analysis_job_id)
    assert ana_job
    assert ana_job.id == analysis_job_id
    assert ana_job.error == error

    wave_option = WaveOption(1, 0, 0, None, None)
    elliott_wave = get_empty_elliott_wave()
    error_type = DNextsEnumCheckType.rules
    error_desc = "error_desc message"
    err, analysis_candidate_id = pg_analysis_service.save_candidate_item(
        ana_job_id=analysis_job_id,
        wave_option=wave_option,
        elliott_wave=elliott_wave,
        error_type=error_type,
        error_desc=error_desc,
    )
    assert err is None
    assert analysis_candidate_id > 0

    analysis_candidate: AnalysisCandidates = pg_analysis_service.get_candidate_by_id(id=analysis_candidate_id)
    assert analysis_candidate
    assert analysis_candidate.wave_option
    assert analysis_candidate.elliott_wave
    assert analysis_candidate.id == analysis_candidate_id
    assert analysis_candidate.error_type == DNextsEnumCheckType.rules
    assert analysis_candidate.error_desc == error_desc


def test_storage_result_current_state_and_candidate_restore_compact_subwave_arrays():
    pg_analysis_service.clear_all()

    err, analysis_job_id = pg_analysis_service.create_job_placeholder(
        payload=root_payload,
    )
    assert err is None
    assert analysis_job_id > 0

    elliott_wave = _build_elliott_wave_with_shared_subwave_arrays()
    detect_result = DetectResult(err=None, elliott_wave_set={elliott_wave})

    err, affected_rows = pg_analysis_service.update_job_result(id=analysis_job_id, result=detect_result)
    assert err is None
    assert affected_rows > 0

    err, affected_rows = pg_analysis_service.update_job_current_state(
        id=analysis_job_id,
        current_result=detect_result,
        current_passed=[DNextsEnumCheckType.rules],
    )
    assert err is None
    assert affected_rows > 0

    err, analysis_candidate_id = pg_analysis_service.save_candidate_item(
        ana_job_id=analysis_job_id,
        wave_option=elliott_wave.wave_option,
        elliott_wave=elliott_wave,
        error_type=DNextsEnumCheckType.rules,
        error_desc=None,
    )
    assert err is None
    assert analysis_candidate_id > 0

    with get_session() as session:
        row = session.execute(
            text(
                """
                SELECT result, current_result
                FROM analysis_jobs
                WHERE id = :id
                """
            ),
            {"id": analysis_job_id},
        ).mappings().first()
        candidate_row = session.execute(
            text(
                """
                SELECT elliott_wave
                FROM analysis_candidates
                WHERE id = :id
                """
            ),
            {"id": analysis_candidate_id},
        ).mappings().first()

    result_payload = _json_value(row["result"])["elliott_wave_set"][0]
    current_result_payload = _json_value(row["current_result"])["elliott_wave_set"][0]
    candidate_payload = _json_value(candidate_row["elliott_wave"])
    _assert_compact_elliott_wave_payload(result_payload)
    _assert_compact_elliott_wave_payload(current_result_payload)
    _assert_compact_elliott_wave_payload(candidate_payload)

    ana_job: AnalysisJobs = pg_analysis_service.get_job_by_id(id=analysis_job_id)
    result_elliott_wave = next(iter(ana_job.result.elliott_wave_set))
    current_elliott_wave = next(iter(ana_job.current_result.elliott_wave_set))
    _assert_elliott_wave_arrays_restored(elliott_wave, result_elliott_wave)
    _assert_elliott_wave_arrays_restored(elliott_wave, current_elliott_wave)

    analysis_candidate: AnalysisCandidates = pg_analysis_service.get_candidate_by_id(id=analysis_candidate_id)
    _assert_elliott_wave_arrays_restored(elliott_wave, analysis_candidate.elliott_wave)


if __name__ == "__main__":
    test_save_candidate_item()
