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
#   驱动浪包括：推动浪、引导楔形、终结楔形
#
class WaveAnalyzerMotive(WaveAnalyzer):

    #
    #   初始化方法：类的构造函数
    #
    def __init__(
        self,
        job_payload: JobPayload,
        df: pd.DataFrame,
    ):
        #   基类寻找整个波浪的起点索引：self.idx_start
        super().__init__(
            job_payload=job_payload,
            df=df,
            wave_category=EnumWaveCategory.MOTIVE,
        )

    #
    #   获取绝对低点
    #   find the absolute low in the dataframe. Can be used to start the wave analysis from this low.
    #
    def get_absolute_low(self):
        return np.min(self.lows)

    #
    #   分析驱动浪
    #   包括：标准推动浪、引导楔形、终结楔形
    #
    def find_motive_wave(
        self,
        wave_option_values: List[int],
    ) -> Optional[ElliottWave]:
        if EnumMarketTrend.UPTREND == self.job_payload.market_trend:
            #   分析上涨趋势中的驱动浪
            return self.find_up_motive_wave(wave_option_values=wave_option_values)
        elif EnumMarketTrend.DOWNTREND == self.job_payload.market_trend:
            #   分析下跌趋势中的驱动浪
            return self.find_down_motive_wave(wave_option_values=wave_option_values)
        #
        return None

    #
    #   分析上涨趋势（牛市）中的驱动浪
    #   包括：标准推动浪、引导楔形、终结楔形
    #
    #   上涨趋势中的：寻找推动浪涌的波形（1-2-3-4-5）
    #   尝试从 idx_start 位置起找出一个 1-2-3-4-5 的波形
    #
    #   Tries to find 5 consecutive waves (up, down, up, down, up) to build an impulsive 12345 wave
    #   @param idx_start: index in dataframe to start from
    #   @param wave_config: WaveOption
    #   @return:
    #       - a elliott wave, a list of the 5 MonoWaves in case they are found.
    #       - False otherwise
    #
    def find_up_motive_wave(
        self,
        wave_option_values: List[int],
    ) -> Optional[ElliottWave]:
        #
        #   set the start index of the chart
        #   numpy.argmin() 是 NumPy 中的一个函数，用来 返回数组中最小值的索引（即最小值第一次出现的位置）。
        #
        if self.idx_start is None or self.idx_start < 0 or self.idx_start >= self.size:
            return None

        if not WaveOption.is_valid_values(arr=wave_option_values, expected_len=5):
            raise ValueError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid wave_option_values")

        if 5 != len(wave_option_values):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid wave_option_values length: expected 5, got { len(wave_option_values) }"
            )

        #
        #   浪1（上升浪）
        #
        wave1 = MonoWaveUp(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=self.idx_start,
            skip=wave_option_values[0],
            label=get_subwave_label(subwave_num=1),
            pivot_timestamp=self.pivot_timestamps[0] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        wave1_end = wave1.idx_end
        if wave1_end is None or wave1.idx_start == wave1.idx_end:
            # LogUtil.trace("WaveAnalyzer.find_uptrend_impulsive_wave :: Wave 1 has no End in Data")
            return None

        #
        #   浪2（下降浪）
        #
        wave2 = MonoWaveDown(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=wave1_end,
            skip=wave_option_values[1],
            label=get_subwave_label(subwave_num=2),
            pivot_timestamp=self.pivot_timestamps[1] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        wave2_end = wave2.idx_end
        if wave2_end is None or wave2.idx_start == wave2.idx_end:
            # LogUtil.trace("WaveAnalyzer.find_uptrend_impulsive_wave :: Wave 2 has no End in Data")
            return None

        #
        #   浪3（上升浪）
        #
        wave3 = MonoWaveUp(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=wave2_end,
            skip=wave_option_values[2],
            label=get_subwave_label(subwave_num=3),
            pivot_timestamp=self.pivot_timestamps[2] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        wave3_end = wave3.idx_end
        if wave3_end is None or wave3.idx_start == wave3.idx_end:
            # LogUtil.trace("WaveAnalyzer.find_uptrend_impulsive_wave :: Wave 3 has no End in Data")
            return None

        #
        #   浪4（下降浪）
        #
        wave4 = MonoWaveDown(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=wave3_end,
            skip=wave_option_values[3],
            label=get_subwave_label(subwave_num=4),
            pivot_timestamp=self.pivot_timestamps[3] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        wave4_end = wave4.idx_end
        if wave4_end is None or wave4.idx_start == wave4.idx_end:
            # LogUtil.trace("WaveAnalyzer.find_uptrend_impulsive_wave :: Wave 4 has no End in Data")
            return None

        #
        #   驱动浪
        #
        #   驱动浪是指包含五子浪的，与上级别大方向一致的一类波浪，它们走势凌厉，易于辨认。
        #   驱动浪的五子浪中，子浪 2 不会回撤超过子浪 1 的100%，子浪 4 不会回撤超过子浪 3 的100%，
        #   子浪 3 通常会超越子浪 1 的终点。这些特征保证了驱动浪在沿着主方向运行。
        #   艾略特进一步之处，子浪 3 通常是子浪 1, 3, 5 中最长的，即使不是最长但也绝不能是最
        #   短的，这是铁律。驱动浪本身又包含两大类：推动浪和倾斜三角形。
        #

        #
        #   推动浪
        #
        #   推动浪是一种最常见的驱动浪，推动浪的5子浪中，子浪4永远不可以进入浪1的价格
        #   范围，这条铁律适用于所有非杠杆现货市场。如果违反，那就说明正在分析的不是推
        #   动浪。此外，子浪1,3,5本身全部是驱动浪，子浪3则必须是推动浪。浪(1),(3),(5)和浪
        #   (A),(C)全部是推动浪。
        #

        #   确保在 wave2 到 wave4 之间，不存在比 wave2 最低点更低的价格点，否则上涨趋势被破坏
        segment = self.lows[wave2.idx_start : wave4.idx_end]
        if 0 == len(segment):
            # LogUtil.trace(
            #     f"WaveAnalyzer.find_uptrend_impulsive_wave :: Empty segment of lows from {wave2.low_idx} to {wave4.low_idx}"
            # )
            return None
        elif np.min(segment) < wave2.low:
            #   在 wave2 到 wave4 之间，存在比 wave2 最低点更低的价格点，上涨趋势被破坏
            # LogUtil.trace(
            #     f"WaveAnalyzer.find_uptrend_impulsive_wave :: Between wave 2 and wave 4, there are price points lower than the lowest point of wave 2, and the 💹 upward trend is broken."
            # )
            return None

        #
        #   浪5（上升浪）
        #
        wave5 = MonoWaveUp(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=wave4_end,
            skip=wave_option_values[4],
            label=get_subwave_label(subwave_num=5),
            pivot_timestamp=self.pivot_timestamps[4] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        wave5_end = wave5.idx_end
        if wave5_end is None or wave5.idx_start == wave5.idx_end:
            # LogUtil.trace(f"WaveAnalyzer.find_uptrend_impulsive_wave :: Wave 5 has no End in Data")
            return None

        #
        #   确保在 wave4 到 wave5 之间，不存在比 wave4.low 更低的价格，否则上涨趋势被破坏
        #
        #   .any() 是 numpy 数组的逻辑函数，用来判断：
        #       数组里 有没有至少一个元素是 True 或非零值
        #   这里的 .any() 是为了保证 np.min 不要因为空数组而报错
        #   segment.any() 确保 segment 里的所有元素至少有一个非零元素
        segment = self.lows[wave4.idx_start : wave5.idx_end]
        if 0 == len(segment):
            # LogUtil.trace(
            #     f"WaveAnalyzer.find_uptrend_impulsive_wave :: Empty segment of lows from {wave4.low_idx} to {wave5.high_idx}"
            # )
            return None
        elif np.min(segment) < wave4.low:
            #   在 wave4 到 wave5 之间，存在有破坏性的更低的低点
            #   上涨趋势被破坏
            # LogUtil.trace(
            #     f"WaveAnalyzer.find_uptrend_impulsive_wave :: Between wave 4 and wave 5, there are price points lower than the lowest point of wave 4, and the 💹 upward trend is broken."
            # )
            return None

        #   通过 python 的 set（用{}表示）判断重复的值
        wave_idx_start_set = {wave1.idx_start, wave2.idx_start, wave3.idx_start, wave4.idx_start, wave5.idx_start}
        if len(wave_idx_start_set) < 5:
            #   存在重复的值，即：子浪有重叠的
            return None

        #   a elliott wave
        return ElliottWave(
            market_trend=self.job_payload.market_trend,
            wave_category=self.job_payload.wave_category,
            wave_type=self.job_payload.wave_type,
            wave_option=WaveOption.from_values(wave_option_values),
            timeframe=self.job_payload.timeframe,
            subwaves=[wave1, wave2, wave3, wave4, wave5],
            wave_timestamp_start=wave1.timestamp_start,
            wave_timestamp_end=wave5.timestamp_end,
        )

    #
    #   分析下跌趋势（熊市）中的驱动浪
    #
    def find_down_motive_wave(
        self,
        wave_option_values: List[int],
    ) -> Optional[ElliottWave]:
        #
        #   set the start index of the chart
        #   numpy.argmin() 是 NumPy 中的一个函数，用来 返回数组中最小值的索引（即最小值第一次出现的位置）。
        #
        if self.idx_start is None or self.idx_start < 0 or self.idx_start >= self.size:
            return None

        if not WaveOption.is_valid_values(arr=wave_option_values, expected_len=5):
            raise ValueError(f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid wave_option_values")

        if 5 != len(wave_option_values):
            raise ValueError(
                f"{ self.__class__.__name__ }.{ SysUtil.current_method_name() } :: invalid wave_option_values length: expected 5, got { len(wave_option_values) }"
            )

        #
        #   浪1（下跌）
        #
        wave1 = MonoWaveDown(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=self.idx_start,
            skip=wave_option_values[0],
            label=get_subwave_label(subwave_num=1),
            pivot_timestamp=self.pivot_timestamps[0] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        wave1_end = wave1.idx_end
        if wave1_end is None or wave1.idx_start == wave1.idx_end:
            # LogUtil.trace("WaveAnalyzer.find_uptrend_impulsive_wave :: Wave 1 has no End in Data")
            return None

        #
        #   浪2（上涨）
        #
        wave2 = MonoWaveUp(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=wave1_end,
            skip=wave_option_values[1],
            label=get_subwave_label(subwave_num=2),
            pivot_timestamp=self.pivot_timestamps[1] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        wave2_end = wave2.idx_end
        if wave2_end is None or wave2.idx_start == wave2.idx_end:
            # LogUtil.trace("WaveAnalyzer.find_uptrend_impulsive_wave :: Wave 2 has no End in Data")
            return None

        #
        #   浪3（下跌）
        #
        wave3 = MonoWaveDown(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=wave2_end,
            skip=wave_option_values[2],
            label=get_subwave_label(subwave_num=3),
            pivot_timestamp=self.pivot_timestamps[2] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        wave3_end = wave3.idx_end
        if wave3_end is None or wave3.idx_start == wave3.idx_end:
            # LogUtil.trace("WaveAnalyzer.find_uptrend_impulsive_wave :: Wave 3 has no End in Data")
            return None

        #
        #   浪4（上涨）
        #
        wave4 = MonoWaveUp(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=wave3_end,
            skip=wave_option_values[3],
            label=get_subwave_label(subwave_num=4),
            pivot_timestamp=self.pivot_timestamps[3] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        wave4_end = wave4.idx_end
        if wave4_end is None or wave4.idx_start == wave4.idx_end:
            # LogUtil.trace("WaveAnalyzer.find_uptrend_impulsive_wave :: Wave 4 has no End in Data")
            return None

        #
        #   确保在 wave2 到 wave4 之间，不存在比 wave2 最高点更高的价格点，否则下跌趋势被破坏
        #
        segment = self.highs[wave2.idx_start : wave4.idx_end]
        if 0 == len(segment):
            # LogUtil.trace(
            #     f"WaveAnalyzer.find_uptrend_impulsive_wave :: Empty segment of lows from {wave2.low_idx} to {wave4.low_idx}"
            # )
            return None
        elif np.max(segment) > wave2.high:
            #   在 wave2 到 wave4 之间，存在比 wave2 最高点更高的价格点，下跌趋势被破坏
            # LogUtil.trace(
            #     f"WaveAnalyzer.find_uptrend_impulsive_wave :: Between wave 2 and wave 4, there are price points lower than the lowest point of wave 2, and the 💹 upward trend is broken."
            # )
            return None

        #
        #   浪5（下跌）
        #
        wave5 = MonoWaveUp(
            opens=self.opens,
            highs=self.highs,
            lows=self.lows,
            closes=self.closes,
            timestamps=self.timestamps,
            idx_start=wave4_end,
            skip=wave_option_values[4],
            label=get_subwave_label(subwave_num=5),
            pivot_timestamp=self.pivot_timestamps[4] if self.pivot_timestamps else None,
            end_cache=self._mono_wave_end_cache,
        )
        wave5_end = wave5.idx_end
        if wave5_end is None or wave5.idx_start == wave5.idx_end:
            # LogUtil.trace(f"WaveAnalyzer.find_uptrend_impulsive_wave :: Wave 5 has no End in Data")
            return None

        #
        #   确保在 wave4 到 wave5 之间，不存在比 wave4.high 更高的价格，否则躞蹀趋势被破坏
        #
        segment = self.highs[wave4.idx_start : wave5.idx_end]
        if 0 == len(segment):
            # LogUtil.trace(
            #     f"WaveAnalyzer.find_uptrend_impulsive_wave :: Empty segment of lows from {wave4.low_idx} to {wave5.high_idx}"
            # )
            return None
        elif np.max(segment) > wave4.high:
            #   在 wave4 到 wave5 之间，存在有破坏性的更低的低点
            #   上涨趋势被破坏
            # LogUtil.trace(
            #     f"WaveAnalyzer.find_uptrend_impulsive_wave :: Between wave 4 and wave 5, there are price points lower than the lowest point of wave 4, and the 💹 upward trend is broken."
            # )
            return None

        #   通过 python 的 set（用{}表示）判断重复的值
        wave_idx_start_set = {wave1.idx_start, wave2.idx_start, wave3.idx_start, wave4.idx_start, wave5.idx_start}
        if len(wave_idx_start_set) < 5:
            #   存在重复的值，即：子浪有重叠的
            return None

        #   a elliott wave
        return ElliottWave(
            market_trend=self.job_payload.market_trend,
            wave_category=self.job_payload.wave_category,
            wave_type=self.job_payload.wave_type,
            wave_option=WaveOption.from_values(wave_option_values),
            timeframe=self.job_payload.timeframe,
            subwaves=[wave1, wave2, wave3, wave4, wave5],
            wave_timestamp_start=wave1.timestamp_start,
            wave_timestamp_end=wave5.timestamp_end,
        )
