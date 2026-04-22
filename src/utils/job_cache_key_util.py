import hashlib
import json
from typing import Any

from dnextsutils.enums import get_dnexts_enum_timeframe_value
from dnextsutils.utils import DNextsYmlConfigUtil
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import to_dnexts_enum_wave_type
from models.job_payload import JobPayload


def _enum_value(value: Any):
    return get_dnexts_enum_timeframe_value(value) if value is not None else None


class JobCacheKeyUtil:
    @staticmethod
    def build(payload: JobPayload) -> str:
        wave_type = to_dnexts_enum_wave_type(payload.wave_type)

        child_label = None
        if payload.child_label is not None:
            child_label = payload.child_label.value if hasattr(payload.child_label, "value") else str(payload.child_label)

        pivot = payload.pivot_timestamp_dict
        if pivot is not None:
            pivot = {
                str(_enum_value(k)): [int(x) for x in v]
                for k, v in sorted(pivot.items(), key=lambda item: str(_enum_value(item[0])))
            }

        material = {
            "compute_window_level": payload.compute_window_level,
            "compute_window_min": int(payload.compute_window_min or 0),
            "compute_window_max": int(payload.compute_window_max or 0),
            "pair": payload.pair.strip().lower() if isinstance(payload.pair, str) else payload.pair,
            "exchange": payload.exchange.strip().lower() if isinstance(payload.exchange, str) else payload.exchange,
            "timeframe": _enum_value(payload.timeframe),
            "timeframe_stop": _enum_value(payload.timeframe_stop),
            "timestamp_start": int(payload.timestamp_start or 0),
            "timestamp_end": int(payload.timestamp_end or 0),
            "target_wave_type": wave_type.value if wave_type else str(payload.wave_type),
            "market_trend": (
                payload.market_trend.value if isinstance(payload.market_trend, DNextsEnumMarketTrend) else str(payload.market_trend)
            ),
            "child_label": child_label,
            "skip": int(payload.skip or 0),
            "pivot_timestamp_dict": pivot,
            "head_trimming_search": bool(DNextsYmlConfigUtil.load_bool("scan.config.head_trimming_search", False)),
            "check_geometries": bool(DNextsYmlConfigUtil.load_bool("scan.config.check_geometries", False)),
            "min_candles": int(DNextsYmlConfigUtil.load_int("scan.config.min_candles", 3)),
            "mono_wave_end_cache": bool(DNextsYmlConfigUtil.load_bool("scan.config.mono_wave_end_cache", False)),
            "wave_option_generator_version": DNextsYmlConfigUtil.load_string("scan.config.wave_option_generator_version", "v1"),
            "rule_version": DNextsYmlConfigUtil.load_string("scan.config.rule_version", "v1"),
            "algorithm_version": DNextsYmlConfigUtil.load_string("scan.config.algorithm_version", "v1"),
        }

        raw = json.dumps(material, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
