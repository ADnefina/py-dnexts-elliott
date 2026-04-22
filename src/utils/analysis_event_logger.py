import json
import os
from datetime import datetime, timezone
from typing import Any, Optional

from dnextsutils.utils import DNextsDatetimeUtil, DNextsYmlConfigUtil


class AnalysisEventLogger:
    """
    Write machine-readable analysis events as JSONL.

    The scanner uses Ray workers, so the writer must be process-safe enough for
    independent processes. Each event is serialized to one JSON line and written
    with O_APPEND in a single os.write call. This keeps each record self-contained
    and makes log analysis possible without reading the database.
    """

    _enabled_override: Optional[bool] = None
    _path_override: Optional[str] = None
    _run_id_override: Optional[str] = None

    @classmethod
    def configure_for_tests(
        cls,
        *,
        enabled: Optional[bool] = None,
        path: Optional[str] = None,
        run_id: Optional[str] = None,
    ) -> None:
        cls._enabled_override = enabled
        cls._path_override = path
        cls._run_id_override = run_id

    @classmethod
    def reset_for_tests(cls) -> None:
        cls._enabled_override = None
        cls._path_override = None
        cls._run_id_override = None

    @classmethod
    def is_enabled(cls) -> bool:
        if cls._enabled_override is not None:
            return bool(cls._enabled_override)

        env_value = os.getenv("ANALYSIS_EVENT_LOG_ENABLED")
        if env_value is not None:
            return env_value.strip().lower() in {"1", "true", "yes", "on"}

        return bool(DNextsYmlConfigUtil.load_bool("log.analysis.enabled", False))

    @classmethod
    def current_run_id(cls) -> str:
        if cls._run_id_override:
            return cls._run_id_override

        env_value = os.getenv("ANALYSIS_EVENT_RUN_ID")
        if env_value:
            return env_value

        return f"{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"

    @classmethod
    def event_file_path(cls) -> str:
        if cls._path_override:
            return cls._path_override

        env_value = os.getenv("ANALYSIS_EVENT_LOG_FILE")
        if env_value:
            return env_value

        pattern = DNextsYmlConfigUtil.load_string("log.analysis.file", "logs/analysis-events-{date}.jsonl")
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        return pattern.replace("{date}", today)

    @classmethod
    def emit(
        cls,
        event: str,
        payload: Optional[dict[str, Any]] = None,
        *,
        level: str = "INFO",
    ) -> None:
        if not cls.is_enabled():
            return

        record = {
            "event": str(event),
            "level": str(level).upper(),
            "run_id": cls.current_run_id(),
            "logged_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "pid": os.getpid(),
        }
        if payload:
            record.update(_json_safe(payload))
        _add_timestamp_display_fields(record)

        line = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
        encoded = line.encode("utf-8")

        path = cls.event_file_path()
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)

        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        try:
            os.write(fd, encoded)
        finally:
            os.close(fd)


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(v) for v in value]
    if hasattr(value, "value"):
        return value.value
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def _add_timestamp_display_fields(record: dict[str, Any]) -> None:
    """
    Keep millisecond timestamps for filtering, and add Beijing-time strings for
    offline reading. The common start/end pairs cover scan payloads, candidate
    waves and dataframe query windows.
    """
    timezone_str = DNextsYmlConfigUtil.load_string("log.analysis.local_timezone", "Asia/Shanghai")
    fmt = "%Y-%m-%d %H:%M:%S"

    for key, value in list(record.items()):
        if not str(key).endswith("timestamp_start") and not str(key).endswith("timestamp_end"):
            continue
        formatted = _format_timestamp_display(value, timezone_str=timezone_str, fmt=fmt)
        if formatted is not None:
            record[f"{key}_text"] = formatted

    _add_timestamp_range(record, "timestamp", timezone_str=timezone_str, fmt=fmt)
    _add_timestamp_range(record, "wave_timestamp", timezone_str=timezone_str, fmt=fmt)
    _add_timestamp_range(record, "df_timestamp", timezone_str=timezone_str, fmt=fmt)


def _add_timestamp_range(record: dict[str, Any], prefix: str, *, timezone_str: str, fmt: str) -> None:
    start = _format_timestamp_display(record.get(f"{prefix}_start"), timezone_str=timezone_str, fmt=fmt)
    end = _format_timestamp_display(record.get(f"{prefix}_end"), timezone_str=timezone_str, fmt=fmt)
    if start is not None and end is not None:
        record[f"{prefix}_range"] = f"[{start} ~ {end}]"


def _format_timestamp_display(value: Any, *, timezone_str: str, fmt: str) -> Optional[str]:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        timestamp = value
    elif isinstance(value, str) and value.isdigit():
        timestamp = int(value)
    else:
        return None

    if timestamp <= 0:
        return None
    return DNextsDatetimeUtil.format_timestamp(timestamp, timezone_str=timezone_str, fmt=fmt)
