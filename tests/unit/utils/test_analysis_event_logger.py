import json

from dnextsutils.enums import DNextsEnumTimeframe

from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from utils.analysis_event_logger import AnalysisEventLogger
from utils.analysis_log_context import (
    payload_context,
    prefix_embedded_timestamp_range,
    prefix_timestamp_range,
    timestamp_range_text,
)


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


def test_analysis_event_logger_adds_beijing_timestamp_ranges(tmp_path):
    path = tmp_path / "events.jsonl"
    AnalysisEventLogger.configure_for_tests(enabled=True, path=str(path), run_id="test-run")

    try:
        AnalysisEventLogger.emit(
            "UNIT_EVENT",
            {
                "timestamp_start": 1775368800000,
                "timestamp_end": 1775653200000,
                "wave_timestamp_start": 1775368800000,
                "wave_timestamp_end": 1775653200000,
                "df_timestamp_start": "1775368800000",
                "df_timestamp_end": "1775653200000",
            },
        )
    finally:
        AnalysisEventLogger.reset_for_tests()

    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    row = rows[0]
    assert row["timestamp_start_text"] == "2026-04-05 14:00:00"
    assert row["timestamp_end_text"] == "2026-04-08 21:00:00"
    assert row["timestamp_range"] == "[2026-04-05 14:00:00 ~ 2026-04-08 21:00:00]"
    assert row["wave_timestamp_range"] == "[2026-04-05 14:00:00 ~ 2026-04-08 21:00:00]"
    assert row["df_timestamp_range"] == "[2026-04-05 14:00:00 ~ 2026-04-08 21:00:00]"


def test_payload_context_contains_filterable_business_fields():
    payload = JobPayload(
        log_run_id="run-1",
        log_scan_id="scan-1",
        log_attempt_id="attempt-1",
        compute_window_level="normal",
        compute_window_min=15,
        compute_window_max=256,
        market_trend=DNextsEnumMarketTrend.UPTREND,
        wave_category=DNextsEnumWaveCategory.MOTIVE,
        wave_type=DNextsEnumWaveType.IMPULSE,
        pair="BTC/USDT",
        exchange="binance-futures",
        timeframe=DNextsEnumTimeframe.one_hour,
        timeframe_stop=DNextsEnumTimeframe.fifteen_minutes,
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
        timeframe=DNextsEnumTimeframe.one_hour,
        timeframe_stop=DNextsEnumTimeframe.fifteen_minutes,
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


def test_timestamp_range_text_formats_beijing_range_for_text_logs():
    assert timestamp_range_text(1775368800000, 1775653200000) == "[2026-04-05 14:00:00 ~ 2026-04-08 21:00:00]"
    assert (
        prefix_timestamp_range("message", 1775368800000, 1775653200000)
        == "[2026-04-05 14:00:00 ~ 2026-04-08 21:00:00] message"
    )
    assert prefix_timestamp_range("message", 0, 1775653200000) == "message"


def test_prefix_embedded_timestamp_range_parses_existing_log_messages():
    msg = "detect failed, timestamp_start=1775368800000, timestamp_end=1775653200000, err=bad"
    wave_msg = "rule failed, wave_timestamp_start=1775368800000, wave_timestamp_end=1775653200000"

    assert prefix_embedded_timestamp_range(msg) == (
        "[2026-04-05 14:00:00 ~ 2026-04-08 21:00:00] "
        "detect failed, timestamp_start=1775368800000, timestamp_end=1775653200000, err=bad"
    )
    assert prefix_embedded_timestamp_range(wave_msg) == (
        "[2026-04-05 14:00:00 ~ 2026-04-08 21:00:00] "
        "rule failed, wave_timestamp_start=1775368800000, wave_timestamp_end=1775653200000"
    )
    assert prefix_embedded_timestamp_range("no timestamp here") == "no timestamp here"
