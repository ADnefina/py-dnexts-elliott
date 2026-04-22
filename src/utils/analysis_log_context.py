from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

from dnextsutils.enums import get_dnexts_enum_timeframe_value
from dnextsutils.utils import DNextsDatetimeUtil, DNextsYmlConfigUtil

from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload


def timestamp_fields(prefix: str, timestamp: Any) -> dict[str, Any]:
    if not isinstance(timestamp, int) or timestamp <= 0:
        return {
            prefix: timestamp,
            f"{prefix}_utc": None,
            f"{prefix}_local": None,
        }

    utc_dt = datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc)
    timezone_name = DNextsYmlConfigUtil.load_string("log.analysis.local_timezone", "Asia/Shanghai")
    try:
        local_tz = ZoneInfo(timezone_name)
    except Exception:
        local_tz = ZoneInfo("Asia/Shanghai")

    return {
        prefix: int(timestamp),
        f"{prefix}_utc": utc_dt.isoformat().replace("+00:00", "Z"),
        f"{prefix}_local": utc_dt.astimezone(local_tz).isoformat(),
    }


def timestamp_range_text(timestamp_start: Any, timestamp_end: Any) -> Optional[str]:
    if not isinstance(timestamp_start, int) or not isinstance(timestamp_end, int):
        return None
    if timestamp_start <= 0 or timestamp_end <= 0:
        return None

    timezone_name = DNextsYmlConfigUtil.load_string("log.analysis.local_timezone", "Asia/Shanghai")
    fmt = "%Y-%m-%d %H:%M:%S"
    return (
        f"[{DNextsDatetimeUtil.format_timestamp(timestamp_start, timezone_str=timezone_name, fmt=fmt)} ~ "
        f"{DNextsDatetimeUtil.format_timestamp(timestamp_end, timezone_str=timezone_name, fmt=fmt)}]"
    )


def prefix_timestamp_range(message: str, timestamp_start: Any, timestamp_end: Any) -> str:
    range_text = timestamp_range_text(timestamp_start=timestamp_start, timestamp_end=timestamp_end)
    if range_text is None:
        return message
    return f"{range_text} {message}"


def prefix_embedded_timestamp_range(message: str) -> str:
    """
    Prefix a plain DNextsLogUtil message when it already contains timestamp_start and
    timestamp_end values. This keeps older f-string logs readable without
    changing their existing diagnostic payload.
    """
    if not isinstance(message, str):
        return message
    if re.match(r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} ~ ", message):
        return message

    for start_key, end_key in (
        ("timestamp_start", "timestamp_end"),
        ("timestamps_start", "timestamps_end"),
        ("wave_timestamp_start", "wave_timestamp_end"),
        ("wave5_timestamp_start", "wave5_timestamp_extreme"),
    ):
        match = re.search(rf"{start_key}=([0-9]+),\s*{end_key}=([0-9]+)", message)
        if match:
            return prefix_timestamp_range(message, int(match.group(1)), int(match.group(2)))

    return message


def payload_context(payload: Optional[JobPayload], **extra: Any) -> dict[str, Any]:
    if not isinstance(payload, JobPayload):
        return dict(extra)

    context = {
        "scan_id": getattr(payload, "log_scan_id", None),
        "attempt_id": getattr(payload, "log_attempt_id", None),
        "job_id": payload.job_id,
        "parent_job_id": payload.parent_job_id,
        "parent_candidate_id": payload.parent_candidate_id,
        "pair": payload.pair,
        "exchange": payload.exchange,
        "market_trend": _enum_value(payload.market_trend),
        "wave_category": _enum_value(payload.wave_category),
        "wave_type": _enum_value(payload.wave_type),
        "timeframe": _enum_value(payload.timeframe),
        "timeframe_stop": _enum_value(payload.timeframe_stop),
        "child_timeframe": _enum_value(payload.child_timeframe),
        "child_label": _enum_value(payload.child_label),
        "child_label_name": getattr(payload, "child_label_wave_name", None),
        "skip": payload.skip,
        "compute_window_level": payload.compute_window_level,
        "compute_window_min": payload.compute_window_min,
        "compute_window_max": payload.compute_window_max,
    }
    log_run_id = getattr(payload, "log_run_id", None)
    if log_run_id:
        context["run_id"] = log_run_id
    context.update(timestamp_fields("timestamp_start", payload.timestamp_start))
    context.update(timestamp_fields("timestamp_end", payload.timestamp_end))
    context.update(extra)
    return context


def wave_context(elliott_wave: Optional[ElliottWave], **extra: Any) -> dict[str, Any]:
    if not isinstance(elliott_wave, ElliottWave):
        return dict(extra)

    pivot_timestamps = elliott_wave.get_pivot_timestamps()
    context = {
        "candidate_id": elliott_wave.candidate_id,
        "wave_option": elliott_wave.wave_option.string_values if elliott_wave.wave_option else None,
        "wave_result": _enum_value(elliott_wave.wave_result),
        "wave_type": _enum_value(elliott_wave.wave_type),
        "timeframe": _enum_value(elliott_wave.timeframe),
        "pivot_timestamps": pivot_timestamps,
        "pivot_times_utc": [
            timestamp_fields("pivot", int(timestamp)).get("pivot_utc") for timestamp in pivot_timestamps
        ]
        if pivot_timestamps
        else None,
    }
    context.update(timestamp_fields("wave_timestamp_start", elliott_wave.wave_timestamp_start))
    context.update(timestamp_fields("wave_timestamp_end", elliott_wave.wave_timestamp_end))
    context.update(extra)
    return context


def result_summary(err: Optional[str], wave_set: Any) -> dict[str, Any]:
    wave_count = len(wave_set) if isinstance(wave_set, set) else 0
    return {
        "result": "SUCCESS" if err is None and wave_count > 0 else "FAIL" if err else "EMPTY",
        "wave_count": wave_count,
        "error_summary": summarize_error(err),
    }


def summarize_error(err: Optional[str], max_len: int = 500) -> Optional[str]:
    if err is None:
        return None
    text = str(err).replace("\n", " ").strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def _enum_value(value: Any) -> Any:
    if value is None:
        return None
    enum_value = get_dnexts_enum_timeframe_value(value)
    if enum_value is not None:
        return enum_value
    if hasattr(value, "value"):
        return value.value
    return str(value)
