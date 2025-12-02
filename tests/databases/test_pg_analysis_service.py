from entities.analysis_candidates import AnalysisCandidates
from entities.analysis_jobs import AnalysisJobs
from enums.enum_check_type import EnumCheckType
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_wave_category import EnumWaveCategory
from enums.enum_wave_type import EnumWaveType
from enums.enum_timeframe import EnumTimeframe
from models.detect_result import DetectResult
from models.elliott_wave import ElliottWave, get_empty_elliott_wave
from models.job_payload import JobPayload
from options.wave_option import WaveOption
from services.data.pg_analysis_service import PgAnalysisService

pg_analysis_service = PgAnalysisService()
root_payload = JobPayload(
    market_trend=EnumMarketTrend.UPTREND,
    wave_category=EnumWaveCategory.MOTIVE,
    wave_type=EnumWaveType.IMPULSE,
    pair="BTC/USDT",
    exchange="binance",
    timeframe=EnumTimeframe.one_week,
    timeframe_stop=EnumTimeframe.one_hour,
    skip=15,
    timestamp_start=1636329600000,
    timestamp_end=1737619200000,
)


def test_create_job_placeholder():
    pg_analysis_service.clear_all()

    err, analysis_job_id = pg_analysis_service.create_job_placeholder(
        parent_candidate_id=None,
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
        parent_candidate_id=None,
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
        parent_candidate_id=None,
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
        parent_candidate_id=None,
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
        parent_candidate_id=None,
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
        error_type=EnumCheckType.rules,
        error_desc=error_desc,
    )

    analysis_candidate: AnalysisCandidates = pg_analysis_service.get_candidate_by_id(id=analysis_candidate_id)
    assert analysis_candidate
    assert analysis_candidate.id == analysis_candidate_id
    assert analysis_candidate.error_type == EnumCheckType.rules
    assert analysis_candidate.error_desc == error_desc


def test_save_candidate_item():
    pg_analysis_service.clear_all()

    err, analysis_job_id = pg_analysis_service.create_job_placeholder(
        parent_candidate_id=None,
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
    error_type = EnumCheckType.rules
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
    assert analysis_candidate.error_type == EnumCheckType.rules
    assert analysis_candidate.error_desc == error_desc


if __name__ == "__main__":
    test_save_candidate_item()
