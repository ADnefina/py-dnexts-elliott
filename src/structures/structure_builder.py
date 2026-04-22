from __future__ import annotations
from typing import TYPE_CHECKING


from models.job_payload import JobPayload

from typing import List, Optional, Tuple

import pandas as pd
import gc


from dnextsutils.utils import DNextsRuntimeUtil, DNextsSysUtil
from dnextsutils.utils import DNextsLogUtil
from structures.structure_base import StructureBase
from utils.analysis_event_logger import AnalysisEventLogger
from utils.analysis_log_context import payload_context, summarize_error
from waves.builders.wave_builder_corrective3 import WaveBuilderCorrective3
from waves.builders.wave_builder_corrective5 import WaveBuilderCorrective5
from waves.builders.wave_builder_motive import WaveBuilderMotive

if TYPE_CHECKING:
    from models.elliott_wave import ElliottWave


#
#   class
#
class StructureBuilder(StructureBase):

    def __init__(self, job_payload: JobPayload, **kwargs):
        super().__init__(job_payload=job_payload, **kwargs)

    # def __getstate__(self):
    #     state_dict = self.__dict__.copy()

    #     #   把不能 pickle 的对象去掉
    #     for key in ["price_service"]:
    #         if key in state_dict:
    #             del state_dict[key]
    #     return state_dict

    # def __setstate__(self, state_dict):
    #     self.__dict__.update(state_dict)

    #     #   重新创建 pickle 之前被删除的对象
    #     self.price_service = self.container.pg_price_service()

    #
    #   detect motive wave
    #   @protected
    #
    def build_motive_waves(self) -> Tuple[Optional[str], Optional[List[ElliottWave]]]:
        """
        检测驱动浪列表

        Returns:
            [
                [wave1,wave2,wave3,wave4,wave5],
                [wave1,wave2,wave3,wave4,wave5],
                [wave1,wave2,wave3,wave4,wave5],
                ...
            ]
        """
        err, df = self.safe_query_dataframe()
        if not isinstance(df, pd.DataFrame):
            return f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to query data : {err}", None

        #
        wave_builder_motive = WaveBuilderMotive(
            job_payload=self.job_payload,
            win_size_min=self.win_size_min,
        )
        err, find_waves = wave_builder_motive.build_waves(df=df)
        del df  # 删除变量引用
        DNextsRuntimeUtil.maybe_collect_garbage()

        #
        if find_waves is None:
            DNextsLogUtil.warning(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to build waves : {err}")
            AnalysisEventLogger.emit(
                "BUILD_WAVES_EMPTY",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    error_summary=summarize_error(err),
                ),
                level="WARNING",
            )
            return err, None

        find_wave_count = len(find_waves)
        if find_wave_count > 0:
            DNextsLogUtil.debug(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: found { find_wave_count } sets of waves"
            )
            return None, find_waves
        else:
            DNextsLogUtil.warning(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: no waves were found")
            AnalysisEventLogger.emit(
                "BUILD_WAVES_EMPTY",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    error_summary="no motive waves were found",
                ),
                level="WARNING",
            )
            return f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: no motive waves were found", None

    #
    #   detect corrective abc wave
    #   @protected
    #
    def build_corrective3_waves(
        self,
        wxy_wave: bool = False,
    ) -> Tuple[Optional[str], Optional[List[ElliottWave]]]:
        """
        检测调整浪

        Param:
            wxy_wave - 是否是双锯齿调整浪

        Returns:
            [
                [waveA,waveB,waveC],
                [waveA,waveB,waveC],
                [waveA,waveB,waveC],
                ...
            ]
        """
        err, df = self.safe_query_dataframe()
        if not isinstance(df, pd.DataFrame):
            return f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to query data : {err}", None

        #
        wave_builder_corrective3 = WaveBuilderCorrective3(
            job_payload=self.job_payload,
            win_size_min=self.win_size_min,
        )
        err, find_waves = wave_builder_corrective3.build_waves(df=df, wxy_wave=wxy_wave)
        del df  # 删除变量引用
        DNextsRuntimeUtil.maybe_collect_garbage()  # 强制进行垃圾回收

        #
        if find_waves is None:
            DNextsLogUtil.warning(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to build waves : {err}")
            AnalysisEventLogger.emit(
                "BUILD_WAVES_EMPTY",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    error_summary=summarize_error(err),
                ),
                level="WARNING",
            )
            return err, None

        find_wave_count = len(find_waves)
        if find_wave_count > 0:
            DNextsLogUtil.debug(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: found { find_wave_count } sets of waves"
            )
            return None, find_waves
        else:
            DNextsLogUtil.warning(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: no waves were found")
            AnalysisEventLogger.emit(
                "BUILD_WAVES_EMPTY",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    error_summary="no corrective abc wave were found",
                ),
                level="WARNING",
            )
            return f"{ self.__class__.__name__ } :: no corrective abc wave were found", None

    #
    #   detect corrective abcde wave
    #   @protected
    #
    def build_corrective5_waves(
        self,
        wxyxxz_wave: bool = False,
    ) -> Tuple[Optional[str], Optional[List[ElliottWave]]]:
        """
        检测调整浪

        Param:
            wxyxxz_wave  - 是否是三锯齿调整波浪

        Returns:
            [
                [wavea,waveb,wavec,waved,wavee],
                [wavea,waveb,wavec,waved,wavee],
                [wavea,waveb,wavec,waved,wavee],
                ...
            ]
        """
        err, df = self.safe_query_dataframe()
        if not isinstance(df, pd.DataFrame):
            return f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to query data : {err}", None

        #
        wave_builder_corrective5 = WaveBuilderCorrective5(
            job_payload=self.job_payload,
            win_size_min=self.win_size_min,
        )
        err, find_waves = wave_builder_corrective5.build_waves(df=df, wxy_wave=wxyxxz_wave)
        del df  # 删除变量引用
        DNextsRuntimeUtil.maybe_collect_garbage()  # 强制进行垃圾回收

        #
        if find_waves is None:
            DNextsLogUtil.warning(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: failed to build waves : {err}")
            AnalysisEventLogger.emit(
                "BUILD_WAVES_EMPTY",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    error_summary=summarize_error(err),
                ),
                level="WARNING",
            )
            return err, None

        find_wave_count = len(find_waves)
        if find_wave_count > 0:
            DNextsLogUtil.debug(
                f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: found { find_wave_count } sets of waves"
            )
            return None, find_waves
        else:
            DNextsLogUtil.warning(f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: no waves were found")
            AnalysisEventLogger.emit(
                "BUILD_WAVES_EMPTY",
                payload_context(
                    self.job_payload,
                    structure=self.__class__.__name__,
                    error_summary="no corrective abcde wave were found",
                ),
                level="WARNING",
            )
            return f"{ self.__class__.__name__ }.{ DNextsSysUtil.current_method_name() } :: no corrective abcde wave were found", None
