from abc import ABC, abstractmethod

from typing import List, Optional, Tuple

import pandas as pd
import ray

from models.elliott_wave import ElliottWave
from models.job_payload import JobPayload
from dnextsutils import LogUtil
from dnextsutils import SysUtil
from dnextsutils import YmlConfigUtil
from utils.analysis_event_logger import AnalysisEventLogger
from utils.analysis_log_context import payload_context, prefix_timestamp_range


class WaveBuilder(ABC):

    #   开启逐个缩短头部进行搜索
    config_head_trimming_search = YmlConfigUtil.load_bool("scan.config.head_trimming_search", False)

    def __init__(
        self,
        job_payload: JobPayload,
        win_size_min: int,
    ):
        assert isinstance(
            job_payload, JobPayload
        ), f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid job_payload"
        #
        self.job_payload = job_payload
        self.win_size_min = win_size_min

    #
    #   detect elliott waves
    #
    def build_waves(
        self,
        df: pd.DataFrame,
        wxy_wave: bool = False,
    ) -> Tuple[Optional[str], Optional[List[ElliottWave]]]:
        """
        Params:
            wxy_wave    - wxy_wave / wxyxxz_wave
        """
        LogUtil.debug(
            prefix_timestamp_range(
                (
                    f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 🦄[S] | len_df={len(df)} will build waves. "
                    f"pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}, "
                    f"timestamp_start={self.job_payload.timestamp_start}, timestamp_end={self.job_payload.timestamp_end}"
                ),
                self.job_payload.timestamp_start,
                self.job_payload.timestamp_end,
            )
        )
        AnalysisEventLogger.emit(
            "BUILD_WAVES_START",
            payload_context(
                self.job_payload,
                builder=self.__class__.__name__,
                df_len=len(df),
                win_size_min=self.win_size_min,
                pivot_timestamps=self.job_payload.get_pivot_timestamps(),
                head_trimming_search=self.config_head_trimming_search,
            ),
        )
        if len(df) < self.win_size_min:
            AnalysisEventLogger.emit(
                "BUILD_WAVES_EMPTY",
                payload_context(
                    self.job_payload,
                    builder=self.__class__.__name__,
                    df_len=len(df),
                    win_size_min=self.win_size_min,
                    error_summary="not enough data for computation",
                ),
                level="WARNING",
            )
            return (
                (
                    f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: not enough data for computation, len_df={len(df)}, self.win_size_min={ self.win_size_min }. ",
                    f"pair={self.job_payload.pair}, exchange={self.job_payload.exchange}, timeframe={self.job_payload.timeframe}",
                ),
                [],
            )

        #
        pivot_timestamps = self.job_payload.get_pivot_timestamps()
        if pivot_timestamps is not None:
            return self.build_wave_with_pivot_timestamps(df=df, wxy_wave=wxy_wave)
        else:
            return self.__build_waves(df=df, wxy_wave=wxy_wave)

    #
    #   你用 pivot_timestamps 构建波浪
    #
    @abstractmethod
    def build_wave_with_pivot_timestamps(
        self,
        df: pd.DataFrame,
        wxy_wave: bool = False,
    ) -> Tuple[Optional[str], Optional[List[ElliottWave]]]:
        pass

    #
    #   使用 wave options 构建波浪
    #
    def __build_waves(
        self,
        df: pd.DataFrame,
        wxy_wave: bool = False,
    ) -> Tuple[Optional[str], Optional[List[ElliottWave]]]:
        params = []
        while True:
            #   无论如何，最少也要查一次，欧耶✌️
            params.append(
                (
                    self.job_payload,
                    df,
                    wxy_wave,
                )
            )
            if not self.config_head_trimming_search:
                break
            if len(df) < self.win_size_min:
                break

            #   删除第一行，直到 len(df) < win_size_min
            df = df.iloc[1:].copy()

        #   以 params 实际的长度替换 loop_count 值，组成新的 tuple
        loop_count = len(params)
        if 0 == loop_count:
            return f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: empty params", []

        #
        params = [row + (loop_index, loop_count) for loop_index, row in enumerate(params)]

        #
        futures = [self.__class__.batch_build_waves_with_options.remote(*p) for p in params]

        find_waves: List[ElliottWave] = []
        waves_batches = ray.get(futures)
        for __chunk_index, chunk_result in waves_batches:
            find_waves.extend(chunk_result)
        #
        LogUtil.debug(
            prefix_timestamp_range(
                (
                    f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: 🦄[E] built { len(find_waves) } waves, "
                    f"timestamp_start={self.job_payload.timestamp_start}, timestamp_end={self.job_payload.timestamp_end}"
                ),
                self.job_payload.timestamp_start,
                self.job_payload.timestamp_end,
            )
        )
        AnalysisEventLogger.emit(
            "BUILD_WAVES_END",
            payload_context(
                self.job_payload,
                builder=self.__class__.__name__,
                built_wave_count=len(find_waves),
            ),
        )
        return None, find_waves
