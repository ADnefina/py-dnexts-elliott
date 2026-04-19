import json
import os
from datetime import datetime, timezone
from typing import Any, Optional

from dnextsutils import YmlConfigUtil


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

        return bool(YmlConfigUtil.load_bool("log.analysis.enabled", False))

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

        pattern = YmlConfigUtil.load_string("log.analysis.file", "logs/analysis-events-{date}.jsonl")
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
