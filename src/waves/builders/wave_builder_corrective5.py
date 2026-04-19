from typing import List, Optional, Tuple

import ray
import pandas as pd

from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload
from options.wave_option import WaveOption
from options.wave_option_generator5 import WaveOptionGenerator5
from dnextsutils import LogUtil
from utils.structure_util import StructureUtil
from utils.analysis_log_context import prefix_timestamp_range
from dnextsutils import SysUtil
from waves.analyzers.wave_analyzer_corrective5 import WaveAnalyzerCorrective5
from waves.builders.wave_builder import WaveBuilder


class WaveBuilderCorrective5(WaveBuilder):

    def __init__(
        self,
        job_payload: JobPayload,
        win_size_min: int,
    ):
        super().__init__(
            job_payload=job_payload,
            win_size_min=win_size_min,
        )

    @staticmethod
    @ray.remote
    def build_waves_with_options_chunk(
        index_start: int,
        index_end: int,
        wa: WaveAnalyzerCorrective5,
        wave_options: List[WaveOption],
        wxyxxz_wave: bool = False,
    ) -> List[ElliottWave]:
        find_waves: List[ElliottWave] = []
        for wave_option in wave_options:
            elliott_wave = wa.find_corrective5_wave(wave_option_values=wave_option.values, wxyxxz_wave=wxyxxz_wave)
            if elliott_wave:
                find_waves.append(elliott_wave)
        #
        return find_waves

    #
    #   thread worker
    #
    @staticmethod
    @ray.remote
    def batch_build_waves_with_options(
        job_payload: JobPayload,
        df: pd.DataFrame,
        wxyxxz_wave: bool,
        loop_index: int,
        loop_count: int,
    ) -> Tuple[int, List[ElliottWave]]:

        find_waves: List[ElliottWave] = []
        len_df = len(df)

        #   first 最小，last 最大
        # first_timestamp = df.iloc[0]["timestamp"]
        # last_timestamp = df.iloc[-1]["timestamp"]

        #   生成3段结构调整波 ABC 的参数组合
        #   generates WaveOption up to [15, 15, 15, 15, 15]
        wave_option_gen = WaveOptionGenerator5(up_to=job_payload.skip)

        #   打印波形的起始位置
        # LogUtil.trace(
        #     f"WaveBuilderUpCorrectiveAbcde.batch_build_waves_with_options :: 🦄 |len_df={len_df}| [{loop_index+1}/{loop_count}] will detect the corrective { 'WXYXXZ' if wxyxxz_wave else 'ABCDE' } wave pattern with {wave_option_gen.number:,} combinations, pair={pair}, exchange={exchange}, timeframe={timeframe} : {first_timestamp} ～ {last_timestamp} | {len(df)} rows of data"
        # )
        # LogUtil.trace(f"will run up to {waveOptions.number / 1e6}M combinations.")

        wa = WaveAnalyzerCorrective5(job_payload=job_payload, df=df)
        candle_count = len_df - (wa.idx_start + 1)
        if candle_count < 15 - 3:  #   5浪，共15根，中间有3根可以共用
            LogUtil.warning(
                prefix_timestamp_range(
                    (
                        f"WaveBuilderUpCorrectiveAbcde.batch_build_waves_with_options :: not enough candles left, "
                        f"candle_count={ candle_count }, timestamp_start={job_payload.timestamp_start}, "
                        f"timestamp_end={job_payload.timestamp_end}"
                    ),
                    job_payload.timestamp_start,
                    job_payload.timestamp_end,
                )
            )
            return loop_index, []

        #
        futures = []
        chunk: List[WaveOption]
        for index_start, index_end, chunk in StructureUtil.batch_iter(
            data_list=wave_option_gen.sorted_options, batch_size=1024
        ):
            futures.append(
                WaveBuilderCorrective5.build_waves_with_options_chunk.remote(
                    index_start=index_start,
                    index_end=index_end,
                    wa=wa,
                    wave_options=chunk,
                    wxyxxz_wave=wxyxxz_wave,
                )
            )
        #
        find_waves: List[ElliottWave] = []
        for chunk_result in ray.get(futures):
            find_waves.extend(chunk_result)
        #
        return loop_index, find_waves

    #
    #   通过用户指定的 pivot_timestamps 构建波浪
    #
    def build_wave_with_pivot_timestamps(
        self,
        df: pd.DataFrame,
        wxy_wave: bool = False,
    ) -> Tuple[Optional[str], Optional[List[ElliottWave]]]:
        pivot_timestamps = self.job_payload.get_pivot_timestamps()
        if pivot_timestamps is None:
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid pivot_timestamps={ pivot_timestamps }, ",
                f"pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, ",
                f"timestamp_start={self.job_payload.timestamp_start}, timestamp_end={self.job_payload.timestamp_end}",
            )

        wa = WaveAnalyzerCorrective5(job_payload=self.job_payload, df=df)
        elliott_wave = wa.find_corrective5_wave(wave_option_values=[0, 0, 0, 0, 0], wxyxxz_wave=wxy_wave)
        if elliott_wave:
            return None, [elliott_wave]

        return (
            f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: not found, build_wave_with_pivot_timestamps, "
            f"pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, ",
            f"timestamp_start={self.job_payload.timestamp_start}, timestamp_end={self.job_payload.timestamp_end}",
        ), None
