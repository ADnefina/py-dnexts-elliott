from __future__ import annotations

from typing import Iterable, Optional, Type

import numpy as np
import pandas as pd

from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumMarketTrend
from dnextsutils.enums import DNextsEnumWaveCategory
from dnextsutils.enums import DNextsEnumWaveResult
from dnextsutils.enums import DNextsEnumWaveType
from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload
from rules.geometries.diagonal_geometry_checker import DiagonalGeometryChecker
from rules.geometries.triangle_geometry_base_checker_v2 import TriangleGeometryBaseCheckerV2
from rules.rule_validator import RuleValidator
from rules.wave_rule import WaveRule
from waves.mono_wave_down import MonoWaveDown
from waves.mono_wave_up import MonoWaveUp


def unique_waves(waves: Iterable[Optional[ElliottWave]]) -> list[ElliottWave]:
    unique_set = set()
    for wave in waves:
        if wave and wave not in unique_set:
            unique_set.add(wave)
    return list(unique_set)


def filter_valid_waves(
    *,
    waves: Iterable[Optional[ElliottWave]],
    job_payload: JobPayload,
    wave_rule: WaveRule,
    geometry_checker: Optional[Type[DiagonalGeometryChecker] | Type[TriangleGeometryBaseCheckerV2]] = None,
) -> list[ElliottWave]:
    valid_waves = []
    for wave in unique_waves(waves):
        err, rules_ok = RuleValidator(elliott_wave=wave, job_payload=job_payload).check_rule(wave_rule=wave_rule)
        if err or not rules_ok:
            continue

        if geometry_checker is not None:
            checker = geometry_checker(elliott_wave=wave)
            if isinstance(checker, TriangleGeometryBaseCheckerV2):
                geometry_result = checker.validate()
            else:
                geometry_result = checker.check_all_rules()
            if not geometry_result.get("result"):
                continue

        valid_waves.append(wave)

    return valid_waves


def build_manual_elliott_wave(
    *,
    points: list[float],
    market_trend: DNextsEnumMarketTrend,
    wave_type: DNextsEnumWaveType,
    wave_category: DNextsEnumWaveCategory,
    timeframe: DNextsEnumTimeframe,
    start_timestamp: int = 1744502400000,
    step_ms: int = 604800000,
) -> ElliottWave:
    timestamps = np.array([start_timestamp + i * step_ms for i in range(len(points))], dtype=np.int64)
    values = np.array(points, dtype=float)

    if market_trend == DNextsEnumMarketTrend.UPTREND:
        wave_classes = [MonoWaveUp, MonoWaveDown, MonoWaveUp, MonoWaveDown, MonoWaveUp]
    else:
        wave_classes = [MonoWaveDown, MonoWaveUp, MonoWaveDown, MonoWaveUp, MonoWaveDown]

    subwaves = []
    for idx, wave_class in enumerate(wave_classes):
        subwaves.append(
            wave_class(
                opens=values,
                highs=values,
                lows=values,
                closes=values,
                timestamps=timestamps,
                idx_start=idx,
                pivot_timestamp=int(timestamps[idx + 1]),
            )
        )

    return ElliottWave(
        market_trend=market_trend,
        wave_category=wave_category,
        wave_type=wave_type,
        wave_result=DNextsEnumWaveResult.FULL_SUCCESSFUL,
        wave_option=None,
        timeframe=timeframe,
        wave_timestamp_start=int(timestamps[0]),
        wave_timestamp_end=int(timestamps[-1]),
        subwaves=subwaves,
    )


def build_valid_diagonal_wave(job_payload: JobPayload, wave_type: DNextsEnumWaveType) -> ElliottWave:
    if job_payload.market_trend == DNextsEnumMarketTrend.UPTREND:
        points = [100, 120, 105, 130, 120, 138]
    else:
        points = [138, 118, 135, 108, 122, 100]

    return build_manual_elliott_wave(
        points=points,
        market_trend=job_payload.market_trend,
        wave_type=wave_type,
        wave_category=DNextsEnumWaveCategory.MOTIVE,
        timeframe=job_payload.timeframe,
    )


def dataframe_from_wave_points(
    *,
    points: list[float],
    start_timestamp: int = 1744502400000,
    step_ms: int = 604800000,
) -> pd.DataFrame:
    rows = []
    for wave_idx in range(len(points) - 1):
        start_price = float(points[wave_idx])
        end_price = float(points[wave_idx + 1])
        for offset, price in enumerate([start_price, end_price]):
            rows.append(
                {
                    "timestamp": start_timestamp + (wave_idx * 2 + offset) * step_ms,
                    "open": price,
                    "high": price,
                    "low": price,
                    "close": price,
                    "wave_id": wave_idx + 1,
                }
            )
    return pd.DataFrame(rows)


def build_valid_contracting_triangle_wave(job_payload: JobPayload) -> ElliottWave:
    if job_payload.market_trend == DNextsEnumMarketTrend.UPTREND:
        points = [100, 180, 110, 170, 120, 150]
    else:
        points = [180, 100, 170, 110, 160, 130]

    return build_manual_elliott_wave(
        points=points,
        market_trend=job_payload.market_trend,
        wave_type=DNextsEnumWaveType.TRIANGLE_CONTRACTING,
        wave_category=DNextsEnumWaveCategory.CORRECTIVE,
        timeframe=job_payload.timeframe,
    )


def build_valid_expanding_triangle_wave(job_payload: JobPayload) -> ElliottWave:
    if job_payload.market_trend == DNextsEnumMarketTrend.UPTREND:
        points = [90, 110, 70, 130, 50, 150]
    else:
        points = [110, 90, 130, 70, 150, 50]

    return build_manual_elliott_wave(
        points=points,
        market_trend=job_payload.market_trend,
        wave_type=DNextsEnumWaveType.TRIANGLE_EXPANDING,
        wave_category=DNextsEnumWaveCategory.CORRECTIVE,
        timeframe=job_payload.timeframe,
    )
