import json
from pathlib import Path
from typing import List
from datetime import datetime
import pandas as pd

from models.elliott_wave import ElliottWave
from dnextsutils.enums import DNextsEnumTimeframe
from dnextsutils.enums import DNextsEnumWaveType
from models.job_payload import JobPayload
from rules.conditions.diagonal_ending_rule import DiagonalEndingRule
from rules.geometries.diagonal_geometry_checker import DiagonalGeometryChecker
from tests.fixtures.generators.generator_validation import (
    build_valid_diagonal_wave,
    dataframe_from_wave_points,
    filter_valid_waves,
)


class TradeDataDiagonalEndingGenerator:
    CACHE_FILE = Path(__file__).with_suffix(".json.tmp")

    @staticmethod
    def generate_valid_elliott_waves_with_cache(job_payload: JobPayload) -> List[ElliottWave]:
        elliott_waves: List[ElliottWave] = []
        #   从磁盘装载
        if TradeDataDiagonalEndingGenerator.CACHE_FILE.exists() and TradeDataDiagonalEndingGenerator.CACHE_FILE.stat().st_size > 0:
            with TradeDataDiagonalEndingGenerator.CACHE_FILE.open("r", encoding="utf-8") as f:
                json_list = json.load(f)
            # 转回对象数组
            if isinstance(json_list, list) and len(json_list) > 0:
                elliott_waves = [
                    wave
                    for wave in (ElliottWave.from_json(json.dumps(item)) for item in json_list)
                    if isinstance(wave, ElliottWave)
                ]
                elliott_waves = filter_valid_waves(
                    waves=elliott_waves,
                    job_payload=job_payload,
                    wave_rule=DiagonalEndingRule(),
                    geometry_checker=DiagonalGeometryChecker,
                )

        #
        if not isinstance(elliott_waves, list) or 0 == len(elliott_waves):
            #   开始构建
            # DNextsLogUtil.debug(f"will generate valid elliott wave patterns using the timeframe={timeframe}")
            elliott_waves = TradeDataDiagonalEndingGenerator.generate_valid_elliott_waves(job_payload=job_payload)
            # assert elliott_waves is not None, f"[test_geometries]failed to generate_valid_elliott_waves"
            # assert len(elliott_waves) > 0

            # #   通过规则验证过滤一部分
            # verified_elliott_wave_set = set()
            # elliott_wave: ElliottWave
            # for elliott_wave in elliott_waves:
            #     up_diagonal_leading_rule = DiagonalLeadingRule()
            #     validator = RuleValidator(elliott_wave)
            #     err, validation_passed = validator.check_rule(up_diagonal_leading_rule)
            #     if validation_passed and elliott_wave not in verified_elliott_wave_set:
            #         verified_elliott_wave_set.add(elliott_wave)
            # elliott_waves = list(verified_elliott_wave_set)
            # assert len(elliott_waves) > 0

            # 保存到磁盘
            if len(elliott_waves) > 0:
                with TradeDataDiagonalEndingGenerator.CACHE_FILE.open("w", encoding="utf-8") as f:
                    json_list = []
                    for obj in elliott_waves:
                        json_str = obj.to_json()
                        if json_str is not None:
                            json_list.append(json.loads(json_str))
                    # 写入文件
                    json.dump(json_list, f, ensure_ascii=False, indent=4)

        #
        return elliott_waves

    @staticmethod
    def generate_valid_elliott_waves(
        job_payload: JobPayload,
        start_price=20000,
        start_time=datetime(2022, 1, 1),
        max_candle=40,
        timeframe=DNextsEnumTimeframe.one_week.value,
    ) -> List[ElliottWave]:
        """
        模拟生成 ElliottWave
        """
        elliott_wave = build_valid_diagonal_wave(job_payload=job_payload, wave_type=DNextsEnumWaveType.DIAGONAL_ENDING)
        return filter_valid_waves(
            waves=[elliott_wave],
            job_payload=job_payload,
            wave_rule=DiagonalEndingRule(),
            geometry_checker=DiagonalGeometryChecker,
        )

    @staticmethod
    def generate_valid_wave_df(
        start_price=20000, start_time=datetime(2022, 1, 1), max_candle=40, timeframe="1d"
    ) -> pd.DataFrame:
        points = [100, 120, 105, 130, 120, 138]
        return dataframe_from_wave_points(points=points, start_timestamp=int(start_time.timestamp() * 1000))
