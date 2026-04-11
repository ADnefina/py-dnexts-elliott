from typing import List, Optional
from enums.enum_market_trend import EnumMarketTrend
from enums.enum_subwave_label import get_subwave_label
from models.elliott_wave import ElliottWave
from enums.enum_wave_category import EnumWaveCategory
from models.job_payload import JobPayload
from options.wave_option import WaveOption

from dnextsutils import SysUtil
from waves.mono_wave_up import MonoWaveUp
from waves.mono_wave_down import MonoWaveDown
import numpy as np
import pandas as pd

from waves.analyzers.wave_analyzer import WaveAnalyzer


#
#   波分析器
#   Find impulse or corrective waves for given dataframe
#
class WaveAnalyzerCorrective3(WaveAnalyzer):

    #
    #   初始化方法：类的构造函数
    #
    def __init__(
        self,
        job_payload: JobPayload,
        df: pd.DataFrame,
    ):
        super().__init__(
            job_payload=job_payload,
            df=df,
            wave_category=EnumWaveCategory.CORRECTIVE,
        )

    #
    #   获取绝对低点
    #   find the absolute low in the dataframe. Can be used to start the wave analysis from this low.
    #
    def get_absolute_low(self):
        return np.min(self.lows)

    #
    #   分析三浪结构的调整浪
    #
    def find_corrective3_wave(
        self,
        wave_option_values: List = None,
        wxy_wave: bool = False,
    ) -> Optional[ElliottWave]:
        if EnumMarketTrend.UPTREND == self.job_payload.market_trend:
            # 分析上涨趋势中的驱动浪
            return self.find_up_corrective3_wave(wave_option_values=wave_option_values, wxy_wave=wxy_wave)
        elif EnumMarketTrend.DOWNTREND == self.job_payload.market_trend:
            # 分析下跌趋势中的驱动浪
            return self.find_down_corrective3_wave(wave_option_values=wave_option_values, wxy_wave=wxy_wave)
        #
        return None

    #
    #   牛市
    #
    def find_up_corrective3_wave(
        self,
        wave_option_values: List = None,
        wxy_wave: bool = False,
    ) -> Optional[ElliottWave]:
        """
        查找调整波（A-B-C）/（W-X-Y）
        Tries to find a corrective movement (ABC/WXY)

        Param:
            wxy_wave - 是否是双锯齿调整波

        Return
            a list of 3 MonoWaves (down, up, down) otherwise False
        """
        if self.idx_start is None or self.idx_start < 0 or self.idx_start >= self.size:
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid self.idx_start, [{ self.idx_start }]"
            )

        if wave_option_values is None:
            wave_option_values = [0, 0, 0]
        if not WaveOption.is_valid_values(arr=wave_option_values, expected_len=3):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid wave_option_values, [{ wave_option_values }]"
            )

        waveA = MonoWaveUp(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=self.idx_start,
            skip=wave_option_values[0],
            label=get_subwave_label(subwave_num=1, is_wxyxxz=wxy_wave),
            pivot_timestamp=self.pivot_timestamps[0] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        waveA_end = waveA.idx_end
        if waveA_end is None or waveA.idx_start == waveA.idx_end:
            return None

        waveB = MonoWaveDown(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=waveA_end,
            skip=wave_option_values[1],
            label=get_subwave_label(subwave_num=2, is_wxyxxz=wxy_wave),
            pivot_timestamp=self.pivot_timestamps[1] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        waveB_end = waveB.idx_end
        if waveB_end is None or waveB.idx_start == waveB.idx_end:
            return None

        waveC = MonoWaveUp(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=waveB_end,
            skip=wave_option_values[2],
            label=get_subwave_label(subwave_num=3, is_wxyxxz=wxy_wave),
            pivot_timestamp=self.pivot_timestamps[2] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        waveC_end = waveC.idx_end
        if waveC_end is None or waveC.idx_start == waveC.idx_end:
            return None

        #   通过 python 的 set（用{}表示）判断重复的值
        wave_idx_start_set = {waveA.idx_start, waveB.idx_start, waveC.idx_start}
        if len(wave_idx_start_set) < 3:
            #   存在重复的值，即：子浪有重叠的
            return None

        return ElliottWave(
            market_trend=self.job_payload.market_trend,
            wave_category=self.job_payload.wave_category,
            wave_type=self.job_payload.wave_type,
            wave_option=WaveOption.from_values(wave_option_values),
            timeframe=self.job_payload.timeframe,
            subwaves=[waveA, waveB, waveC],
            wave_timestamp_start=waveA.timestamp_start,
            wave_timestamp_end=waveC.timestamp_end,
        )

    #
    #   熊市
    #
    def find_down_corrective3_wave(self, wave_option_values: List = None, wxy_wave: bool = False) -> Optional[ElliottWave]:
        """
        查找调整波（A-B-C）/（W-X-Y）
        Tries to find a corrective movement (ABC/WXY)

        Param:
            wxy_wave - 是否是双锯齿调整波

        Return
            a list of 3 MonoWaves (down, up, down) otherwise False
        """
        if self.idx_start is None or self.idx_start < 0 or self.idx_start >= self.size:
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid self.idx_start, [{ self.idx_start }]"
            )

        if wave_option_values is None:
            wave_option_values = [0, 0, 0]
        if not WaveOption.is_valid_values(arr=wave_option_values, expected_len=3):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid wave_option_values, [{ wave_option_values }]"
            )

        waveA = MonoWaveDown(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=self.idx_start,
            skip=wave_option_values[0],
            label=get_subwave_label(subwave_num=1, is_wxyxxz=wxy_wave),
            pivot_timestamp=self.pivot_timestamps[0] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        waveA_end = waveA.idx_end
        if waveA_end is None or waveA.idx_start == waveA.idx_end:
            return None

        waveB = MonoWaveUp(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=waveA_end,
            skip=wave_option_values[1],
            label=get_subwave_label(subwave_num=2, is_wxyxxz=wxy_wave),
            pivot_timestamp=self.pivot_timestamps[1] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        waveB_end = waveB.idx_end
        if waveB_end is None or waveB.idx_start == waveB.idx_end:
            return None

        waveC = MonoWaveDown(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=waveB_end,
            skip=wave_option_values[2],
            label=get_subwave_label(subwave_num=3, is_wxyxxz=wxy_wave),
            pivot_timestamp=self.pivot_timestamps[2] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        waveC_end = waveC.idx_end
        if waveC_end is None or waveC.idx_start == waveC.idx_end:
            return None

        #   通过 python 的 set（用{}表示）判断重复的值
        wave_idx_start_set = {waveA.idx_start, waveB.idx_start, waveC.idx_start}
        if len(wave_idx_start_set) < 3:
            #   存在重复的值，即：子浪有重叠的
            return None

        return ElliottWave(
            market_trend=self.job_payload.market_trend,
            wave_category=self.job_payload.wave_category,
            wave_type=self.job_payload.wave_type,
            wave_option=WaveOption.from_values(wave_option_values),
            timeframe=self.job_payload.timeframe,
            subwaves=[waveA, waveB, waveC],
            wave_timestamp_start=waveA.timestamp_start,
            wave_timestamp_end=waveC.timestamp_end,
        )
