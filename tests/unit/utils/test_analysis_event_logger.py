import json

from dnextsutils import EnumTimeframe

from enums.enum_market_trend import EnumMarketTrend
from enums.enum_wave_category import EnumWaveCategory
from enums.enum_wave_type import EnumWaveType
from models.job_payload import JobPayload
from utils.analysis_event_logger import AnalysisEventLogger
from utils.analysis_log_context import payload_context


def test_analysis_event_logger_writes_jsonl(tmp_path):
    path = tmp_path / "events.jsonl"
    AnalysisEventLogger.configure_for_tests(enabled=True, path=str(path), run_id="test-run")

    try:
        AnalysisEventLogger.emit("UNIT_EVENT", {"pair": "BTC/USDT", "timeframe": "1h"})
    finally:
        AnalysisEventLogger.reset_for_tests()

    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 1
    assert rows[0]["event"] == "UNIT_EVENT"
    assert rows[0]["run_id"] == "test-run"
    assert rows[0]["pair"] == "BTC/USDT"
    assert rows[0]["timeframe"] == "1h"
    assert "logged_at_utc" in rows[0]
    assert "pid" in rows[0]


def test_analysis_event_logger_can_be_disabled(tmp_path):
    path = tmp_path / "events.jsonl"
    AnalysisEventLogger.configure_for_tests(enabled=False, path=str(path), run_id="test-run")

    try:
        AnalysisEventLogger.emit("UNIT_EVENT", {"pair": "BTC/USDT"})
    finally:
        AnalysisEventLogger.reset_for_tests()

    assert not path.exists()


def test_payload_context_contains_filterable_business_fields():
    payload = JobPayload(
        log_run_id="run-1",
        log_scan_id="scan-1",
        log_attempt_id="attempt-1",
        compute_window_level="normal",
        compute_window_min=15,
        compute_window_max=256,
        market_trend=EnumMarketTrend.UPTREND,
        wave_category=EnumWaveCategory.MOTIVE,
        wave_type=EnumWaveType.IMPULSE,
        pair="BTC/USDT",
        exchange="binance-futures",
        timeframe=EnumTimeframe.one_hour,
        timeframe_stop=EnumTimeframe.fifteen_minutes,
        skip=15,
        timestamp_start=1775368800000,
        timestamp_end=1775653200000,
        job_id=41765,
    )

    context = payload_context(payload, structure="ImpulseStructure")

    assert context["run_id"] == "run-1"
    assert context["scan_id"] == "scan-1"
    assert context["attempt_id"] == "attempt-1"
    assert context["job_id"] == 41765
    assert context["pair"] == "BTC/USDT"
    assert context["exchange"] == "binance-futures"
    assert context["wave_type"] == "IMPULSE"
    assert context["timeframe"] == "1h"
    assert context["timeframe_stop"] == "15m"
    assert context["structure"] == "ImpulseStructure"
    assert context["timestamp_start_utc"] == "2026-04-05T06:00:00Z"
    assert context["timestamp_end_utc"] == "2026-04-08T13:00:00Z"


def test_payload_context_does_not_override_logger_run_id_when_payload_has_none(tmp_path):
    path = tmp_path / "events.jsonl"
    payload = JobPayload(
        pair="BTC/USDT",
        exchange="binance-futures",
        timeframe=EnumTimeframe.one_hour,
        timeframe_stop=EnumTimeframe.fifteen_minutes,
        timestamp_start=1775368800000,
        timestamp_end=1775653200000,
    )
    AnalysisEventLogger.configure_for_tests(enabled=True, path=str(path), run_id="fallback-run")

    try:
        AnalysisEventLogger.emit("UNIT_EVENT", payload_context(payload))
    finally:
        AnalysisEventLogger.reset_for_tests()

    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows[0]["run_id"] == "fallback-run"
