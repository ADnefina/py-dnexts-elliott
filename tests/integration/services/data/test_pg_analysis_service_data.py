import pytest

from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumCheckType
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumSubwaveLabel
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveType
from models.elliott_wave import get_empty_elliott_wave
from models.job_payload import JobPayload
from options.wave_option import WaveOption
from services.data.pg_analysis_service import PgAnalysisService
from utils.job_cache_key_util import JobCacheKeyUtil


@pytest.fixture()
def pg_analysis_service():
    service = PgAnalysisService()
    service.clear_all()
    yield service
    service.clear_all()


def make_payload(**changes):
    data = {
        "market_trend": DNextsEnumMarketTrend.UPTREND,
        "wave_category": DNextsEnumWaveCategory.MOTIVE,
        "wave_type": DNextsEnumWaveType.IMPULSE,
        "pair": "BTC/USDT",
        "exchange": "binance",
        "timeframe": DNextsEnumTimeframe.one_week,
        "timeframe_stop": DNextsEnumTimeframe.one_hour,
        "skip": 15,
        "timestamp_start": 1636329600000,
        "timestamp_end": 1737619200000,
    }
    data.update(changes)
    return JobPayload(**data)


def create_job(service: PgAnalysisService, payload: JobPayload | None = None):
    err, job_id = service.create_job_placeholder(payload=payload or make_payload())
    assert err is None
    assert job_id > 0
    return job_id


def make_wave_option(index: int) -> WaveOption:
    return WaveOption(index, index + 1, index + 2, index + 3, index + 4)


def make_elliott_wave(wave_option: WaveOption):
    elliott_wave = get_empty_elliott_wave(
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_category=DNextsEnumWaveCategory.MOTIVE,
        wave_type=DNextsEnumWaveType.IMPULSE,
        timeframe=DNextsEnumTimeframe.one_week,
    )
    elliott_wave.wave_option = wave_option
    elliott_wave.wave_timestamp_start = 1636329600000
    elliott_wave.wave_timestamp_end = 1737619200000
    return elliott_wave


def test_create_job_placeholder_uses_job_cache_key_conflict(pg_analysis_service):
    payload = make_payload(pair=" BTC/USDT ", exchange=" Binance ")

    first_job_id = create_job(pg_analysis_service, payload)
    second_job_id = create_job(pg_analysis_service, payload)

    assert second_job_id == first_job_id

    job = pg_analysis_service.get_job_by_id(first_job_id)
    assert job.job_cache_key == JobCacheKeyUtil.build(payload)
    assert job.pair == "btc/usdt"
    assert job.exchange == "binance"
    assert job.timeframe == DNextsEnumTimeframe.one_week.value


def test_create_job_placeholder_creates_distinct_jobs_for_distinct_safe_cache_keys(pg_analysis_service):
    base_job_id = create_job(pg_analysis_service, make_payload(skip=15))
    changed_skip_job_id = create_job(pg_analysis_service, make_payload(skip=16))
    changed_child_label_job_id = create_job(
        pg_analysis_service,
        make_payload(
            child_label=DNextsEnumSubwaveLabel.WAVE1,
            parent_job_id=base_job_id,
            parent_candidate_id=12345,
        ),
    )

    assert changed_skip_job_id != base_job_id
    assert changed_child_label_job_id not in {base_job_id, changed_skip_job_id}

    keys = {
        pg_analysis_service.get_job_by_id(base_job_id).job_cache_key,
        pg_analysis_service.get_job_by_id(changed_skip_job_id).job_cache_key,
        pg_analysis_service.get_job_by_id(changed_child_label_job_id).job_cache_key,
    }
    assert len(keys) == 3


def test_create_job_placeholder_accepts_json_style_child_label_and_pivot_values(pg_analysis_service):
    payload = make_payload(
        child_label=DNextsEnumSubwaveLabel.WAVE1.value,
        pivot_timestamp_dict={
            DNextsEnumTimeframe.one_week: [
                1636329600000,
                1640995200000,
                1643673600000,
                1646092800000,
                1648771200000,
                1651363200000,
            ]
        },
    )

    job_id = create_job(pg_analysis_service, payload)

    assert pg_analysis_service.get_job_by_id(job_id).job_cache_key == JobCacheKeyUtil.build(payload)


def test_create_job_placeholder_rejects_invalid_payload(pg_analysis_service):
    err, job_id = pg_analysis_service.create_job_placeholder(payload=None)

    assert "invalid payload" in err
    assert job_id == -1

    err, job_id = pg_analysis_service.create_job_placeholder(payload=make_payload(timestamp_start=0))
    assert "invalid payload.timestamp_start" in err
    assert job_id == -1


def test_bulk_create_candidate_placeholders_pages_deduplicates_and_is_idempotent(pg_analysis_service):
    job_id = create_job(pg_analysis_service)
    wave_options = [
        make_wave_option(0),
        make_wave_option(1),
        make_wave_option(0),
        make_wave_option(2),
        make_wave_option(3),
    ]

    err, first_id_map = pg_analysis_service.bulk_create_candidate_placeholders(
        ana_job_id=job_id,
        wave_options=wave_options,
        page_size=2,
    )
    assert err is None
    assert set(first_id_map.keys()) == {opt.string_values for opt in wave_options}
    assert len(first_id_map) == 4
    assert all(candidate_id > 0 for candidate_id in first_id_map.values())

    err, second_id_map = pg_analysis_service.bulk_create_candidate_placeholders(
        ana_job_id=job_id,
        wave_options=list(reversed(wave_options)),
        page_size=2,
    )
    assert err is None
    assert second_id_map == first_id_map


def test_bulk_create_candidate_placeholders_rejects_invalid_inputs(pg_analysis_service):
    job_id = create_job(pg_analysis_service)

    err, candidate_id_map = pg_analysis_service.bulk_create_candidate_placeholders(
        ana_job_id=job_id,
        wave_options=[object()],
    )
    assert "invalid wave_option" in err
    assert candidate_id_map == {}

    err, candidate_id_map = pg_analysis_service.bulk_create_candidate_placeholders(
        ana_job_id=job_id,
        wave_options=[make_wave_option(0)],
        page_size=0,
    )
    assert "invalid page_size" in err
    assert candidate_id_map == {}


def test_bulk_upsert_candidate_results_pages_deduplicates_and_updates_existing_rows(pg_analysis_service):
    job_id = create_job(pg_analysis_service)
    first_wave = make_elliott_wave(make_wave_option(0))
    second_wave = make_elliott_wave(make_wave_option(1))
    duplicate_first_wave = make_elliott_wave(make_wave_option(0))

    err, first_id_map = pg_analysis_service.bulk_upsert_candidate_results(
        ana_job_id=job_id,
        candidate_items=[
            {
                "elliott_wave": first_wave,
                "error_type": DNextsEnumCheckType.rules,
                "error_desc": "first rules error",
            },
            {
                "elliott_wave": second_wave,
                "error_type": DNextsEnumCheckType.children,
                "error_desc": "second children error",
            },
            {
                "elliott_wave": duplicate_first_wave,
                "error_type": DNextsEnumCheckType.geometries,
                "error_desc": "duplicate should be ignored",
            },
        ],
        page_size=1,
    )

    assert err is None
    assert set(first_id_map.keys()) == {first_wave.wave_option.string_values, second_wave.wave_option.string_values}

    first_candidate = pg_analysis_service.get_candidate_by_id(first_id_map[first_wave.wave_option.string_values])
    assert first_candidate.error_type == DNextsEnumCheckType.rules
    assert first_candidate.error_desc == "first rules error"
    assert isinstance(first_candidate.elliott_wave.wave_option, WaveOption)
    assert first_candidate.elliott_wave.wave_option == first_wave.wave_option

    err, second_id_map = pg_analysis_service.bulk_upsert_candidate_results(
        ana_job_id=job_id,
        candidate_items=[
            {
                "elliott_wave": first_wave,
                "error_type": DNextsEnumCheckType.geometries,
                "error_desc": "updated geometries error",
            },
            {
                "elliott_wave": second_wave,
                "error_type": None,
                "error_desc": None,
            },
        ],
        page_size=1,
    )

    assert err is None
    assert second_id_map == first_id_map

    first_candidate = pg_analysis_service.get_candidate_by_id(first_id_map[first_wave.wave_option.string_values])
    second_candidate = pg_analysis_service.get_candidate_by_id(first_id_map[second_wave.wave_option.string_values])
    assert first_candidate.error_type == DNextsEnumCheckType.geometries
    assert first_candidate.error_desc == "updated geometries error"
    assert second_candidate.error_type is None
    assert second_candidate.error_desc is None


def test_bulk_upsert_candidate_results_rejects_invalid_inputs(pg_analysis_service):
    job_id = create_job(pg_analysis_service)

    err, candidate_id_map = pg_analysis_service.bulk_upsert_candidate_results(
        ana_job_id=job_id,
        candidate_items=[{"elliott_wave": object(), "error_type": DNextsEnumCheckType.rules, "error_desc": "bad"}],
    )
    assert "invalid elliott_wave" in err
    assert candidate_id_map == {}

    invalid_wave = make_elliott_wave(make_wave_option(0))
    err, candidate_id_map = pg_analysis_service.bulk_upsert_candidate_results(
        ana_job_id=job_id,
        candidate_items=[{"elliott_wave": invalid_wave, "error_type": "not-a-check-type", "error_desc": "bad"}],
    )
    assert "invalid error_type" in err
    assert candidate_id_map == {}

    err, candidate_id_map = pg_analysis_service.bulk_upsert_candidate_results(
        ana_job_id=job_id,
        candidate_items=[{"elliott_wave": invalid_wave, "error_type": DNextsEnumCheckType.rules, "error_desc": "bad"}],
        page_size=0,
    )
    assert "invalid page_size" in err
    assert candidate_id_map == {}
